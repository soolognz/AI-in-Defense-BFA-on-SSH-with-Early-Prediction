"""
Dynamic Threshold Engine for Early Prediction of SSH Brute-Force Attacks.

This is the NOVEL CONTRIBUTION of the capstone project.
Unlike Fail2Ban's static threshold (block after N failures), this engine
uses EWMA-based adaptive thresholds on Isolation Forest anomaly scores
to predict attacks BEFORE they reach dangerous levels.

References:
- Attar et al. (2024): "Improving Anomaly Detection with Adaptive Dynamic Threshold"
- SSHCure (Hellemons et al., 2012): Three-phase SSH attack model
"""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class SeverityLevel(Enum):
    NORMAL = "NORMAL"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class IPBehavior:
    """Tracks behavioral metrics for a single IP address."""
    timestamps: List[float] = field(default_factory=list)
    usernames_tried: set = field(default_factory=set)
    total_failures: int = 0
    total_successes: int = 0
    anomaly_scores: List[float] = field(default_factory=list)
    first_seen: float = 0.0
    last_seen: float = 0.0
    is_banned: bool = False
    severity_history: List[str] = field(default_factory=list)


@dataclass
class DetectionResult:
    """Result of analyzing a single log event."""
    ip: str
    timestamp: float
    anomaly_score: float
    dynamic_threshold: float
    severity: SeverityLevel
    is_attack_predicted: bool
    fail_count_window: int
    fail_rate: float
    avg_interval: float
    unique_users: int
    should_block: bool
    detection_time_ms: float
    reason: str


class DynamicThresholdEngine:
    """
    EWMA-based dynamic threshold for early SSH brute-force prediction.

    The engine maintains per-IP behavioral profiles and computes adaptive
    thresholds using Exponentially Weighted Moving Average (EWMA) on
    anomaly scores from the Isolation Forest model.

    Key innovation: Detects attacks after 2-3 failed attempts based on
    behavioral pattern analysis, while Fail2Ban requires 5+ failures.
    """

    def __init__(self, alpha=0.3, k=3.0, window_size=60,
                 min_failures_to_alert=2, cooldown_period=300):
        """
        Args:
            alpha: EWMA smoothing factor (0 < alpha <= 1).
                   Higher = more responsive to recent scores.
            k: Sensitivity multiplier for threshold.
                threshold = ewma_mean + k * ewma_std
            window_size: Sliding window in seconds for per-IP analysis.
            min_failures_to_alert: Minimum failed attempts before alerting.
            cooldown_period: Seconds before re-alerting on same IP.
        """
        self.alpha = alpha
        self.k = k
        self.window_size = window_size
        self.min_failures_to_alert = min_failures_to_alert
        self.cooldown_period = cooldown_period

        self.ewma_mean = 0.0
        self.ewma_var = 0.0
        self.n_updates = 0

        self.ip_profiles: Dict[str, IPBehavior] = defaultdict(IPBehavior)
        self.alert_cooldowns: Dict[str, float] = {}

        self._score_history: List[float] = []
        self._threshold_history: List[float] = []
        self._severity_counts: Dict[str, int] = defaultdict(int)

    # ------------------------------------------------------------------
    # Core: EWMA Threshold Computation
    # ------------------------------------------------------------------
    def update_threshold(self, anomaly_score: float) -> float:
        """
        Update dynamic threshold using EWMA.
        Returns the current threshold value.

        Formula:
            ewma_mean = alpha * score + (1 - alpha) * ewma_mean
            ewma_var  = alpha * (score - ewma_mean)^2 + (1 - alpha) * ewma_var
            threshold = ewma_mean + k * sqrt(ewma_var)
        """
        self.n_updates += 1

        if self.n_updates == 1:
            self.ewma_mean = anomaly_score
            self.ewma_var = 0.0
            threshold = anomaly_score + 0.1
            self._score_history.append(anomaly_score)
            self._threshold_history.append(threshold)
            return threshold

        self.ewma_mean = (
            self.alpha * anomaly_score + (1 - self.alpha) * self.ewma_mean
        )
        diff = anomaly_score - self.ewma_mean
        self.ewma_var = (
            self.alpha * (diff ** 2) + (1 - self.alpha) * self.ewma_var
        )
        threshold = self.ewma_mean + self.k * np.sqrt(self.ewma_var)

        self._score_history.append(anomaly_score)
        self._threshold_history.append(threshold)

        return threshold

    # ------------------------------------------------------------------
    # Core: Severity Classification
    # ------------------------------------------------------------------
    def classify_severity(self, anomaly_score: float,
                          threshold: float,
                          ip_behavior: IPBehavior) -> SeverityLevel:
        """
        Multi-factor severity classification combining anomaly score
        and behavioral indicators.
        """
        if threshold <= 0:
            return SeverityLevel.NORMAL

        score_ratio = anomaly_score / threshold
        fail_count = len(ip_behavior.timestamps)
        fail_rate = fail_count / max(self.window_size, 1)
        unique_users = len(ip_behavior.usernames_tried)

        behavior_bonus = 0.0
        if fail_rate > 0.05:
            behavior_bonus += 0.3
        if unique_users >= 3:
            behavior_bonus += 0.3
        if ip_behavior.total_failures >= 3 and ip_behavior.total_successes == 0:
            behavior_bonus += 0.2
        if fail_count >= 2:
            intervals = []
            ts = ip_behavior.timestamps
            for j in range(1, len(ts)):
                intervals.append(ts[j] - ts[j - 1])
            if intervals and (sum(intervals) / len(intervals)) < 3.0:
                behavior_bonus += 0.3

        # Also factor in absolute score for high-confidence detections
        if anomaly_score >= 0.7:
            behavior_bonus += 0.2

        effective_ratio = score_ratio + behavior_bonus

        if effective_ratio >= 2.0:
            return SeverityLevel.CRITICAL
        elif effective_ratio >= 1.3:
            return SeverityLevel.HIGH
        elif effective_ratio >= 0.8:
            return SeverityLevel.MEDIUM
        elif effective_ratio >= 0.5:
            return SeverityLevel.LOW
        return SeverityLevel.NORMAL

    # ------------------------------------------------------------------
    # Core: Per-IP Behavioral Analysis
    # ------------------------------------------------------------------
    def analyze_ip(self, ip: str, timestamp: float,
                   username: str = "", login_success: bool = False) -> dict:
        """
        Update and analyze behavioral profile for an IP.
        Returns metrics within the current sliding window.
        """
        profile = self.ip_profiles[ip]

        if profile.first_seen == 0:
            profile.first_seen = timestamp
        profile.last_seen = timestamp

        if login_success:
            profile.total_successes += 1
        else:
            profile.total_failures += 1
            profile.timestamps.append(timestamp)
            if username:
                profile.usernames_tried.add(username)

        # Trim to sliding window
        cutoff = timestamp - self.window_size
        profile.timestamps = [t for t in profile.timestamps if t > cutoff]

        window_count = len(profile.timestamps)
        fail_rate = window_count / self.window_size if self.window_size > 0 else 0

        avg_interval = 0.0
        if window_count >= 2:
            intervals = [
                profile.timestamps[i] - profile.timestamps[i - 1]
                for i in range(1, len(profile.timestamps))
            ]
            avg_interval = sum(intervals) / len(intervals)

        return {
            "fail_count_window": window_count,
            "fail_rate": fail_rate,
            "avg_interval": avg_interval,
            "unique_users": len(profile.usernames_tried),
            "total_failures": profile.total_failures,
            "total_successes": profile.total_successes,
            "session_duration": timestamp - profile.first_seen,
        }

    # ------------------------------------------------------------------
    # Main: Process a single log event
    # ------------------------------------------------------------------
    def process_event(self, ip: str, timestamp: float, anomaly_score: float,
                      username: str = "", login_success: bool = False) -> DetectionResult:
        """
        Process a single SSH log event through the full detection pipeline.

        Returns:
            DetectionResult with severity, prediction, and action recommendation.
        """
        start_time = time.time()

        # Step 1: Update IP behavioral profile
        behavior = self.analyze_ip(ip, timestamp, username, login_success)

        # Step 2: Update dynamic threshold
        threshold = self.update_threshold(anomaly_score)

        # Step 3: Classify severity
        ip_profile = self.ip_profiles[ip]
        ip_profile.anomaly_scores.append(anomaly_score)
        severity = self.classify_severity(anomaly_score, threshold, ip_profile)
        ip_profile.severity_history.append(severity.value)

        self._severity_counts[severity.value] += 1

        # Step 4: Determine if attack is predicted
        is_attack = (
            severity in (SeverityLevel.HIGH, SeverityLevel.CRITICAL)
            and behavior["fail_count_window"] >= self.min_failures_to_alert
        )

        # Step 5: Determine if IP should be blocked
        should_block = (
            severity == SeverityLevel.CRITICAL
            or (severity == SeverityLevel.HIGH
                and behavior["fail_count_window"] >= self.min_failures_to_alert + 1)
        )

        # Check cooldown
        if ip in self.alert_cooldowns:
            if timestamp - self.alert_cooldowns[ip] < self.cooldown_period:
                is_attack = False

        if is_attack:
            self.alert_cooldowns[ip] = timestamp

        # Build reason string
        reason = self._build_reason(severity, behavior, anomaly_score, threshold)

        detection_time_ms = (time.time() - start_time) * 1000

        return DetectionResult(
            ip=ip,
            timestamp=timestamp,
            anomaly_score=anomaly_score,
            dynamic_threshold=threshold,
            severity=severity,
            is_attack_predicted=is_attack,
            fail_count_window=behavior["fail_count_window"],
            fail_rate=behavior["fail_rate"],
            avg_interval=behavior["avg_interval"],
            unique_users=behavior["unique_users"],
            should_block=should_block,
            detection_time_ms=detection_time_ms,
            reason=reason,
        )

    def _build_reason(self, severity, behavior, score, threshold):
        parts = []
        if severity in (SeverityLevel.HIGH, SeverityLevel.CRITICAL):
            parts.append(f"Anomaly score {score:.3f} exceeds threshold {threshold:.3f}")
        if behavior["fail_count_window"] >= 3:
            parts.append(f"{behavior['fail_count_window']} failures in "
                         f"{self.window_size}s window")
        if behavior["unique_users"] >= 3:
            parts.append(f"{behavior['unique_users']} unique usernames tried")
        if behavior["avg_interval"] > 0 and behavior["avg_interval"] < 2.0:
            parts.append(f"Rapid attempts (avg {behavior['avg_interval']:.1f}s apart)")
        return "; ".join(parts) if parts else "Normal activity"

    # ------------------------------------------------------------------
    # Statistics and Export
    # ------------------------------------------------------------------
    def get_statistics(self) -> dict:
        """Get engine statistics for monitoring/visualization."""
        return {
            "total_events_processed": self.n_updates,
            "current_ewma_mean": self.ewma_mean,
            "current_ewma_std": np.sqrt(self.ewma_var),
            "current_threshold": self.ewma_mean + self.k * np.sqrt(self.ewma_var),
            "tracked_ips": len(self.ip_profiles),
            "severity_counts": dict(self._severity_counts),
            "blocked_ips": sum(1 for p in self.ip_profiles.values() if p.is_banned),
        }

    def get_score_history(self) -> Tuple[List[float], List[float]]:
        """Return (scores, thresholds) for time-series visualization."""
        return self._score_history, self._threshold_history

    def get_top_suspicious_ips(self, top_n=10) -> List[dict]:
        """Return top N most suspicious IPs."""
        ip_scores = []
        for ip, profile in self.ip_profiles.items():
            if profile.anomaly_scores:
                ip_scores.append({
                    "ip": ip,
                    "avg_anomaly_score": np.mean(profile.anomaly_scores),
                    "max_anomaly_score": max(profile.anomaly_scores),
                    "total_failures": profile.total_failures,
                    "unique_users": len(profile.usernames_tried),
                    "is_banned": profile.is_banned,
                })
        ip_scores.sort(key=lambda x: x["avg_anomaly_score"], reverse=True)
        return ip_scores[:top_n]

    def reset(self):
        """Reset engine state."""
        self.__init__(
            alpha=self.alpha, k=self.k,
            window_size=self.window_size,
            min_failures_to_alert=self.min_failures_to_alert,
            cooldown_period=self.cooldown_period,
        )

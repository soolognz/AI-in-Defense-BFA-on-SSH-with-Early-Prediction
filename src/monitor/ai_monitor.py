"""
AI Monitor — Main real-time SSH brute-force detection and prevention system.

This is the primary entry point that orchestrates:
  1. Real-time log file monitoring (tail -f style)
  2. Log parsing and feature extraction
  3. AI model inference (Isolation Forest)
  4. Dynamic threshold evaluation and early prediction
  5. Alert generation and Fail2Ban integration
  6. Elasticsearch indexing for Kibana visualization

Usage:
  sudo python -m src.monitor.ai_monitor \
    --log-path /var/log/auth.log \
    --model models/isolation_forest.pkl \
    --scaler models/scaler.pkl
"""

import argparse
import json
import logging
import os
import signal
import sys
import time
from datetime import datetime

import joblib
import numpy as np

from ..detection.alert_engine import AlertEngine
from ..detection.dynamic_threshold import DynamicThresholdEngine
from ..detection.log_parser import SSHLogParser
from ..models.isolation_forest import IsolationForestDetector
from ..prevention.fail2ban_integration import Fail2BanManager

logger = logging.getLogger(__name__)

FEATURE_NAMES_LOG_BASED = [
    "fail_count_window",
    "fail_rate",
    "avg_interval",
    "unique_users",
    "session_duration",
    "time_since_last",
    "is_rapid",
]


class AIMonitor:
    """
    Real-time AI-based SSH brute-force detection monitor.
    Continuously watches auth.log, processes events through the AI pipeline,
    and takes automated defensive actions.
    """

    def __init__(self, model_path, scaler_path=None, features_path=None,
                 log_path="/var/log/auth.log",
                 alpha=0.3, k=3.0, window_size=60,
                 fail2ban_jail="sshd", dry_run=False,
                 es_host=None, alert_log_path="logs/alerts.jsonl"):
        # Load AI model
        logger.info("Loading AI model...")
        self.detector = IsolationForestDetector.load(model_path)
        logger.info(f"  Model loaded from {model_path}")

        self.scaler = None
        if scaler_path and os.path.exists(scaler_path):
            self.scaler = joblib.load(scaler_path)
            logger.info(f"  Scaler loaded from {scaler_path}")

        self.selected_features = None
        if features_path and os.path.exists(features_path):
            self.selected_features = joblib.load(features_path)

        # Initialize components
        self.log_parser = SSHLogParser()
        self.threshold_engine = DynamicThresholdEngine(
            alpha=alpha, k=k, window_size=window_size,
        )
        self.alert_engine = AlertEngine(alert_log_path=alert_log_path)
        self.fail2ban = Fail2BanManager(
            jail_name=fail2ban_jail, dry_run=dry_run,
        )

        # Connect alert engine to Fail2Ban
        self.alert_engine.register_callback(self._on_alert)

        # Elasticsearch client
        self.es_client = None
        if es_host:
            try:
                from elasticsearch import Elasticsearch
                self.es_client = Elasticsearch(es_host)
                if self.es_client.ping():
                    logger.info(f"  Connected to Elasticsearch at {es_host}")
                    self.alert_engine.es_client = self.es_client
            except Exception as e:
                logger.warning(f"  Elasticsearch connection failed: {e}")

        self.log_path = log_path
        self._running = False
        self._events_processed = 0
        self._last_ip_event: dict = {}

    def _on_alert(self, alert: dict):
        """Callback: automatically ban IP if alert recommends blocking."""
        if alert.get("should_block"):
            ip = alert["source_ip"]
            reason = alert.get("reason", "AI-detected brute-force")
            self.fail2ban.ban_ip(ip, reason=reason)

    def _extract_features_from_event(self, entry, ip_metrics: dict) -> np.ndarray:
        """
        Build a feature vector from a log event for AI model inference.
        Uses behavioral metrics from the threshold engine.
        """
        time_since_last = 0.0
        if entry.src_ip in self._last_ip_event:
            time_since_last = (entry.timestamp_unix
                               - self._last_ip_event[entry.src_ip])
        self._last_ip_event[entry.src_ip] = entry.timestamp_unix

        is_rapid = 1.0 if time_since_last < 2.0 and time_since_last > 0 else 0.0

        features = np.array([
            ip_metrics.get("fail_count_window", 0),
            ip_metrics.get("fail_rate", 0),
            ip_metrics.get("avg_interval", 0),
            ip_metrics.get("unique_users", 0),
            ip_metrics.get("session_duration", 0),
            time_since_last,
            is_rapid,
        ]).reshape(1, -1)

        return features

    def _compute_anomaly_score(self, features: np.ndarray) -> float:
        """Get anomaly score from the IF model, with fallback for dimension mismatch."""
        try:
            scores = self.detector.score_samples(features)
            return float(scores[0])
        except Exception:
            fail_count = features[0, 0] if features.shape[1] > 0 else 0
            fail_rate = features[0, 1] if features.shape[1] > 1 else 0
            return min(1.0, (fail_count * 0.1 + fail_rate * 5.0))

    def process_event(self, entry):
        """Process a single parsed log entry through the full pipeline."""
        if not entry.src_ip:
            return None

        # Step 1: Update IP behavioral profile
        ip_metrics = self.threshold_engine.analyze_ip(
            ip=entry.src_ip,
            timestamp=entry.timestamp_unix,
            username=entry.username or "",
            login_success=entry.login_success,
        )

        # Step 2: Extract features and compute anomaly score
        features = self._extract_features_from_event(entry, ip_metrics)
        anomaly_score = self._compute_anomaly_score(features)

        # Step 3: Process through dynamic threshold engine
        result = self.threshold_engine.process_event(
            ip=entry.src_ip,
            timestamp=entry.timestamp_unix,
            anomaly_score=anomaly_score,
            username=entry.username or "",
            login_success=entry.login_success,
        )

        # Step 4: Generate alert if needed
        alert = self.alert_engine.process_detection(result)

        # Step 5: Index to Elasticsearch
        if self.es_client and not entry.login_success:
            self._index_event(entry, result, alert)

        self._events_processed += 1
        return result

    def _index_event(self, entry, result, alert):
        """Index enriched event to Elasticsearch."""
        try:
            doc = {
                "@timestamp": entry.timestamp.isoformat(),
                "hostname": entry.hostname,
                "src_ip": entry.src_ip,
                "src_port": entry.src_port,
                "username": entry.username,
                "login_status": "success" if entry.login_success else "failed",
                "event_type": entry.event_type,
                "ai_detection": {
                    "anomaly_score": round(result.anomaly_score, 4),
                    "dynamic_threshold": round(result.dynamic_threshold, 4),
                    "severity": result.severity.value,
                    "is_anomaly": result.is_attack_predicted,
                    "detection_time_ms": round(result.detection_time_ms, 3),
                    "predicted_attack": result.is_attack_predicted,
                },
                "ip_behavior": {
                    "fail_count_window": result.fail_count_window,
                    "fail_rate": round(result.fail_rate, 4),
                    "avg_interval": round(result.avg_interval, 2),
                    "unique_users_tried": result.unique_users,
                },
                "action_taken": "block" if result.should_block else (
                    "alert" if alert else "none"
                ),
            }
            index_name = f"ssh-logs-{datetime.now().strftime('%Y.%m.%d')}"
            self.es_client.index(index=index_name, document=doc)
        except Exception as e:
            logger.debug(f"ES indexing error: {e}")

    # ------------------------------------------------------------------
    # File monitoring
    # ------------------------------------------------------------------
    def monitor_file(self, poll_interval=0.5):
        """
        Monitor auth.log file for new entries (tail -f style).
        Blocks indefinitely until stopped.
        """
        logger.info(f"Starting real-time monitoring of {self.log_path}")
        logger.info(f"  Dynamic Threshold: alpha={self.threshold_engine.alpha}, "
                     f"k={self.threshold_engine.k}, "
                     f"window={self.threshold_engine.window_size}s")
        logger.info(f"  Fail2Ban jail: {self.fail2ban.jail_name} "
                     f"(dry_run={self.fail2ban.dry_run})")

        self._running = True

        try:
            with open(self.log_path, "r") as f:
                f.seek(0, 2)  # Seek to end of file

                while self._running:
                    line = f.readline()
                    if line:
                        entry = self.log_parser.parse_line(line)
                        if entry:
                            self.process_event(entry)
                    else:
                        time.sleep(poll_interval)
        except FileNotFoundError:
            logger.error(f"Log file not found: {self.log_path}")
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        finally:
            self._running = False
            self._print_summary()

    def process_existing_file(self, filepath=None):
        """Process an entire existing log file (batch mode)."""
        filepath = filepath or self.log_path
        logger.info(f"Processing existing log file: {filepath}")

        count = 0
        for entry in self.log_parser.parse_file(filepath):
            self.process_event(entry)
            count += 1

        logger.info(f"Processed {count} events from {filepath}")
        self._print_summary()
        return count

    def stop(self):
        """Stop the monitor."""
        self._running = False

    def _print_summary(self):
        """Print monitoring summary."""
        stats = self.threshold_engine.get_statistics()
        alert_stats = self.alert_engine.get_alert_stats()
        ban_stats = self.fail2ban.get_statistics()

        logger.info("\n" + "=" * 60)
        logger.info("MONITORING SUMMARY")
        logger.info("=" * 60)
        logger.info(f"  Events processed: {self._events_processed}")
        logger.info(f"  IPs tracked: {stats['tracked_ips']}")
        logger.info(f"  Severity breakdown: {stats['severity_counts']}")
        logger.info(f"  Alerts generated: {alert_stats['total_alerts']}")
        logger.info(f"  IPs blocked: {ban_stats['currently_banned']}")
        logger.info(f"  Top suspicious IPs:")
        for ip_info in self.threshold_engine.get_top_suspicious_ips(5):
            logger.info(f"    {ip_info['ip']}: "
                         f"score={ip_info['avg_anomaly_score']:.3f}, "
                         f"failures={ip_info['total_failures']}")
        logger.info("=" * 60)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="AI-based SSH Brute-Force Detection Monitor"
    )
    parser.add_argument("--log-path", default="/var/log/auth.log",
                        help="Path to SSH auth log file")
    parser.add_argument("--model", required=True,
                        help="Path to trained Isolation Forest model (.pkl)")
    parser.add_argument("--scaler", default=None,
                        help="Path to fitted scaler (.pkl)")
    parser.add_argument("--features", default=None,
                        help="Path to selected features list (.pkl)")
    parser.add_argument("--alpha", type=float, default=0.3,
                        help="EWMA smoothing factor")
    parser.add_argument("--k-sensitivity", type=float, default=3.0,
                        help="Threshold sensitivity multiplier")
    parser.add_argument("--window", type=int, default=60,
                        help="Sliding window size in seconds")
    parser.add_argument("--fail2ban-jail", default="sshd",
                        help="Fail2Ban jail name")
    parser.add_argument("--dry-run", action="store_true",
                        help="Don't actually ban IPs")
    parser.add_argument("--es-host", default=None,
                        help="Elasticsearch host (e.g., http://localhost:9200)")
    parser.add_argument("--alert-log", default="logs/alerts.jsonl",
                        help="Path for alert log file")
    parser.add_argument("--batch", default=None,
                        help="Process a log file in batch mode instead of real-time")
    args = parser.parse_args()

    monitor = AIMonitor(
        model_path=args.model,
        scaler_path=args.scaler,
        features_path=args.features,
        log_path=args.log_path,
        alpha=args.alpha,
        k=args.k_sensitivity,
        window_size=args.window,
        fail2ban_jail=args.fail2ban_jail,
        dry_run=args.dry_run,
        es_host=args.es_host,
        alert_log_path=args.alert_log,
    )

    def signal_handler(sig, frame):
        logger.info("Received shutdown signal")
        monitor.stop()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    if args.batch:
        monitor.process_existing_file(args.batch)
    else:
        monitor.monitor_file()


if __name__ == "__main__":
    main()

"""
Alert Engine — generates, stores, and forwards detection alerts.

Integrates with:
  - Elasticsearch for alert persistence and Kibana visualization
  - Fail2Ban for automated IP blocking
  - Console/log output for monitoring
"""

import json
import logging
import os
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime
from typing import Callable, Dict, List, Optional

from .dynamic_threshold import DetectionResult, SeverityLevel

logger = logging.getLogger(__name__)


class AlertEngine:
    """
    Manages alert generation, deduplication, and forwarding.
    """

    def __init__(self, es_client=None, es_index_prefix="ssh-alerts",
                 alert_log_path=None):
        """
        Args:
            es_client: Elasticsearch client instance (optional).
            es_index_prefix: Elasticsearch index prefix for alerts.
            alert_log_path: File path for alert logging (optional).
        """
        self.es_client = es_client
        self.es_index_prefix = es_index_prefix
        self.alert_log_path = alert_log_path

        self._alert_history: List[dict] = []
        self._callbacks: List[Callable] = []
        self._ip_alert_count: Dict[str, int] = defaultdict(int)

        if alert_log_path:
            os.makedirs(os.path.dirname(alert_log_path) or ".", exist_ok=True)

    def register_callback(self, callback: Callable):
        """Register a callback function to be called on each alert."""
        self._callbacks.append(callback)

    def process_detection(self, result: DetectionResult) -> Optional[dict]:
        """
        Process a DetectionResult and generate an alert if warranted.
        Returns the alert dict if generated, None otherwise.
        """
        if result.severity in (SeverityLevel.NORMAL, SeverityLevel.LOW):
            return None

        if not result.is_attack_predicted and result.severity == SeverityLevel.MEDIUM:
            return None

        alert = self._create_alert(result)
        self._alert_history.append(alert)
        self._ip_alert_count[result.ip] += 1

        self._log_alert(alert)
        self._send_to_elasticsearch(alert)
        self._notify_callbacks(alert)

        return alert

    def _create_alert(self, result: DetectionResult) -> dict:
        """Create a structured alert document."""
        return {
            "timestamp": datetime.fromtimestamp(result.timestamp).isoformat(),
            "timestamp_unix": result.timestamp,
            "alert_type": "ssh_bruteforce_prediction",
            "severity": result.severity.value,
            "source_ip": result.ip,
            "anomaly_score": round(result.anomaly_score, 4),
            "dynamic_threshold": round(result.dynamic_threshold, 4),
            "is_attack_predicted": result.is_attack_predicted,
            "should_block": result.should_block,
            "behavior": {
                "fail_count_window": result.fail_count_window,
                "fail_rate": round(result.fail_rate, 4),
                "avg_interval": round(result.avg_interval, 2),
                "unique_users_tried": result.unique_users,
            },
            "detection_time_ms": round(result.detection_time_ms, 3),
            "reason": result.reason,
            "action_taken": "block" if result.should_block else "alert",
            "total_alerts_for_ip": self._ip_alert_count.get(result.ip, 0) + 1,
        }

    def _log_alert(self, alert: dict):
        """Log alert to console and optionally to file."""
        severity = alert["severity"]
        ip = alert["source_ip"]
        score = alert["anomaly_score"]
        reason = alert["reason"]

        log_msg = (f"[ALERT][{severity}] IP={ip} | Score={score:.4f} | "
                   f"Action={alert['action_taken']} | {reason}")

        if severity == "CRITICAL":
            logger.critical(log_msg)
        elif severity == "HIGH":
            logger.warning(log_msg)
        else:
            logger.info(log_msg)

        if self.alert_log_path:
            with open(self.alert_log_path, "a") as f:
                f.write(json.dumps(alert) + "\n")

    def _send_to_elasticsearch(self, alert: dict):
        """Index alert document into Elasticsearch."""
        if not self.es_client:
            return

        try:
            index_name = (f"{self.es_index_prefix}-"
                         f"{datetime.now().strftime('%Y.%m.%d')}")
            self.es_client.index(index=index_name, document=alert)
        except Exception as e:
            logger.error(f"Failed to index alert to ES: {e}")

    def _notify_callbacks(self, alert: dict):
        """Call all registered callback functions."""
        for cb in self._callbacks:
            try:
                cb(alert)
            except Exception as e:
                logger.error(f"Alert callback error: {e}")

    # ------------------------------------------------------------------
    # Query / Statistics
    # ------------------------------------------------------------------
    def get_recent_alerts(self, n=20) -> List[dict]:
        """Return the N most recent alerts."""
        return self._alert_history[-n:]

    def get_alert_stats(self) -> dict:
        """Return alert statistics."""
        severity_counts = defaultdict(int)
        for alert in self._alert_history:
            severity_counts[alert["severity"]] += 1

        blocked_ips = set(
            a["source_ip"] for a in self._alert_history
            if a["should_block"]
        )

        return {
            "total_alerts": len(self._alert_history),
            "severity_breakdown": dict(severity_counts),
            "unique_attacking_ips": len(self._ip_alert_count),
            "blocked_ips": len(blocked_ips),
            "top_attacking_ips": sorted(
                self._ip_alert_count.items(),
                key=lambda x: x[1], reverse=True
            )[:10],
        }

    def export_alerts_for_kibana(self, filepath: str):
        """Export all alerts as NDJSON for Kibana import."""
        with open(filepath, "w") as f:
            for alert in self._alert_history:
                f.write(json.dumps(alert) + "\n")
        logger.info(f"Exported {len(self._alert_history)} alerts to {filepath}")

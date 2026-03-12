"""
Tests for Dynamic Threshold Engine, Log Parser, and Alert Engine.
"""

import time
import unittest

from src.detection.alert_engine import AlertEngine
from src.detection.dynamic_threshold import (
    DetectionResult,
    DynamicThresholdEngine,
    SeverityLevel,
)
from src.detection.log_parser import SSHLogParser


class TestDynamicThresholdEngine(unittest.TestCase):

    def setUp(self):
        self.engine = DynamicThresholdEngine(
            alpha=0.3, k=3.0, window_size=60,
            min_failures_to_alert=2,
        )

    def test_initial_threshold(self):
        threshold = self.engine.update_threshold(0.5)
        assert threshold > 0

    def test_threshold_adapts(self):
        thresholds = []
        for score in [0.1, 0.1, 0.1, 0.8, 0.9, 0.95]:
            t = self.engine.update_threshold(score)
            thresholds.append(t)
        # Threshold should increase after high scores
        assert thresholds[-1] > thresholds[2]

    def test_severity_classification(self):
        from src.detection.dynamic_threshold import IPBehavior
        profile = IPBehavior()
        profile.timestamps = [1.0, 2.0, 3.0]
        profile.usernames_tried = {"root", "admin"}

        # Score well below threshold
        sev = self.engine.classify_severity(0.1, 1.0, profile)
        assert sev == SeverityLevel.NORMAL

        # Score above threshold
        sev = self.engine.classify_severity(1.5, 1.0, profile)
        assert sev in (SeverityLevel.HIGH, SeverityLevel.CRITICAL)

    def test_ip_analysis(self):
        now = time.time()
        metrics = self.engine.analyze_ip("192.168.1.100", now, "root")
        assert metrics["fail_count_window"] == 1
        assert metrics["unique_users"] == 1

        metrics = self.engine.analyze_ip("192.168.1.100", now + 1, "admin")
        assert metrics["fail_count_window"] == 2
        assert metrics["unique_users"] == 2

    def test_window_expiration(self):
        now = time.time()
        self.engine.analyze_ip("10.0.0.1", now - 100, "root")
        metrics = self.engine.analyze_ip("10.0.0.1", now, "admin")
        # Old event should be outside 60s window
        assert metrics["fail_count_window"] == 1

    def test_process_event_normal(self):
        result = self.engine.process_event(
            ip="192.168.1.1", timestamp=time.time(),
            anomaly_score=0.1, username="user", login_success=False,
        )
        assert isinstance(result, DetectionResult)
        assert result.severity in (SeverityLevel.NORMAL, SeverityLevel.LOW)
        assert not result.should_block

    def test_process_event_attack_detected(self):
        """Simulate rapid failures that should trigger HIGH severity."""
        now = time.time()
        # Warm up the EWMA with normal scores
        for i in range(5):
            self.engine.process_event(
                ip="10.0.0.99", timestamp=now + i * 10,
                anomaly_score=0.1, username="user",
            )

        # Now simulate attack: rapid, high-score failures
        results = []
        for i in range(5):
            r = self.engine.process_event(
                ip="10.0.0.50", timestamp=now + 50 + i,
                anomaly_score=0.95, username=f"user{i}",
            )
            results.append(r)

        # Later events should have higher severity
        severities = [r.severity for r in results]
        has_high = any(s in (SeverityLevel.HIGH, SeverityLevel.CRITICAL)
                       for s in severities)
        assert has_high, f"Expected HIGH/CRITICAL in {severities}"

    def test_statistics(self):
        now = time.time()
        self.engine.process_event("1.2.3.4", now, 0.5, "root")
        stats = self.engine.get_statistics()
        assert stats["total_events_processed"] == 1
        assert stats["tracked_ips"] == 1

    def test_score_history(self):
        for s in [0.1, 0.5, 0.9]:
            self.engine.update_threshold(s)
        scores, thresholds = self.engine.get_score_history()
        assert len(scores) >= 3
        assert len(thresholds) >= 3


class TestSSHLogParser(unittest.TestCase):

    def setUp(self):
        self.parser = SSHLogParser(year=2026)

    def test_parse_failed_password(self):
        line = ("Mar 11 14:23:01 server1 sshd[12345]: "
                "Failed password for root from 192.168.1.100 port 22222 ssh2")
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.event_type == "auth_failure"
        assert entry.username == "root"
        assert entry.src_ip == "192.168.1.100"
        assert not entry.login_success

    def test_parse_failed_invalid_user(self):
        line = ("Mar 11 14:23:01 server1 sshd[12345]: "
                "Failed password for invalid user admin from 10.0.0.5 port 33333 ssh2")
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.username == "admin"
        assert entry.src_ip == "10.0.0.5"

    def test_parse_accepted_password(self):
        line = ("Mar 11 14:25:00 server1 sshd[12345]: "
                "Accepted password for ubuntu from 192.168.1.50 port 44444 ssh2")
        entry = self.parser.parse_line(line)
        assert entry is not None
        assert entry.event_type == "auth_success"
        assert entry.login_success
        assert entry.username == "ubuntu"

    def test_parse_non_ssh_line(self):
        line = "Mar 11 14:23:01 server1 cron[999]: (root) CMD (logrotate)"
        entry = self.parser.parse_line(line)
        assert entry is None

    def test_parse_empty_line(self):
        assert self.parser.parse_line("") is None
        assert self.parser.parse_line("   ") is None


class TestAlertEngine(unittest.TestCase):

    def setUp(self):
        self.engine = AlertEngine()

    def test_no_alert_for_normal(self):
        result = DetectionResult(
            ip="1.2.3.4", timestamp=time.time(),
            anomaly_score=0.1, dynamic_threshold=0.5,
            severity=SeverityLevel.NORMAL, is_attack_predicted=False,
            fail_count_window=1, fail_rate=0.01, avg_interval=10.0,
            unique_users=1, should_block=False,
            detection_time_ms=0.5, reason="Normal",
        )
        alert = self.engine.process_detection(result)
        assert alert is None

    def test_alert_for_high_severity(self):
        result = DetectionResult(
            ip="10.0.0.1", timestamp=time.time(),
            anomaly_score=0.95, dynamic_threshold=0.5,
            severity=SeverityLevel.HIGH, is_attack_predicted=True,
            fail_count_window=5, fail_rate=0.5, avg_interval=0.8,
            unique_users=3, should_block=True,
            detection_time_ms=1.2, reason="High anomaly score",
        )
        alert = self.engine.process_detection(result)
        assert alert is not None
        assert alert["severity"] == "HIGH"
        assert alert["should_block"] is True

    def test_alert_stats(self):
        result = DetectionResult(
            ip="10.0.0.2", timestamp=time.time(),
            anomaly_score=0.9, dynamic_threshold=0.5,
            severity=SeverityLevel.CRITICAL, is_attack_predicted=True,
            fail_count_window=10, fail_rate=1.0, avg_interval=0.5,
            unique_users=5, should_block=True,
            detection_time_ms=0.8, reason="Critical",
        )
        self.engine.process_detection(result)
        stats = self.engine.get_alert_stats()
        assert stats["total_alerts"] >= 1

    def test_callback_registration(self):
        alerts_received = []
        self.engine.register_callback(lambda a: alerts_received.append(a))

        result = DetectionResult(
            ip="10.0.0.3", timestamp=time.time(),
            anomaly_score=0.9, dynamic_threshold=0.5,
            severity=SeverityLevel.HIGH, is_attack_predicted=True,
            fail_count_window=5, fail_rate=0.5, avg_interval=1.0,
            unique_users=2, should_block=False,
            detection_time_ms=0.5, reason="Test",
        )
        self.engine.process_detection(result)
        assert len(alerts_received) == 1


if __name__ == "__main__":
    unittest.main()

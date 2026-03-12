#!/usr/bin/env python3
"""
System Test Runner — Comprehensive test suite for the SSH AI Detection System.

Executes all 15 test cases from the test plan and generates a test report.
Designed to run against the live system or in simulation mode.
"""

import json
import logging
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from typing import List

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.detection.dynamic_threshold import DynamicThresholdEngine, SeverityLevel
from src.detection.log_parser import SSHLogParser
from src.detection.alert_engine import AlertEngine
from src.prevention.fail2ban_integration import Fail2BanManager

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


@dataclass
class TestResult:
    test_id: str
    test_case: str
    expected: str
    actual: str
    passed: bool
    duration_ms: float
    priority: str
    notes: str = ""


class SystemTestRunner:
    """Executes all system test cases."""

    def __init__(self):
        self.results: List[TestResult] = []
        self.engine = DynamicThresholdEngine(
            alpha=0.3, k=2.5, window_size=60, min_failures_to_alert=2
        )
        self.alert_engine = AlertEngine()
        self.fail2ban = Fail2BanManager(dry_run=True)
        self.alert_engine.register_callback(self._on_alert)
        self._blocked_ips = set()

    def _on_alert(self, alert):
        if alert.get("should_block"):
            self._blocked_ips.add(alert["source_ip"])
            self.fail2ban.ban_ip(alert["source_ip"], reason="Test")

    def run_all(self):
        """Run all test cases."""
        logger.info("=" * 60)
        logger.info("SYSTEM TEST RUNNER - Starting all tests")
        logger.info("=" * 60)

        self.tc01_fast_bruteforce()
        self.tc02_slow_bruteforce()
        self.tc03_distributed_attack()
        self.tc04_legitimate_user()
        self.tc05_ai_faster_than_fail2ban()
        self.tc06_severity_levels()
        self.tc07_dynamic_threshold_adapts()
        self.tc08_ip_tracking()
        self.tc09_multiple_usernames()
        self.tc10_cooldown_period()
        self.tc11_log_parser_failed()
        self.tc12_log_parser_success()
        self.tc13_log_parser_invalid()
        self.tc14_alert_generation()
        self.tc15_statistics_accuracy()

        self.print_report()
        self.save_report()

    def _simulate_attacks(self, ip, count, interval, base_score, score_increment=0.03):
        """Helper: simulate attack events."""
        base_time = time.time()
        results = []
        for i in range(count):
            result = self.engine.process_event(
                ip=ip, timestamp=base_time + i * interval,
                anomaly_score=min(base_score + i * score_increment, 0.99),
                username=f"user{i % 5}",
            )
            alert = self.alert_engine.process_detection(result)
            results.append((result, alert))
        return results

    # ------------------------------------------------------------------
    # Test Cases
    # ------------------------------------------------------------------
    def tc01_fast_bruteforce(self):
        """TC01: Fast brute-force (10 attempts in 10s)."""
        start = time.time()
        self.engine.reset()
        # Warm with normal traffic first
        base = time.time()
        for i in range(5):
            self.engine.process_event("192.168.1.10", base + i * 10, 0.05, "admin")
        results = self._simulate_attacks("10.0.0.1", 10, 1.0, 0.6, 0.05)
        detected = any(r.is_attack_predicted for r, _ in results)
        detect_at = next((i for i, (r, _) in enumerate(results)
                          if r.is_attack_predicted), -1)
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC01", "Fast brute-force (10 attempts/10s)",
            "Detect within 8 attempts", f"Detected at attempt {detect_at + 1}" if detected else "Not detected",
            detected and detect_at < 8, duration, "HIGH",
        ))

    def tc02_slow_bruteforce(self):
        """TC02: Slow brute-force (1 attempt every 10s with high anomaly)."""
        start = time.time()
        self.engine.reset()
        # Warm with normal traffic
        base = time.time()
        for i in range(5):
            self.engine.process_event("192.168.1.10", base + i * 10, 0.05, "admin")
        results = self._simulate_attacks("10.0.0.2", 10, 10.0, 0.5, 0.06)
        detected = any(r.is_attack_predicted for r, _ in results)
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC02", "Slow brute-force (1 attempt/10s)",
            "Detect within 10 attempts", f"Detected={detected}",
            detected, duration, "HIGH",
        ))

    def tc03_distributed_attack(self):
        """TC03: Distributed attack (5 IPs, 3 attempts each)."""
        start = time.time()
        self.engine.reset()
        base_time = time.time()
        all_detected = []
        for ip_idx in range(5):
            ip = f"10.0.{ip_idx}.1"
            for i in range(3):
                result = self.engine.process_event(
                    ip=ip, timestamp=base_time + ip_idx * 10 + i * 2,
                    anomaly_score=0.6 + i * 0.1,
                    username=f"user{i}",
                )
                self.alert_engine.process_detection(result)
                all_detected.append(result.severity != SeverityLevel.NORMAL)

        has_alerts = any(all_detected)
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC03", "Distributed attack (5 IPs, 3 each)",
            "Detect suspicious pattern", f"Alerts generated={has_alerts}",
            has_alerts, duration, "HIGH",
        ))

    def tc04_legitimate_user(self):
        """TC04: Normal user fails 1-2 times — should NOT trigger alert."""
        start = time.time()
        self.engine.reset()
        base_time = time.time()
        result1 = self.engine.process_event(
            "192.168.1.50", base_time, 0.1, "john", False
        )
        result2 = self.engine.process_event(
            "192.168.1.50", base_time + 15, 0.08, "john", False
        )
        result3 = self.engine.process_event(
            "192.168.1.50", base_time + 20, 0.02, "john", True
        )
        alert1 = self.alert_engine.process_detection(result1)
        alert2 = self.alert_engine.process_detection(result2)
        no_false_alarm = alert1 is None and alert2 is None
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC04", "Legitimate user fails 1-2 times",
            "NO alert triggered", f"No alert={no_false_alarm}",
            no_false_alarm, duration, "HIGH",
        ))

    def tc05_ai_faster_than_fail2ban(self):
        """TC05: AI detects before Fail2Ban's threshold of 5."""
        start = time.time()
        self.engine.reset()
        base_time = time.time()
        # Warm up with normal traffic to establish baseline
        for i in range(10):
            self.engine.process_event(
                "192.168.1.10", base_time + i * 5, 0.05, "admin"
            )
        ai_detect_at = -1
        for i in range(10):
            result = self.engine.process_event(
                "10.0.0.99", base_time + 60 + i * 0.8, 0.75 + i * 0.03,
                username=f"user{i % 4}",
            )
            self.alert_engine.process_detection(result)
            if result.is_attack_predicted and ai_detect_at == -1:
                ai_detect_at = i + 1

        # AI should detect before Fail2Ban's default threshold of 5
        FAIL2BAN_THRESHOLD = 5
        faster = 0 < ai_detect_at <= FAIL2BAN_THRESHOLD
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC05", "AI detects before Fail2Ban",
            f"AI detects in <= {FAIL2BAN_THRESHOLD} failures",
            f"AI detected at attempt {ai_detect_at}",
            faster, duration, "HIGH",
        ))

    def tc06_severity_levels(self):
        """TC06: Verify all severity levels are assigned correctly."""
        start = time.time()
        self.engine.reset()
        severities = set()
        base_time = time.time()
        # Normal
        r = self.engine.process_event("1.1.1.1", base_time, 0.05, "x")
        severities.add(r.severity)
        # Escalating
        for i in range(8):
            r = self.engine.process_event(
                "2.2.2.2", base_time + i, 0.3 + i * 0.1, f"u{i}"
            )
            severities.add(r.severity)

        has_multiple = len(severities) >= 2
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC06", "Severity level assignment",
            "Multiple severity levels", f"Observed: {[s.value for s in severities]}",
            has_multiple, duration, "MEDIUM",
        ))

    def tc07_dynamic_threshold_adapts(self):
        """TC07: Threshold adapts to changing traffic patterns."""
        start = time.time()
        self.engine.reset()
        # Low scores
        for i in range(10):
            self.engine.update_threshold(0.1)
        t_low = self.engine.ewma_mean + self.engine.k * np.sqrt(self.engine.ewma_var)
        # High scores
        for i in range(10):
            self.engine.update_threshold(0.9)
        t_high = self.engine.ewma_mean + self.engine.k * np.sqrt(self.engine.ewma_var)

        adapted = t_high > t_low
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC07", "Dynamic threshold adapts",
            "Threshold increases with high scores",
            f"Low={t_low:.3f}, High={t_high:.3f}",
            adapted, duration, "MEDIUM",
        ))

    def tc08_ip_tracking(self):
        """TC08: IP behavioral tracking within sliding window."""
        start = time.time()
        self.engine.reset()
        base = time.time()
        self.engine.analyze_ip("3.3.3.3", base, "root")
        self.engine.analyze_ip("3.3.3.3", base + 1, "admin")
        metrics = self.engine.analyze_ip("3.3.3.3", base + 2, "test")
        correct = (metrics["fail_count_window"] == 3 and
                   metrics["unique_users"] == 3)
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC08", "IP behavioral tracking",
            "3 failures, 3 users in window",
            f"Failures={metrics['fail_count_window']}, Users={metrics['unique_users']}",
            correct, duration, "MEDIUM",
        ))

    def tc09_multiple_usernames(self):
        """TC09: Multiple unique usernames increase suspicion."""
        start = time.time()
        self.engine.reset()
        base = time.time()
        for i, user in enumerate(["root", "admin", "test", "user", "www"]):
            self.engine.process_event("4.4.4.4", base + i, 0.6, user)
        profile = self.engine.ip_profiles["4.4.4.4"]
        correct = len(profile.usernames_tried) == 5
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC09", "Multiple username tracking",
            "5 unique usernames tracked", f"Tracked: {len(profile.usernames_tried)}",
            correct, duration, "MEDIUM",
        ))

    def tc10_cooldown_period(self):
        """TC10: Cooldown prevents rapid re-alerting on same IP."""
        start = time.time()
        engine = DynamicThresholdEngine(alpha=0.3, k=2.0, window_size=60,
                                         cooldown_period=300)
        base = time.time()
        # Warm up
        for i in range(5):
            engine.process_event("5.5.5.5", base + i * 10, 0.05, "x")

        r1 = engine.process_event("5.5.5.5", base + 60, 0.95, "root")
        r2 = engine.process_event("5.5.5.5", base + 61, 0.95, "root")
        r3 = engine.process_event("5.5.5.5", base + 62, 0.95, "admin")

        attack_count = sum(r.is_attack_predicted for r in [r1, r2, r3])
        cooldown_works = attack_count <= 1
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC10", "Alert cooldown period",
            "At most 1 alert in cooldown", f"Alerts: {attack_count}",
            cooldown_works, duration, "LOW",
        ))

    def tc11_log_parser_failed(self):
        """TC11: Parse failed password log line."""
        start = time.time()
        parser = SSHLogParser(year=2026)
        line = ("Mar 11 14:23:01 server1 sshd[12345]: "
                "Failed password for root from 192.168.1.100 port 22222 ssh2")
        entry = parser.parse_line(line)
        passed = (entry is not None and entry.event_type == "auth_failure"
                  and entry.src_ip == "192.168.1.100")
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC11", "Parse failed password log",
            "Correctly parse IP, username", f"IP={entry.src_ip if entry else 'None'}",
            passed, duration, "HIGH",
        ))

    def tc12_log_parser_success(self):
        """TC12: Parse accepted password log line."""
        start = time.time()
        parser = SSHLogParser(year=2026)
        line = ("Mar 11 14:25:00 server1 sshd[12345]: "
                "Accepted password for ubuntu from 192.168.1.50 port 44444 ssh2")
        entry = parser.parse_line(line)
        passed = (entry is not None and entry.login_success and
                  entry.username == "ubuntu")
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC12", "Parse accepted password log",
            "Correctly identify success", f"Success={entry.login_success if entry else 'None'}",
            passed, duration, "HIGH",
        ))

    def tc13_log_parser_invalid(self):
        """TC13: Parse invalid user log line."""
        start = time.time()
        parser = SSHLogParser(year=2026)
        line = ("Mar 11 14:23:01 server1 sshd[12345]: "
                "Invalid user ghost from 10.0.0.5 port 33333")
        entry = parser.parse_line(line)
        passed = (entry is not None and entry.event_type == "invalid_user"
                  and entry.username == "ghost")
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC13", "Parse invalid user log",
            "Correctly identify invalid user", f"User={entry.username if entry else 'None'}",
            passed, duration, "MEDIUM",
        ))

    def tc14_alert_generation(self):
        """TC14: Alert engine generates alerts for high severity."""
        start = time.time()
        from src.detection.dynamic_threshold import DetectionResult
        alert_engine = AlertEngine()
        result = DetectionResult(
            ip="10.0.0.1", timestamp=time.time(),
            anomaly_score=0.95, dynamic_threshold=0.5,
            severity=SeverityLevel.CRITICAL, is_attack_predicted=True,
            fail_count_window=10, fail_rate=1.0, avg_interval=0.5,
            unique_users=5, should_block=True,
            detection_time_ms=0.8, reason="Test critical",
        )
        alert = alert_engine.process_detection(result)
        passed = alert is not None and alert["severity"] == "CRITICAL"
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC14", "Alert generation for critical",
            "Alert created with correct severity",
            f"Alert={alert is not None}",
            passed, duration, "HIGH",
        ))

    def tc15_statistics_accuracy(self):
        """TC15: Engine statistics are accurate."""
        start = time.time()
        self.engine.reset()
        base = time.time()
        for i in range(5):
            self.engine.process_event(f"6.6.6.{i}", base + i, 0.1, "test")
        stats = self.engine.get_statistics()
        correct = (stats["total_events_processed"] == 5 and
                   stats["tracked_ips"] == 5)
        duration = (time.time() - start) * 1000

        self.results.append(TestResult(
            "TC15", "Statistics accuracy",
            "5 events, 5 IPs tracked",
            f"Events={stats['total_events_processed']}, IPs={stats['tracked_ips']}",
            correct, duration, "LOW",
        ))

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------
    def print_report(self):
        logger.info("\n" + "=" * 80)
        logger.info("SYSTEM TEST REPORT")
        logger.info("=" * 80)
        passed = sum(1 for r in self.results if r.passed)
        total = len(self.results)
        logger.info(f"Results: {passed}/{total} PASSED\n")

        logger.info(f"{'ID':<6} {'Test Case':<40} {'Status':<8} "
                     f"{'Time (ms)':<10} {'Priority':<8}")
        logger.info("-" * 80)
        for r in self.results:
            status = "PASS" if r.passed else "FAIL"
            logger.info(f"{r.test_id:<6} {r.test_case:<40} {status:<8} "
                         f"{r.duration_ms:<10.1f} {r.priority:<8}")

        logger.info("\n" + "-" * 80)
        logger.info(f"TOTAL: {passed}/{total} passed "
                     f"({passed / total * 100:.1f}%)")
        if passed < total:
            failed = [r for r in self.results if not r.passed]
            logger.info(f"\nFailed tests:")
            for r in failed:
                logger.info(f"  {r.test_id}: Expected '{r.expected}', "
                             f"Got '{r.actual}'")

    def save_report(self, filepath="docs/test_report.json"):
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        report = {
            "timestamp": datetime.now().isoformat(),
            "total": len(self.results),
            "passed": sum(1 for r in self.results if r.passed),
            "results": [
                {
                    "test_id": r.test_id,
                    "test_case": r.test_case,
                    "expected": r.expected,
                    "actual": r.actual,
                    "passed": bool(r.passed),
                    "duration_ms": round(r.duration_ms, 2),
                    "priority": r.priority,
                }
                for r in self.results
            ],
        }
        with open(filepath, "w") as f:
            json.dump(report, f, indent=2)
        logger.info(f"\nReport saved to {filepath}")


def main():
    runner = SystemTestRunner()
    runner.run_all()


if __name__ == "__main__":
    main()

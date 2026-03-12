"""
SSH Log Parser — real-time parsing of /var/log/auth.log entries.

Extracts structured fields from sshd log lines:
  - timestamp, IP, port, username, login status
  - Computes per-event feature vectors for AI model inference

Handles both rsyslog format (Ubuntu default) and journalctl format.
"""

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

SSHD_FAILED_RE = re.compile(
    r"(?P<timestamp>\w+\s+\d+\s+\d+:\d+:\d+)\s+"
    r"(?P<hostname>\S+)\s+sshd\[(?P<pid>\d+)\]:\s+"
    r"Failed password for (?:invalid user )?(?P<username>\S+)\s+"
    r"from\s+(?P<ip>\d+\.\d+\.\d+\.\d+)\s+port\s+(?P<port>\d+)"
)

SSHD_ACCEPTED_RE = re.compile(
    r"(?P<timestamp>\w+\s+\d+\s+\d+:\d+:\d+)\s+"
    r"(?P<hostname>\S+)\s+sshd\[(?P<pid>\d+)\]:\s+"
    r"Accepted (?:password|publickey) for (?P<username>\S+)\s+"
    r"from\s+(?P<ip>\d+\.\d+\.\d+\.\d+)\s+port\s+(?P<port>\d+)"
)

SSHD_INVALID_USER_RE = re.compile(
    r"(?P<timestamp>\w+\s+\d+\s+\d+:\d+:\d+)\s+"
    r"(?P<hostname>\S+)\s+sshd\[(?P<pid>\d+)\]:\s+"
    r"Invalid user (?P<username>\S+)\s+"
    r"from\s+(?P<ip>\d+\.\d+\.\d+\.\d+)\s+port\s+(?P<port>\d+)"
)

SSHD_CONNECTION_CLOSED_RE = re.compile(
    r"(?P<timestamp>\w+\s+\d+\s+\d+:\d+:\d+)\s+"
    r"(?P<hostname>\S+)\s+sshd\[(?P<pid>\d+)\]:\s+"
    r"Connection closed by (?:authenticating user \S+ )?(?P<ip>\d+\.\d+\.\d+\.\d+)"
)


@dataclass
class SSHLogEntry:
    """Parsed SSH log entry."""
    raw_line: str
    timestamp: datetime
    timestamp_unix: float
    hostname: str
    pid: int
    event_type: str
    username: Optional[str]
    src_ip: Optional[str]
    src_port: Optional[int]
    login_success: bool


class SSHLogParser:
    """Parser for SSH authentication log entries."""

    def __init__(self, year=None):
        """
        Args:
            year: Year to use for timestamps (auth.log doesn't include year).
                  Defaults to current year.
        """
        self.year = year or datetime.now().year
        self._parse_count = 0
        self._error_count = 0

    def parse_line(self, line: str) -> Optional[SSHLogEntry]:
        """
        Parse a single auth.log line into an SSHLogEntry.
        Returns None if the line is not an SSH authentication event.
        """
        line = line.strip()
        if not line or "sshd" not in line:
            return None

        # Try each pattern in order of frequency
        for pattern, event_type, success in [
            (SSHD_FAILED_RE, "auth_failure", False),
            (SSHD_ACCEPTED_RE, "auth_success", True),
            (SSHD_INVALID_USER_RE, "invalid_user", False),
            (SSHD_CONNECTION_CLOSED_RE, "connection_closed", False),
        ]:
            match = pattern.search(line)
            if match:
                self._parse_count += 1
                groups = match.groupdict()
                ts = self._parse_timestamp(groups.get("timestamp", ""))
                return SSHLogEntry(
                    raw_line=line,
                    timestamp=ts,
                    timestamp_unix=ts.timestamp() if ts else 0,
                    hostname=groups.get("hostname", ""),
                    pid=int(groups.get("pid", 0)),
                    event_type=event_type,
                    username=groups.get("username"),
                    src_ip=groups.get("ip"),
                    src_port=int(groups.get("port", 0)) if groups.get("port") else None,
                    login_success=success,
                )

        return None

    def _parse_timestamp(self, ts_str: str) -> datetime:
        """Parse syslog timestamp format (e.g., 'Mar 11 14:23:01')."""
        try:
            dt = datetime.strptime(f"{self.year} {ts_str}", "%Y %b %d %H:%M:%S")
            return dt
        except ValueError:
            try:
                dt = datetime.strptime(f"{self.year} {ts_str}", "%Y %b  %d %H:%M:%S")
                return dt
            except ValueError:
                self._error_count += 1
                return datetime.now()

    def parse_file(self, filepath: str):
        """Generator that yields SSHLogEntry objects from a log file."""
        with open(filepath, "r", errors="replace") as f:
            for line in f:
                entry = self.parse_line(line)
                if entry:
                    yield entry

    def get_stats(self) -> dict:
        return {
            "parsed": self._parse_count,
            "errors": self._error_count,
        }

"""
Fail2Ban Integration — AI-driven IP blocking via Fail2Ban CLI.

This module bridges AI detection output with Fail2Ban's blocking mechanism.
When the DynamicThresholdEngine determines an IP should be blocked,
this module executes the ban through Fail2Ban's client interface.

Key advantages over standalone Fail2Ban:
  - AI can detect attacks after 2-3 failures (vs Fail2Ban's default 5)
  - Dynamic threshold adapts to traffic patterns
  - Behavioral analysis catches slow/distributed attacks
"""

import logging
import os
import subprocess
import time
from collections import defaultdict
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)


class Fail2BanManager:
    """Interface to Fail2Ban for AI-driven IP management."""

    def __init__(self, jail_name="sshd", dry_run=False):
        """
        Args:
            jail_name: Fail2Ban jail to operate on.
            dry_run: If True, log actions but don't execute them.
        """
        self.jail_name = jail_name
        self.dry_run = dry_run

        self._banned_ips: Set[str] = set()
        self._ban_history: List[dict] = []
        self._ban_counts: Dict[str, int] = defaultdict(int)

    def ban_ip(self, ip: str, reason: str = "",
               duration: int = 3600) -> bool:
        """
        Ban an IP address via Fail2Ban.

        Args:
            ip: IP address to ban.
            reason: Reason for banning (logged).
            duration: Ban duration in seconds (informational, actual
                      duration controlled by Fail2Ban jail config).

        Returns:
            True if ban was successful.
        """
        if ip in self._banned_ips:
            logger.debug(f"IP {ip} already banned, skipping")
            return True

        if self.dry_run:
            logger.info(f"[DRY RUN] Would ban IP {ip} | Reason: {reason}")
            self._record_ban(ip, reason, success=True)
            return True

        cmd = f"fail2ban-client set {self.jail_name} banip {ip}"
        success = self._execute(cmd)

        if success:
            self._banned_ips.add(ip)
            logger.info(f"BANNED IP {ip} via Fail2Ban | Reason: {reason}")
        else:
            logger.error(f"Failed to ban IP {ip}")

        self._record_ban(ip, reason, success)
        return success

    def unban_ip(self, ip: str) -> bool:
        """Unban an IP address."""
        if ip not in self._banned_ips and not self.dry_run:
            logger.debug(f"IP {ip} not in banned list")

        if self.dry_run:
            logger.info(f"[DRY RUN] Would unban IP {ip}")
            self._banned_ips.discard(ip)
            return True

        cmd = f"fail2ban-client set {self.jail_name} unbanip {ip}"
        success = self._execute(cmd)

        if success:
            self._banned_ips.discard(ip)
            logger.info(f"UNBANNED IP {ip}")

        return success

    def get_banned_ips(self) -> Set[str]:
        """Get currently banned IPs (from Fail2Ban status)."""
        if self.dry_run:
            return self._banned_ips

        cmd = f"fail2ban-client status {self.jail_name}"
        result = self._execute(cmd, capture=True)
        if result and "Banned IP list:" in result:
            line = result.split("Banned IP list:")[1].strip()
            ips = set(line.split()) if line else set()
            self._banned_ips = ips
            return ips
        return self._banned_ips

    def get_status(self) -> Optional[str]:
        """Get Fail2Ban jail status."""
        if self.dry_run:
            return f"[DRY RUN] Jail: {self.jail_name}, Banned: {len(self._banned_ips)}"

        cmd = f"fail2ban-client status {self.jail_name}"
        return self._execute(cmd, capture=True)

    def is_banned(self, ip: str) -> bool:
        """Check if an IP is currently banned."""
        return ip in self._banned_ips

    def _execute(self, cmd: str, capture: bool = False):
        """Execute a shell command."""
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True,
                text=True, timeout=10,
            )
            if result.returncode != 0:
                logger.error(f"Command failed: {cmd}\n  stderr: {result.stderr}")
                return False if not capture else None
            return True if not capture else result.stdout
        except subprocess.TimeoutExpired:
            logger.error(f"Command timed out: {cmd}")
            return False if not capture else None
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            return False if not capture else None

    def _record_ban(self, ip: str, reason: str, success: bool):
        """Record ban action in history."""
        self._ban_counts[ip] += 1
        self._ban_history.append({
            "timestamp": time.time(),
            "ip": ip,
            "action": "ban",
            "reason": reason,
            "success": success,
            "ban_count": self._ban_counts[ip],
        })

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------
    def get_statistics(self) -> dict:
        """Get ban statistics."""
        return {
            "currently_banned": len(self._banned_ips),
            "total_bans_issued": len(self._ban_history),
            "unique_ips_banned": len(self._ban_counts),
            "top_banned_ips": sorted(
                self._ban_counts.items(),
                key=lambda x: x[1], reverse=True
            )[:10],
            "recent_bans": self._ban_history[-10:],
        }

    def get_ban_history(self) -> List[dict]:
        return self._ban_history

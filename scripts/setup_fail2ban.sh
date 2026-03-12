#!/bin/bash
# Fail2Ban Installation and Configuration Script
# Run as root: sudo bash setup_fail2ban.sh

set -e

echo "============================================"
echo "  Fail2Ban Setup for SSH AI Project"
echo "============================================"

# 1. Install Fail2Ban
echo "[1/4] Installing Fail2Ban..."
apt-get update
apt-get install -y fail2ban

# 2. Copy configuration
echo "[2/4] Configuring Fail2Ban..."
cp /opt/capstone-project/config/fail2ban/jail.local /etc/fail2ban/jail.local

# 3. Enable and start
echo "[3/4] Starting Fail2Ban..."
systemctl enable fail2ban
systemctl start fail2ban

# 4. Verify
echo "[4/4] Verifying installation..."
fail2ban-client status
echo ""
fail2ban-client status sshd

echo ""
echo "============================================"
echo "  Fail2Ban Setup Complete!"
echo "============================================"
echo "  Config: /etc/fail2ban/jail.local"
echo "  Status: fail2ban-client status sshd"
echo "  Logs:   /var/log/fail2ban.log"
echo "============================================"

#!/usr/bin/env bash

echo "===== SYSOPS KIT:SYSTEM
INFORMATION====="

echo "Hostname: $(hostname)"
. /etc/os-release
echo "Operating System: $PRETTY_NAME"
echo "Kernel: $(uname -r)"
echo "Architecture: $(uname -m)"
echo "Uptime: $(uptime -p)"
echo "CPU Cores: $(nproc)"

echo ""
echo "===== MEMORY ====="
free -h

echo ""
echo "===== DISK USAGE ====="
df -h /

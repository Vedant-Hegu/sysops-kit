#!/usr/bin/env bash

# SysOps Kit - System Information Module

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/logger.sh"

log_info "System information module started"

echo "===== SYSOPS KIT: SYSTEM INFORMATION ====="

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

log_info "System information module completed"

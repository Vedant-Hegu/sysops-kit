#!/usr/bin/env bash

# SysOps Kit - Process Monitor

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/logger.sh"

log_info "Process monitor started"

echo "===== SYSOPS KIT: PROCESS MONITOR ====="
echo ""

TOTAL=$(ps -e --no-headers | wc -l)
echo "Total Processes: $TOTAL"

echo ""
echo "===== TOP 5 CPU CONSUMING PROCESSES ====="
ps -eo pid,comm,%cpu --sort=-%cpu | head -n 6

echo ""
echo "===== TOP 5 MEMORY CONSUMING PROCESSES ====="
ps -eo pid,comm,%mem --sort=-%mem | head -n 6

log_info "Process monitor completed"

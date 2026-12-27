#!/usr/bin/env bash

# SysOps Kit - System Health Monitor

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$PROJECT_DIR/modules/logger.sh"

log_info "System health monitor started"

echo "===== SYSOPS KIT: SYSTEM HEALTH ====="
echo ""

# Disk usage
echo "===== DISK HEALTH ====="
df -h /
DISK_USAGE=$(df / | awk 'NR==2 {gsub("%","",$5); print $5}')

# Memory usage
echo ""
echo "===== MEMORY HEALTH ====="
free -h
MEM_USAGE=$(free | awk '/Mem:/ {printf "%.0f", $3/$2 * 100}')

# CPU load
echo ""
echo "===== CPU LOAD ====="
uptime
CPU_LOAD=$(awk '{print $1}' /proc/loadavg)

# Health assessment
echo ""
echo "===== HEALTH ASSESSMENT ====="

STATUS="HEALTHY"

if [ "$DISK_USAGE" -ge 90 ] || [ "$MEM_USAGE" -ge 90 ]; then
    STATUS="CRITICAL"
elif [ "$DISK_USAGE" -ge 75 ] || [ "$MEM_USAGE" -ge 75 ]; then
    STATUS="WARNING"
fi

echo "Disk Usage: ${DISK_USAGE}%"
echo "Memory Usage: ${MEM_USAGE}%"
echo "CPU Load (1 min): $CPU_LOAD"
echo "Overall Status: $STATUS"

if [ "$STATUS" = "CRITICAL" ]; then
    log_error "System health is CRITICAL"
elif [ "$STATUS" = "WARNING" ]; then
    log_warning "System health warning detected"
else
    log_info "System health is healthy"
fi

log_info "System health monitor completed"

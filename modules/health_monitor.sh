
#!/usr/bin/env bash

# SysOps Kit - Advanced System Health Monitor

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

source "$PROJECT_DIR/modules/logger.sh"

ALERT_FILE="$PROJECT_DIR/logs/alerts.log"

mkdir -p "$PROJECT_DIR/logs"
touch "$ALERT_FILE"

# Terminal colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BLUE='\033[0;34m'
RESET='\033[0m'
BOLD='\033[1m'

log_info "System health monitor started"

# Alert function
send_alert() {
    local level="$1"
    local message="$2"

    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [$level] $message" | tee -a "$ALERT_FILE"

    if [ "$level" = "CRITICAL" ]; then
        log_error "$message"
    else
        log_warning "$message"
    fi
}

# Dashboard header
clear
echo -e "${CYAN}${BOLD}"
echo "=========================================="
echo "          SYSOPS KIT HEALTH"
echo "=========================================="
echo -e "${RESET}"

# Disk monitoring
DISK_USAGE=$(df / | awk 'NR==2 {gsub("%","",$5); print $5}')

# Memory monitoring
MEM_USAGE=$(free | awk '/Mem:/ {printf "%.0f", $3/$2 * 100}')

# CPU load per core
CPU_LOAD=$(awk '{print $1}' /proc/loadavg)
CPU_CORES=$(nproc)
CPU_LIMIT=$(awk -v cores="$CPU_CORES" 'BEGIN {printf "%.2f", cores}')

echo -e "${BLUE}${BOLD}SYSTEM METRICS${RESET}"
echo "------------------------------------------"
echo -e "Disk Usage:   ${CYAN}${DISK_USAGE}%${RESET}"
echo -e "Memory Usage: ${CYAN}${MEM_USAGE}%${RESET}"
echo -e "CPU Load:     ${CYAN}${CPU_LOAD}${RESET}"
echo -e "CPU Cores:    ${CYAN}${CPU_CORES}${RESET}"

echo ""
echo -e "${BLUE}${BOLD}HEALTH ASSESSMENT${RESET}"
echo "------------------------------------------"

STATUS="HEALTHY"
WARNINGS=0
CRITICALS=0

# Disk assessment
if [ "$DISK_USAGE" -ge 90 ]; then
    echo -e "${RED}CRITICAL: Disk usage is ${DISK_USAGE}%${RESET}"
    send_alert "CRITICAL" "Disk usage reached ${DISK_USAGE}%"
    CRITICALS=$((CRITICALS + 1))
elif [ "$DISK_USAGE" -ge 75 ]; then
    echo -e "${YELLOW}WARNING: Disk usage is ${DISK_USAGE}%${RESET}"
    send_alert "WARNING" "Disk usage reached ${DISK_USAGE}%"
    WARNINGS=$((WARNINGS + 1))
else
    echo -e "${GREEN}OK: Disk usage normal${RESET}"
fi

# Memory assessment
if [ "$MEM_USAGE" -ge 90 ]; then
    echo -e "${RED}CRITICAL: Memory usage is ${MEM_USAGE}%${RESET}"
    send_alert "CRITICAL" "Memory usage reached ${MEM_USAGE}%"
    CRITICALS=$((CRITICALS + 1))
elif [ "$MEM_USAGE" -ge 75 ]; then
    echo -e "${YELLOW}WARNING: Memory usage is ${MEM_USAGE}%${RESET}"
    send_alert "WARNING" "Memory usage reached ${MEM_USAGE}%"
    WARNINGS=$((WARNINGS + 1))
else
    echo -e "${GREEN}OK: Memory usage normal${RESET}"
fi

# CPU load assessment
CPU_STATUS=$(awk -v load="$CPU_LOAD" -v cores="$CPU_CORES" \
    'BEGIN {
        ratio = load / cores
        if (ratio >= 1.0) print "CRITICAL"
        else if (ratio >= 0.75) print "WARNING"
        else print "HEALTHY"
    }')

if [ "$CPU_STATUS" = "CRITICAL" ]; then
    echo -e "${RED}CRITICAL: CPU load is high${RESET}"
    send_alert "CRITICAL" "CPU load per core is high: $CPU_LOAD"
    CRITICALS=$((CRITICALS + 1))
elif [ "$CPU_STATUS" = "WARNING" ]; then
    echo -e "${YELLOW}WARNING: CPU load elevated${RESET}"
    send_alert "WARNING" "CPU load per core is elevated: $CPU_LOAD"
    WARNINGS=$((WARNINGS + 1))
else
    echo -e "${GREEN}OK: CPU load normal${RESET}"
fi

# Overall status
echo ""
echo -e "${BLUE}${BOLD}OVERALL SYSTEM STATUS${RESET}"
echo "------------------------------------------"

if [ "$CRITICALS" -gt 0 ]; then
    STATUS="CRITICAL"
    echo -e "${RED}${BOLD}SYSTEM STATUS: CRITICAL${RESET}"
elif [ "$WARNINGS" -gt 0 ]; then
    STATUS="WARNING"
    echo -e "${YELLOW}${BOLD}SYSTEM STATUS: WARNING${RESET}"
else
    echo -e "${GREEN}${BOLD}SYSTEM STATUS: HEALTHY${RESET}"
fi

# Recommendations
echo ""
echo -e "${BLUE}${BOLD}RECOMMENDATIONS${RESET}"
echo "------------------------------------------"

if [ "$DISK_USAGE" -ge 75 ]; then
    echo "- Review large files and remove unnecessary data."
fi

if [ "$MEM_USAGE" -ge 75 ]; then
    echo "- Identify memory-heavy processes."
fi

if [ "$CPU_STATUS" != "HEALTHY" ]; then
    echo "- Inspect CPU-consuming processes."
fi

if [ "$STATUS" = "HEALTHY" ]; then
    echo -e "${GREEN}No action required. System operating normally.${RESET}"
fi

echo ""
echo -e "${CYAN}Alert history: $ALERT_FILE${RESET}"

log_info "System health monitor completed with status: $STATUS"


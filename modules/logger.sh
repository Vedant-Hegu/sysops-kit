#!/usr/bin/env bash

# SysOps Kit - Logging Module

LOG_DIR="$(dirname "$(dirname "${BASH_SOURCE[0]}")")/logs"
LOG_FILE="$LOG_DIR/sysops.log"

mkdir -p "$LOG_DIR"

log_info() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [INFO] $*" | tee -a "$LOG_FILE"
}

log_warning() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [WARNING] $*" | tee -a "$LOG_FILE"
}

log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [ERROR] $*" | tee -a "$LOG_FILE"
}

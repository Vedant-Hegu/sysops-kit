#!/usr/bin/env bash

echo "===== SYSOPS KIT:PROCESS MONITOR ====="
echo ""
echo "Total Processes: $(ps -e --no-headers | wc -l)"

echo ""
echo "===== TOP 5 CPU CONSUMING PROCESSES ====="
ps -eo pid,comm,%cpu --sort=-%cpu | head -n 6

echo ""
echo "===== TOP 5 MEMORY CONSUMING PROCESSES ====="
ps -eo pid,comm,%mem --sort=-%mem | head -n 6

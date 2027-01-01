# SysOps Kit

### Advanced Linux System Health Monitor

![Python](https://img.shields.io/badge/Python-3.12+-blue)
![Platform](https://img.shields.io/badge/Platform-Linux-green)
![Tests](https://img.shields.io/badge/Tests-36%20Passing-success)
![License](https://img.shields.io/badge/License-See%20LICENSE-lightgrey)

A terminal-based Linux system monitoring and administration toolkit built with Python, Textual, and Bash. SysOps Kit provides real-time visibility into system resources, process activity, network traffic, disk utilization, and system health through an interactive terminal dashboard.

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="SysOps Kit Main Dashboard" width="100%">
</p>

<p align="center">
  <strong>Real-time monitoring · Resource analytics · Intelligent alerts · Interactive TUI</strong>
</p>

---

## Overview

SysOps Kit is designed to make Linux system monitoring accessible through a lightweight, interactive terminal interface.

It combines Python-based monitoring and visualization with Bash-based system administration modules to provide a unified monitoring experience.

The application monitors CPU utilization, memory, swap, disk usage, network activity, and running processes. It also includes an alert engine that identifies abnormal resource utilization and tracks alert recovery.

## Features

### 1. System Monitoring Dashboard

- Real-time CPU utilization monitoring.
- Per-core CPU utilization.
- CPU performance history graph.
- RAM and swap utilization.
- Disk usage and available storage.
- Network download and upload activity.
- Network transfer statistics.
- Running process manager.
- Process information including PID, user, memory, CPU and status.

### 2. Resource Analytics

View historical resource statistics through a dedicated analytics screen.

<p align="center">
  <img src="docs/screenshots/analytics.png" alt="SysOps Kit Resource Analytics" width="100%">
</p>

Analytics includes:

- Average resource utilization.
- Minimum utilization.
- Maximum utilization.
- Number of collected samples.
- CPU, RAM, swap and disk statistics.

### 3. Intelligent Alert Engine

SysOps Kit includes a resource monitoring alert engine with:

- Warning and critical thresholds.
- Consecutive-sample confirmation.
- Alert escalation.
- Cooldown to suppress repeated notifications.
- Hysteresis-based recovery detection.
- Independent disk alert states.

Default thresholds:

| Resource | Warning | Critical |
|---|---:|---:|
| CPU | 85% | 95% |
| RAM | 90% | 95% |
| Disk | 90% | 95% |
| Swap | 80% | 95% |

### 4. Alert History

A dedicated screen displays recorded monitoring events.

<p align="center">
  <img src="docs/screenshots/alert-history.png" alt="SysOps Kit Alert History" width="100%">
</p>

It displays:

- Event timestamps.
- Affected resource.
- Alert severity.
- Recorded utilization.
- Active, cleared and resolved status.
- Summary of critical events, warnings and recoveries.

### 5. Process Management

- View running processes.
- Search processes by process name, PID or user.
- Sort processes by CPU utilization.
- Sort processes by memory utilization.

---

## Architecture

SysOps Kit uses a modular architecture that separates metric collection,
monitoring logic, alert evaluation and terminal presentation.

| Component | Responsibility |
|---|---|
| `metrics.py` | Collects and stores system resource metrics |
| `monitoring.py` | Coordinates monitoring and alert evaluation |
| `alerts.py` | Handles thresholds, escalation and recovery |
| `dashboard.py` | Displays the main monitoring interface |
| `analytics.py` | Displays historical resource statistics |
| `alert_history.py` | Displays recorded alert events |
| `graphs.py` | Renders resource monitoring graphs |

### Metric Retention

| Metrics | Retention |
|---|---:|
| CPU and network | 2 minutes |
| RAM, swap and disk | 60 minutes |

Metric histories are stored in memory and reset when the application exits.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Monitoring logic and application backend |
| Textual | Interactive terminal user interface |
| psutil | System and process metrics |
| Bash | Linux administration modules |
| Rich | Terminal rendering and formatting |
| unittest | Automated testing |
| Git | Version control |

---

## Project Structure

```text
sysops-kit/
│
├── app/
│   ├── core/
│   │   ├── alerts.py
│   │   ├── metrics.py
│   │   └── monitoring.py
│   │
│   ├── screens/
│   │   ├── dashboard.py
│   │   ├── analytics.py
│   │   └── alert_history.py
│   │
│   ├── widgets/
│   │   └── graphs.py
│   │
│   └── main.py
│
├── modules/
│   ├── health_monitor.sh
│   ├── logger.sh
│   ├── process_monitor.sh
│   └── system_info.sh
│
├── tests/
│
├── docs/
│   └── screenshots/
│
├── dashboard/
├── bin/
├── logs/
├── requirements.txt
└── README.md
```

---

## Installation

### Requirements

- Linux operating system.
- Python 3.12 or compatible Python version.
- Bash shell.
- pip.

### 1. Clone the repository

```bash
git clone https://github.com/Vedant-Hegu/sysops-kit.git
cd sysops-kit
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the environment

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the Application

Launch the interactive monitoring dashboard:

```bash
.venv/bin/python -m app.main
```

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `/` | Search processes |
| `C` | Sort processes by CPU |
| `M` | Sort processes by memory |
| `H` | Open alert history |
| `A` | Open resource analytics |
| `R` | Refresh dashboard |
| `Esc` | Return to dashboard |
| `Q` | Quit application |

---

## Testing

SysOps Kit uses Python's built-in `unittest` framework.

Run the complete test suite:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Current test status:

**36 tests passing.**

The test suite covers:

- Alert engine behaviour.
- Alert escalation and recovery.
- Dashboard alert status.
- Metrics history and retention.
- Resource analytics calculations.
- Disk monitoring.
- Monitoring service integration.
- Analytics and alert history screens.

---

## Current Limitations

- Alert history is stored in memory and resets when the application exits.
- Analytics are based on samples collected during the current application session.
- The application is currently focused on Linux environments.

## Future Improvements

- Persistent alert history using SQLite.
- Exportable resource analytics reports.
- Configurable alert thresholds.
- More detailed historical graphs.
- Improved monitoring notifications.
- Additional system health diagnostics.

---

## Contributing

Contributions, bug reports and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Run the automated tests.
5. Submit a pull request.

---

## License

See the [LICENSE](LICENSE) file for license information.

---

<p align="center">
  <strong>SysOps Kit</strong><br>
  Linux System Monitoring and Administration Toolkit
</p>

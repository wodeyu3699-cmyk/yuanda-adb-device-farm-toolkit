# YUANDA Android Device Farm ADB Toolkit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-green.svg)](https://www.python.org/)
[![ADB Compatible](https://img.shields.io/badge/Protocol-Standard%20ADB-orange.svg)](https://developer.android.com/tools/adb)

A lightweight, **zero-dependency Python 3 toolkit** for managing **20 to 60+ physical Android devices** over standard **ADB (Android Debug Bridge)** — built for QA testing labs, mobile automation engineers, AI agent clusters, and turnkey multi-device enclosures such as [YUANDA Phone Farm Box](https://phonefarmbox.store/).

> **Why open-source?** Hardware shouldn't lock you into closed, proprietary control software. Every script in this repository uses standard `adb` commands and the Python standard library only — inspect the code, run it on Windows / Linux / macOS, and integrate it directly with `scrcpy`, Appium, Auto.js, or AI agent workflows.

---

## Included Tools

| Script | Purpose | Typical Scale |
| :--- | :--- | :--- |
| [`scripts/device_health_check.py`](scripts/device_health_check.py) | Parallel health audit across all connected Android devices: status (`device` / `offline` / `unauthorized`), model, Android version, IP address, CPU/battery temperature, free storage, and CSV/JSON export. | 20–60+ devices |
| [`scripts/batch_install_apk.py`](scripts/batch_install_apk.py) | Multi-threaded batch APK installer with retry logic, optional `-r -g` flags (replace & grant runtime permissions), per-device timing, and clean pass/fail summary. | 20–60+ devices |
| [`scripts/usb_reconnect_monitor.py`](scripts/usb_reconnect_monitor.py) | 24/7 watchdog daemon that detects `offline` / dropped ADB nodes, logs USB/xHCI drop events, and automatically triggers `adb reconnect` / ADB-over-TCP recovery. | 24/7 unattended |

---

## Quick Start

### Prerequisites
- **Python 3.8+** (no `pip install` required — 100% standard library)
- **Android Platform Tools (`adb`)** installed and available in your system `PATH`
- USB Debugging enabled on your Android devices or motherboard cluster

### 1. Audit 20–60 Connected Devices in Seconds
```bash
# Live terminal table of all connected Android boards
python scripts/device_health_check.py

# Export fleet snapshot to CSV or JSON
python scripts/device_health_check.py --csv fleet_health.csv --json fleet_health.json
```

### 2. Batch Install an APK Across Every Online Node
```bash
# Install an APK across all connected devices in parallel (8 concurrent workers)
python scripts/batch_install_apk.py path/to/app.apk --workers 8 --grant-permissions

# Dry-run to preview target serials without installing
python scripts/batch_install_apk.py path/to/app.apk --dry-run
```

### 3. Monitor 24/7 Stability & Auto-Recover Offline Nodes
```bash
# Poll every 30 seconds and auto-reconnect dropped USB/OTG devices
python scripts/usb_reconnect_monitor.py --interval 30 --log monitor.log
```

---

## Hardware Architecture Notes (20–60+ Physical Android Devices)

Running 20 to 60 real smartphones 24/7 introduces three classic engineering bottlenecks that software alone cannot solve:

1. **Lithium Battery Swelling & Heat:** Keeping 20 retail smartphones continuously plugged in traps heat and degrades lithium-ion batteries. Battery-free, screenless Android motherboard enclosures with regulated direct DC power and active chassis cooling eliminate battery bloat risks for continuous workloads.
   - Read the technical breakdown: **[Phone Farm Box vs. Cloud Phone: 12-Month Cost & Thermal Safety Guide](https://phonefarmbox.store/phone-farm-box-vs-cloud-phone-cost-thermal-safety-guide/)**
2. **Wi-Fi Congestion vs. Wired OTG Ethernet LAN:** Above 15–20 active Android devices on one Wi-Fi router, airtime contention and DHCP drops cause frequent automation failures. Switching to wired OTG Ethernet LAN gives every node predictable local routing and clean wired VPN router support.
   - Read the networking guide: **[Wi-Fi vs. OTG Ethernet LAN for Phone Farm Boxes: Stability & Setup Guide](https://phonefarmbox.store/wifi-vs-otg-ethernet-lan-phone-farm-box-guide/)**
3. **PC Motherboard USB (xHCI) Endpoint Limits:** Consumer motherboards often drop devices past 12–16 simultaneous USB connections due to xHCI host controller endpoint limits and voltage sag. Powered 20/40/60-port industrial USB hubs and turnkey 20-board enclosures stabilize both power delivery and ADB enumeration.

---

## Compatible Physical Device Farm Hardware

This toolkit works with **any standard ADB-enabled Android device**, and is tested on [YUANDA Phone Farm Box](https://phonefarmbox.store/) hardware configurations:

- **20-Board Android Phone Farm Boxes** (Samsung S9+, S10, A90 Android 16, S20 FE, S22 & Google Pixel mainboards, battery-free 24/7 cooling): [Compare Models & Reference Prices](https://phonefarmbox.store/phone-farm-box/)
- **20 / 40 / 60-Port Powered Industrial USB Hubs** (for existing Android & iPhone fleets): [Official Store & Specifications](https://phonefarmbox.store/)
- **Samsung A90 20-Board Box (6 GB / 128 GB, Android 16)**: [Hardware Details](https://phonefarmbox.store/product/samsung-a90-phone-farm-box-20-mainboards-6-gb-128-gb-android-16-yuanda/)
- **Video Walkthroughs (TT Control, OTG LAN & Wired VPN Router Setup)**: [YUANDA Phone Farm Box on YouTube](https://www.youtube.com/@yuandaphonefarmbox)

---

## Contributing & License

Pull requests, bug reports, and device-specific ADB quirks are welcome. Released under the [MIT License](LICENSE).

*Maintained by [YUANDA Phone Farm Box](https://phonefarmbox.store/) — intended for lawful mobile QA testing, software development, and device fleet administration.*

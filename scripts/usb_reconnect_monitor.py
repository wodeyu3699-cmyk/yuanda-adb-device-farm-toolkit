#!/usr/bin/env python3
"""
24/7 ADB USB & OTG LAN Watchdog Monitor for Multi-Device Android Farms.

Detects dropped or offline ADB nodes, logs disconnect events, and attempts
automatic recovery via 'adb reconnect' (for USB) or 'adb connect' (for TCP/OTG).

Zero third-party dependencies (Python 3.8+ standard library only).
Project home: https://phonefarmbox.store/
"""

from __future__ import annotations

import argparse
import logging
import subprocess
import sys
import time
from typing import Dict, Set


def poll_adb_devices() -> Dict[str, str]:
    proc = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True,
        timeout=10.0,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "adb devices failed")

    states: Dict[str, str] = {}
    for line in proc.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2:
            states[parts[0]] = parts[1]
    return states


def recover_device(serial: str) -> str:
    if ":" in serial:
        # TCP/IP or OTG Ethernet ADB endpoint
        proc = subprocess.run(
            ["adb", "connect", serial],
            capture_output=True,
            text=True,
            timeout=10.0,
            encoding="utf-8",
            errors="replace",
        )
        return (proc.stdout + " " + proc.stderr).strip()

    proc = subprocess.run(
        ["adb", "-s", serial, "reconnect"],
        capture_output=True,
        text=True,
        timeout=10.0,
        encoding="utf-8",
        errors="replace",
    )
    return (proc.stdout + " " + proc.stderr).strip() or "reconnect issued"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="24/7 watchdog to detect and auto-reconnect offline ADB devices."
    )
    parser.add_argument("--interval", type=int, default=30, help="Polling interval in seconds (default: 30)")
    parser.add_argument("--log", dest="log_file", type=str, default=None, help="Optional log file path")
    parser.add_argument("--once", action="store_true", help="Run a single check pass and exit")
    args = parser.parse_args()

    handlers = [logging.StreamHandler(sys.stdout)]
    if args.log_file:
        handlers.append(logging.FileHandler(args.log_file, encoding="utf-8"))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=handlers,
    )

    known_online: Set[str] = set()
    logging.info("Starting YUANDA ADB Device Farm Watchdog (interval=%ss)", args.interval)

    try:
        while True:
            try:
                states = poll_adb_devices()
            except FileNotFoundError:
                logging.error("'adb' not found in PATH. Install Android Platform Tools.")
                sys.exit(1)
            except Exception as exc:
                logging.error("ADB poll failed: %s", exc)
                if args.once:
                    sys.exit(1)
                time.sleep(args.interval)
                continue

            current_online = {s for s, st in states.items() if st == "device"}
            offline_nodes = {s: st for s, st in states.items() if st != "device"}
            vanished = known_online - set(states.keys())

            for serial in sorted(vanished):
                logging.warning("Device vanished from ADB bus (possible USB/xHCI or power drop): %s", serial)
                if ":" in serial:
                    logging.info("Attempting TCP reconnect for %s -> %s", serial, recover_device(serial))

            for serial, st in sorted(offline_nodes.items()):
                logging.warning("Device %s is '%s' — attempting recovery...", serial, st)
                if st == "offline":
                    logging.info("Recovery output (%s): %s", serial, recover_device(serial))

            known_online |= current_online
            logging.info("Status: %d online | %d offline/unauth | %d tracked", len(current_online), len(offline_nodes), len(known_online))

            if args.once:
                break
            time.sleep(max(5, args.interval))
    except KeyboardInterrupt:
        logging.info("Watchdog stopped by user.")


if __name__ == "__main__":
    main()

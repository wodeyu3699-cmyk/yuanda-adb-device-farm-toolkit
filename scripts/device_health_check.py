#!/usr/bin/env python3
"""
Parallel ADB Health Check for 20-60+ Android Device Farms.

Collects connection state, model, Android version, local IP address,
temperature, and free storage across all attached ADB devices concurrently.

Zero third-party dependencies (Python 3.8+ standard library only).
Project home: https://phonefarmbox.store/
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import List, Optional, Tuple


@dataclass
class DeviceHealth:
    serial: str
    state: str
    model: str = "-"
    android_version: str = "-"
    ip_address: str = "-"
    temp_c: str = "-"
    battery_level: str = "-"
    free_storage: str = "-"
    note: str = ""


def run_adb(args: List[str], timeout: float = 8.0) -> Tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["adb", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", "adb not found in PATH"
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"


def list_adb_devices() -> List[Tuple[str, str]]:
    code, out, err = run_adb(["devices"], timeout=10.0)
    if code == 127:
        print("Error: 'adb' command not found. Install Android Platform Tools and add adb to PATH.", file=sys.stderr)
        sys.exit(1)
    if code != 0:
        print(f"Error running 'adb devices': {err or out}", file=sys.stderr)
        sys.exit(1)

    devices: List[Tuple[str, str]] = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2:
            devices.append((parts[0], parts[1]))
    return devices


def inspect_device(serial: str, state: str, timeout: float) -> DeviceHealth:
    info = DeviceHealth(serial=serial, state=state)
    if state != "device":
        info.note = "Check USB/OTG cable or USB debugging authorization"
        return info

    # Single combined shell call minimizes ADB round-trips on 40-60 device setups
    shell_cmd = (
        "echo MODEL=$(getprop ro.product.model); "
        "echo VER=$(getprop ro.build.version.release); "
        "echo IP=$(ip -4 addr show wlan0 2>/dev/null | grep -oE 'inet [0-9.]+' | head -n1 | awk '{print $2}'); "
        "echo ETH=$(ip -4 addr show eth0 2>/dev/null | grep -oE 'inet [0-9.]+' | head -n1 | awk '{print $2}'); "
        "echo BATT=$(dumpsys battery 2>/dev/null | grep -E 'level:|temperature:' | tr '\\n' ' '); "
        "echo DF=$(df -h /data 2>/dev/null | tail -n1)"
    )
    code, out, err = run_adb(["-s", serial, "shell", shell_cmd], timeout=timeout)
    if code != 0:
        info.note = err or "shell probe failed"
        return info

    kv = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()

    info.model = kv.get("MODEL") or "-"
    info.android_version = kv.get("VER") or "-"

    eth_ip = kv.get("ETH", "")
    wifi_ip = kv.get("IP", "")
    if eth_ip:
        info.ip_address = f"{eth_ip} (ETH)"
    elif wifi_ip:
        info.ip_address = f"{wifi_ip} (WiFi)"

    batt_raw = kv.get("BATT", "")
    temp_match = re.search(r"temperature:\s*(\d+)", batt_raw)
    if temp_match:
        temp_val = int(temp_match.group(1)) / 10.0
        info.temp_c = f"{temp_val:.1f}C"
        if temp_val >= 45.0:
            info.note = "High temperature warning"
    level_match = re.search(r"level:\s*(\d+)", batt_raw)
    if level_match:
        info.battery_level = f"{level_match.group(1)}%"

    df_parts = kv.get("DF", "").split()
    if len(df_parts) >= 4:
        info.free_storage = df_parts[3]

    return info


def print_table(results: List[DeviceHealth]) -> None:
    headers = ["Serial", "State", "Model", "Android", "IP Address", "Temp", "Free /data", "Note"]
    rows = [
        [r.serial, r.state, r.model, r.android_version, r.ip_address, r.temp_c, r.free_storage, r.note]
        for r in results
    ]
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))

    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print(fmt.format(*row))

    online = sum(1 for r in results if r.state == "device")
    offline = len(results) - online
    print(f"\nSummary: {len(results)} total | {online} online | {offline} offline/unauthorized")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parallel ADB health check for 20-60+ Android device farms."
    )
    parser.add_argument("--workers", type=int, default=16, help="Concurrent ADB worker threads (default: 16)")
    parser.add_argument("--timeout", type=float, default=8.0, help="Per-device ADB timeout in seconds (default: 8.0)")
    parser.add_argument("--csv", dest="csv_path", type=str, default=None, help="Optional CSV output file path")
    parser.add_argument("--json", dest="json_path", type=str, default=None, help="Optional JSON output file path")
    args = parser.parse_args()

    devices = list_adb_devices()
    if not devices:
        print("No ADB devices detected. Check USB/OTG connections and run 'adb devices'.")
        return

    results: List[DeviceHealth] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [
            pool.submit(inspect_device, serial, state, args.timeout)
            for serial, state in devices
        ]
        for fut in concurrent.futures.as_completed(futures):
            results.append(fut.result())

    results.sort(key=lambda r: (r.state != "device", r.serial))
    print_table(results)

    if args.csv_path:
        with open(args.csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(asdict(results[0]).keys()))
            writer.writeheader()
            for r in results:
                writer.writerow(asdict(r))
        print(f"Saved CSV report to: {args.csv_path}")

    if args.json_path:
        payload = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "total": len(results),
            "online": sum(1 for r in results if r.state == "device"),
            "devices": [asdict(r) for r in results],
        }
        with open(args.json_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        print(f"Saved JSON report to: {args.json_path}")


if __name__ == "__main__":
    main()

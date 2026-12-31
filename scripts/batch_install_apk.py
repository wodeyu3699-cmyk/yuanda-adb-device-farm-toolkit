#!/usr/bin/env python3
"""
Parallel Batch APK Installer for 20-60+ Android Device Farms.

Installs an APK across all online ADB devices concurrently with retry support
and per-device latency reporting.

Zero third-party dependencies (Python 3.8+ standard library only).
Project home: https://phonefarmbox.store/
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import subprocess
import sys
import time
from typing import List, Tuple


def get_online_serials() -> List[str]:
    try:
        proc = subprocess.run(
            ["adb", "devices"],
            capture_output=True,
            text=True,
            timeout=10.0,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError:
        print("Error: 'adb' not found in PATH.", file=sys.stderr)
        sys.exit(1)

    if proc.returncode != 0:
        print(f"Error listing ADB devices: {proc.stderr.strip()}", file=sys.stderr)
        sys.exit(1)

    serials: List[str] = []
    for line in proc.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])
    return serials


def install_on_device(
    serial: str,
    apk_path: str,
    replace_existing: bool,
    grant_permissions: bool,
    retries: int,
    timeout: float,
) -> Tuple[str, bool, float, str]:
    cmd = ["adb", "-s", serial, "install"]
    if replace_existing:
        cmd.append("-r")
    if grant_permissions:
        cmd.append("-g")
    cmd.append(apk_path)

    start = time.monotonic()
    last_msg = ""
    for attempt in range(1, retries + 2):
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )
            combined = (proc.stdout + " " + proc.stderr).strip()
            if proc.returncode == 0 and "Success" in combined:
                return serial, True, time.monotonic() - start, f"Success (attempt {attempt})"
            last_msg = combined or f"exit code {proc.returncode}"
        except subprocess.TimeoutExpired:
            last_msg = f"timeout after {timeout}s (attempt {attempt})"
        if attempt <= retries:
            time.sleep(2.0)

    return serial, False, time.monotonic() - start, last_msg


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Install an APK in parallel across 20-60+ connected Android devices."
    )
    parser.add_argument("apk", help="Path to the .apk file to install")
    parser.add_argument("--workers", type=int, default=8, help="Max concurrent installs (default: 8)")
    parser.add_argument("--retries", type=int, default=1, help="Retries on failure (default: 1)")
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-install timeout in seconds (default: 120)")
    parser.add_argument("--no-replace", action="store_true", help="Do not pass -r (fail if already installed)")
    parser.add_argument("--grant-permissions", action="store_true", help="Pass -g to grant runtime permissions")
    parser.add_argument("--dry-run", action="store_true", help="Show target devices without installing")
    args = parser.parse_args()

    apk_path = os.path.abspath(args.apk)
    if not os.path.isfile(apk_path):
        print(f"Error: APK file not found: {apk_path}", file=sys.stderr)
        sys.exit(1)

    serials = get_online_serials()
    if not serials:
        print("No online ADB devices found. Run 'adb devices' to check connections.")
        sys.exit(1)

    print(f"Target APK : {apk_path}")
    print(f"Online nodes: {len(serials)} | Workers: {args.workers}")
    if args.dry_run:
        for s in serials:
            print(f"  [DRY-RUN] would install on {s}")
        return

    ok_count = 0
    fail_list: List[Tuple[str, str]] = []
    t0 = time.monotonic()

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [
            pool.submit(
                install_on_device,
                s,
                apk_path,
                not args.no_replace,
                args.grant_permissions,
                args.retries,
                args.timeout,
            )
            for s in serials
        ]
        for fut in concurrent.futures.as_completed(futures):
            serial, ok, elapsed, msg = fut.result()
            status = "PASS" if ok else "FAIL"
            print(f"[{status}] {serial:<24} ({elapsed:5.1f}s)  {msg}")
            if ok:
                ok_count += 1
            else:
                fail_list.append((serial, msg))

    total_time = time.monotonic() - t0
    print(f"\nCompleted in {total_time:.1f}s: {ok_count}/{len(serials)} succeeded, {len(fail_list)} failed.")
    if fail_list:
        sys.exit(2)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Test 01 - toolchain gate: the lceda-pro CLI is present and usable.

Expected result: PASS when the 嘉立创EDA专业版 client (>= v4.1.70) is installed and the
CLI answers `--help` and `mode query` with a valid JSON envelope.
Run:  python tests/test_01_toolchain.py
"""
import json
import re
import shutil
import subprocess
import sys

CLI = shutil.which("lceda-pro") or shutil.which("lceda-pro.exe")


def main():
    assert CLI, "lceda-pro not found on PATH (install 嘉立创EDA专业版 desktop client 4.1.70+)"
    r = subprocess.run([CLI, "--help"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    out = r.stdout or ""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", out)
    assert m, "cannot parse client version from --help"
    ver = tuple(int(x) for x in m.groups())
    print("client version:", ".".join(map(str, ver)))
    assert ver >= (4, 1, 70), f"client too old: {ver}"

    r2 = subprocess.run([CLI, "mode", "query"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    j = json.loads(r2.stdout)
    assert j.get("ok"), f"mode query failed: {j}"
    mode = j["value"]["mode"]
    print("run mode:", mode)
    assert mode in ("ONLINE", "HALF_OFFLINE", "OFFLINE"), f"unexpected mode {mode}"
    print("PASS test_01_toolchain")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)

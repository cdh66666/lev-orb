#!/usr/bin/env python3
"""Test 04 - ERC gate: the schematic passes the editor's electrical rule check with 0 violations.

This is an integration test: it drives the running desktop client through
workflow/levorb.py (which opens the project headless if no session is alive), runs
SCH_Drc.check(strict=true) and stores build/erc_report.json.

Expected result: PASS when erc_report.json has count == 0 (no errors, no warnings).
Run:  python tests/test_04_erc_clean.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "hardware" / "build" / "erc_report.json"


def main():
    r = subprocess.run([sys.executable, str(ROOT / "workflow" / "levorb.py"), "erc"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert r.returncode == 0, f"erc run failed: {r.stderr[:400]}"
    rep = json.loads(REPORT.read_text(encoding="utf-8"))
    count = rep.get("count")
    print("ERC violations:", count, "| consistent:", rep.get("consistent"))
    assert count == 0, f"ERC not clean: {count} violations, first: {rep.get('violations', [])[:3]}"
    print("PASS test_04_erc_clean")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)

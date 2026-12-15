#!/usr/bin/env python3
"""Run every tests/test_*.py in order and print a summary.

Usage:  python tests/run_all.py
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    tests = sorted(HERE.glob("test_*.py"))
    results = []
    for t in tests:
        r = subprocess.run([sys.executable, str(t)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=420)
        ok = r.returncode == 0 and "PASS" in (r.stdout or "")
        tail = (r.stdout or "").strip().splitlines()[-1:] or [r.stderr.strip()[:200]]
        results.append((t.name, ok, tail[0] if tail else ""))
        print(("PASS " if ok else "FAIL ") + t.name + "  " + (tail[0] if tail else ""))
    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

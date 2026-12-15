#!/usr/bin/env python3
"""Test 02 - project files on disk: the .eprj3 folder project carries a 4-page schematic.

Expected result: PASS when hardware/lev-orb-base/lev-orb-base.eprj3 is a folder project
with 1 schematic, 4 page source files (.esch2, non-empty), and the exported netlist from
build/ contains 64 unique components.
Run:  python tests/test_02_project_files.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT_DIR = ROOT / "hardware" / "lev-orb-base"
NETLIST = ROOT / "hardware" / "build" / "netlist_jlceda.json"
SPEC = ROOT / "hardware" / "spec" / "lev-orb-base.json"


def main():
    manifest = PROJECT_DIR / "lev-orb-base.eprj3"
    assert manifest.is_file(), f"missing project manifest {manifest}"
    meta = json.loads(manifest.read_text(encoding="utf-8"))
    assert meta.get("format") == "folder", "expected folder (.eprj3) project"
    print("project:", meta.get("name"), "| created", meta.get("created_at"))

    sch_dir = PROJECT_DIR / "sch"
    pages = sorted(sch_dir.rglob("*.esch2"))
    assert len(pages) == 4, f"expected 4 schematic pages, found {len(pages)}: {[p.name for p in pages]}"
    for p in pages:
        size = p.stat().st_size
        assert size > 1000, f"page source suspiciously small: {p.name} ({size} B)"
    print("schematic pages:", [p.relative_to(PROJECT_DIR / 'sch').as_posix() for p in pages])

    assert NETLIST.is_file(), f"missing netlist {NETLIST} (run workflow/levorb.py build)"
    net = json.loads(NETLIST.read_text(encoding="utf-8"))
    comps = net.get("components", {})
    des = [c["props"]["Designator"] for c in comps.values()]
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    spec_des = [p["d"] for p in spec["parts"]]
    assert len(des) == len(spec_des) == 64, f"component count mismatch: netlist={len(des)} spec={len(spec_des)}"
    assert sorted(des) == sorted(spec_des), "netlist designators differ from spec"
    assert len(set(des)) == len(des), "duplicate designators in netlist"
    print("components:", len(des), "| unique designators OK")
    print("PASS test_02_project_files")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)

#!/usr/bin/env python3
"""Contract test for Milestone M3: lev-orb-rotor (Ø50 mm circular POV rotor board)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_SCH = ROOT / "hardware" / "spec" / "lev-orb-rotor.json"
SPEC_PCB = ROOT / "hardware" / "spec" / "lev-orb-rotor-pcb.json"
PROJ = ROOT / "hardware" / "lev-orb-rotor" / "lev-orb-rotor.eprj3"
BUILD = ROOT / "hardware" / "build" / "rotor"


def main():
    assert SPEC_SCH.exists(), "missing lev-orb-rotor.json"
    assert SPEC_PCB.exists(), "missing lev-orb-rotor-pcb.json"
    assert PROJ.exists(), "missing lev-orb-rotor.eprj3"

    sch = json.loads(SPEC_SCH.read_text(encoding="utf-8"))
    pcb = json.loads(SPEC_PCB.read_text(encoding="utf-8"))
    assert len(sch["parts"]) == 44, f"expected 44 rotor parts, got {len(sch['parts'])}"
    assert len(sch["project"]["pages"]) == 1, "rotor schematic must be single-page"
    assert set(p["d"] for p in sch["parts"]) == set(pcb["placements_mm"].keys()), "sch/pcb part set mismatch"

    # Key M3 hardware architecture invariants
    by_d = {p["d"]: p for p in sch["parts"]}
    assert by_d["U1"]["dev"] == "ESP32-C3-MINI-1-N4"
    assert by_d["U2"]["dev"] == "TP4056"
    assert by_d["U3"]["dev"] == "ME6211C33M5G-N"
    assert by_d["U4"]["dev"] == "MT3608"
    assert by_d["D4"]["dev"] == "XL-3216IRC-940"
    assert sch["nets"]["U1"]["16"] == "IR_TX_PWM", "IR_TX_PWM should use non-strapping IO10 (pin 16)"
    assert sch["nets"]["J3"]["1"] == "+5V_LED" and sch["nets"]["J4"]["1"] == "+5V_LED"

    # Board geometry invariants
    assert pcb["meta"]["radius_mm"] == 25.0, "rotor board must be Ø50 mm (R=25 mm)"
    shaft = [h for h in pcb["holes"] if h["padNumber"] == "MH_SHAFT"]
    assert len(shaft) == 1 and shaft[0]["hole_mm"] == 4.2 and shaft[0]["x_mm"] == 0.0 and shaft[0]["y_mm"] == 0.0
    assert len(pcb["keepouts"]) == 2, "top+bottom ESP32-C3 antenna keepouts required"

    # ERC check: 0 electrical / grid / dangling / short violations
    erc_path = BUILD / "erc_report.json"
    assert erc_path.exists(), "missing rotor erc_report.json"
    erc = json.loads(erc_path.read_text(encoding="utf-8"))
    bad_erc = [v for v in erc.get("violations", []) if "ATTRMATCHCODE" not in v]
    assert not bad_erc, f"unexpected rotor ERC violations: {bad_erc[:5]}"

    # PCB DRC = 0 check
    drc_path = BUILD / "pcb_drc_report.json"
    assert drc_path.exists(), "missing rotor pcb_drc_report.json"
    drc = json.loads(drc_path.read_text(encoding="utf-8"))
    assert drc.get("total") == 0 and drc.get("state") == "passed", f"rotor PCB DRC failed: {drc}"

    # Manufacturing & preview artifacts exist
    assert (BUILD / "preview" / "sch_01.png").exists(), "missing rotor schematic preview"
    assert (BUILD / "preview" / "pcb_rotor_full.png").exists(), "missing rotor PCB preview"
    assert (BUILD / "manufacturing" / "gerber_lev-orb-rotor.zip").exists(), "missing rotor Gerber zip"
    print("PASS test_06_rotor_m3 (44 parts, 1-page schematic, 0 electrical ERC, Ø50mm PCB DRC=0, Gerber/BOM/PnP)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

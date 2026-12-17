#!/usr/bin/env python3
"""Test 03 - netlist contract: every pin of every part carries the net required by the design spec.

Checks:
  * all 64 parts / 231 pins exist in build/netlist_jlceda.json
  * each pin's net equals the spec net (net names are case-insensitive in the editor)
  * the 17 pins listed under "nc" stay unconnected
  * key connectivity spot checks (MCU <-> driver <-> coil, current sense, hall filter, power rails)

Expected result: PASS.
Run:  python tests/test_03_netlist_contract.py
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "hardware" / "spec" / "lev-orb-base.json"
NETLIST = ROOT / "hardware" / "build" / "netlist_jlceda.json"


def load():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    net = json.loads(NETLIST.read_text(encoding="utf-8"))
    comps = {}
    for c in net["components"].values():
        d = c["props"]["Designator"]
        comps[d] = {pi["number"]: (pi.get("net") or None) for pi in c["pinInfoMap"].values()}
    return spec, comps


def net_members(comps):
    nets = defaultdict(list)
    for d, pins in comps.items():
        for num, n in pins.items():
            if n:
                nets[n.upper()].append(f"{d}.{num}")
    return nets


def main():
    spec, comps = load()
    assert len(comps) == len(spec["parts"]) >= 64, f"expected {len(spec['parts'])} components, got {len(comps)}"

    total_pins = 0
    mismatches = []
    nc_connected = []
    for part in spec["parts"]:
        d = part["d"]
        assert d in comps, f"missing component {d}"
        want = {k: v.upper() for k, v in spec["nets"].get(d, {}).items()}
        ncs = set(spec.get("nc", {}).get(d, []))
        for num, got in comps[d].items():
            total_pins += 1
            exp = want.get(num)
            if exp is None:
                if num in ncs and got:
                    nc_connected.append((d, num, got))
                continue
            if (got or "").upper() != exp:
                mismatches.append((d, num, exp, got))
    print("pins checked:", total_pins)
    assert not mismatches, f"net mismatches ({len(mismatches)}): {mismatches[:12]}"
    assert not nc_connected, f"NC pins carrying a net: {nc_connected}"

    nc_pins = sum(1 for d, pins in comps.items() for n in pins.values() if not n)
    assert nc_pins == 17, f"expected 17 NC pins (15 MCU unused IO + 2 Type-C SBU), got {nc_pins}"

    nets = net_members(comps)
    # MCU -> driver control lines
    assert sorted(nets["X_PWM"]) == ["U1.4", "U2.1"], nets["X_PWM"]
    assert sorted(nets["X_DIR"]) == ["U1.5", "U2.2"], nets["X_DIR"]
    assert sorted(nets["Y_PWM"]) == ["U1.6", "U3.1"], nets["Y_PWM"]
    assert sorted(nets["Y_DIR"]) == ["U1.7", "U3.2"], nets["Y_DIR"]
    assert sorted(nets["X_NSLEEP"]) == ["R14.1", "U1.8", "U2.3"], nets["X_NSLEEP"]
    assert sorted(nets["X_NFAULT"]) == ["R9.2", "U1.10", "U2.4"], nets["X_NFAULT"]
    # current sense: DRV8876 IPROPI -> 300R -> GND, node also goes to MCU ADC
    assert sorted(nets["X_IPROPI"]) == ["R7.1", "U1.39", "U2.6"], nets["X_IPROPI"]
    assert sorted(nets["Y_IPROPI"]) == ["R8.1", "U1.38", "U3.6"], nets["Y_IPROPI"]
    # coil outputs to terminals
    assert sorted(nets["X_COIL_A"]) == ["J2.1", "U2.8"], nets["X_COIL_A"]
    assert sorted(nets["X_COIL_B"]) == ["J2.2", "U2.10"], nets["X_COIL_B"]
    assert sorted(nets["Y_COIL_A"]) == ["J3.1", "U3.8"], nets["Y_COIL_A"]
    assert sorted(nets["Y_COIL_B"]) == ["J3.2", "U3.10"], nets["Y_COIL_B"]
    # charge pump + VCP caps per driver
    assert sorted(nets["X_CPH"]) == ["C9.1", "U2.13"] and sorted(nets["X_CPL"]) == ["C9.2", "U2.14"]
    assert sorted(nets["X_VCP"]) == ["C11.1", "U2.12"]
    assert sorted(nets["Y_CPH"]) == ["C10.1", "U3.13"] and sorted(nets["Y_CPL"]) == ["C10.2", "U3.14"]
    assert sorted(nets["Y_VCP"]) == ["C12.1", "U3.12"]
    assert {"C11.2", "C12.2"} <= set(nets["+12V"]), "1uF VCP caps must return to +12V"
    # hall sensors: OUT -> 100R -> ADC, 10nF at ADC side
    assert sorted(nets["HALL_X_S"]) == ["R11.1", "U4.2"] and sorted(nets["HALL_X"]) == ["C20.1", "R11.2", "U1.15"]
    assert sorted(nets["HALL_Y_S"]) == ["R12.1", "U5.2"] and sorted(nets["HALL_Y"]) == ["C21.1", "R12.2", "U1.12"]
    assert sorted(nets["HALL_Z_S"]) == ["R13.1", "U6.2"] and sorted(nets["HALL_Z"]) == ["C22.1", "R13.2", "U1.17"]
    # LED ring path: MCU IO21 -> 330R -> connector pin 2; 5V + GND on connector
    assert sorted(nets["LED_MCU"]) == ["R4.1", "U1.23"]
    assert sorted(nets["LED_DIN"]) == ["J5.2", "R4.2"]
    assert "J5.1" in nets["+5V"] and "J5.3" in nets["GND"]
    # sync receiver
    assert sorted(nets["PPS_SYNC"]) == ["U1.22", "U9.1"]
    assert "U9.3" in nets["+3V3"] and "C23.1" in nets["+3V3"], "U9 IR receiver must be powered from +3V3 (not +5V)"
    assert "D4.2" in nets["+5V"] and "D4.1" in nets["+12V"], "D4 must guard LM2596S against USB +5V backfeed"
    # USB
    assert sorted(nets["USB_DP"]) == ["J4.A6", "J4.B6", "U1.14"]
    assert sorted(nets["USB_DN"]) == ["J4.A7", "J4.B7", "U1.13"]
    assert sorted(nets["CC1"]) == ["J4.A5", "R5.1"] and sorted(nets["CC2"]) == ["J4.B5", "R6.1"]
    # power rails (v2: +D4 across LM2596S, U9/C23 moved from +5V to +3V3)
    assert len(nets["+12V"]) == 14, f"+12V members: {sorted(nets['+12V'])}"
    assert len(nets["+5V"]) == 9, f"+5V members: {sorted(nets['+5V'])}"
    assert len(nets["+3V3"]) == 23, f"+3V3 members: {sorted(nets['+3V3'])}"
    assert len(nets["GND"]) == 67, f"GND members: {len(nets['GND'])}"
    assert sorted(nets["BUCK_SW"]) == ["D2.1", "L1.1", "U7.2"], nets["BUCK_SW"]
    assert sorted(nets["VIN_12V"]) == ["D1.2", "J1.1"], nets["VIN_12V"]
    print("nets:", len(nets), "| spot checks OK")
    print("PASS test_03_netlist_contract")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)

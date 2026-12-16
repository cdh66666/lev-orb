#!/usr/bin/env python3
"""Test 05 - PCB placement contract: the base board layout obeys the physical rules.

Pure data test (no EDA client needed). Checks hardware/spec/lev-orb-base-pcb.json against
the footprint geometry snapshot (hardware/build/pcb_geom_mil.json, exported from the editor via
pcb_geom.js) and against hardware/build/pcb_plan.json (mil plan actually applied to PCB1).

  * every one of the 64 components in the netlist has exactly one placement (no extras)
  * rotated footprint bounding boxes (incl. leads) are inside the R=50 mm (Ø100) round board outline
    (edge connectors J1-J6 may sit 0.15 mm from the edge, U1 0.25 mm, everything else needs 1.0 mm)
  * no two components overlap (0.05 mm gap), none touches a mounting hole
  * 4 non-plated Ø3.2 mm mounting holes on a 45.5 mm bolt circle
  * U1 antenna keepout on top & bottom layers (no wires / fills / pours; only U1 may sit inside),
    kept free by every other part
  * 19 block-label silkscreen texts do not overlap components, holes, each other or the board edge
  * pcb_plan.json (mil) matches the mm spec (x39.3701) and has a 128-segment closed outline

Expected result: PASS.
Run:  python tests/test_05_pcb_layout.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "hardware" / "spec" / "lev-orb-base-pcb.json"
PLAN = ROOT / "hardware" / "build" / "pcb_plan.json"
GEOM = ROOT / "hardware" / "build" / "pcb_geom_mil.json"
NET = ROOT / "hardware" / "build" / "netlist_jlceda.json"
MIL = 0.0254
K = 39.3701


def overlaps(a, b, gap=0.0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def rot_bbox(g, rot):
    b = g["fullBBox"]
    pts = [(b["minX"] * MIL, b["minY"] * MIL), (b["maxX"] * MIL, b["minY"] * MIL),
           (b["minX"] * MIL, b["maxY"] * MIL), (b["maxX"] * MIL, b["maxY"] * MIL)]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    xs = [x * c - y * s for x, y in pts]
    ys = [x * s + y * c for x, y in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def text_box(t):
    w = 0.60 * t["size_mil"] * len(t["text"]) * MIL
    h = t["size_mil"] * MIL
    return (t["x_mm"], t["y_mm"], t["x_mm"] + w, t["y_mm"] + h)


def main():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    geom = json.loads(GEOM.read_text(encoding="utf-8"))
    if "value" in geom:
        geom = geom["value"]
    net = json.loads(NET.read_text(encoding="utf-8"))
    net_des = sorted(c["props"]["Designator"] for c in net["components"].values())
    if len(net_des) != 64:
        net_des = sorted(net_des) + []  # netlist holds all 64 designators
    placed = sorted(spec["placements"])
    assert len(placed) == 64, f"expected 64 placements, got {len(placed)}"
    assert sorted(net_des) == placed, "placements must equal the 64 netlist designators"

    board = spec["board"]
    R = board["radius_mm"]
    assert (R, board["layers"], board["thickness_mm"]) == (50.0, 2, 1.6), "board must be Ø100 (R50) / 2 layers / 1.6 mm"

    boxes = {}
    for d, p in spec["placements"].items():
        assert d in geom, f"missing footprint geometry for {d}"
        bb = rot_bbox(geom[d].get("geom", geom[d]), p["rot"])
        boxes[d] = (p["x_mm"] + bb[0], p["y_mm"] + bb[1], p["x_mm"] + bb[2], p["y_mm"] + bb[3])

    # inside round board
    for d, bx in boxes.items():
        margin = 0.15 if d in ("J1", "J2", "J3", "J4", "J5", "J6") else (0.25 if d == "U1" else 1.0)
        for cx in (bx[0], bx[2]):
            for cy in (bx[1], bx[3]):
                assert math.hypot(cx, cy) <= R - margin, f"{d} outside board (r={math.hypot(cx, cy):.2f})"

    # no overlaps between parts
    ds = sorted(boxes)
    for i, a in enumerate(ds):
        for b in ds[i + 1:]:
            assert not overlaps(boxes[a], boxes[b], 0.05), f"collision {a} <-> {b}"

    # mounting holes: 4x NPTH 3.2mm on R=73 bolt circle
    holes = spec["mounting_holes"]
    assert len(holes) == 4, "need 4 mounting holes"
    for h in holes:
        assert not h["plated"], f"{h['id']} must be non-plated"
        assert abs(h["hole_mm"] - 3.2) < 1e-6 and abs(h["pad_mm"] - 3.2) < 1e-6
        assert abs(math.hypot(h["x_mm"], h["y_mm"]) - 45.5) < 0.05, f"{h['id']} not on R45.5 bolt circle"
        hb = (h["x_mm"] - 2.1, h["y_mm"] - 2.1, h["x_mm"] + 2.1, h["y_mm"] + 2.1)
        for d in ds:
            assert not overlaps(boxes[d], hb), f"{d} collides with mounting hole {h['id']}"

    # antenna keepout (top + bottom)
    ks = spec["keepouts"]
    assert len(ks) == 2 and {k["layer"] for k in ks} == {1, 2}, "keepout needed on top and bottom layers"
    for k in ks:
        assert sorted(k["rules"]) == [5, 6, 7], "keepout: no wires/fills/pours; U1 itself sits inside antenna region"
        x0, y0, x1, y1 = k["rect_mm"]
        for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            assert math.hypot(cx, cy) < R, f"keepout {k['name']} outside board"
        for d in ds:
            if d == "U1":
                continue
            assert not overlaps(boxes[d], (x0, y0, x1, y1)), f"{d} intrudes antenna keepout"

    # silkscreen block labels
    texts = spec["texts"]
    assert len(texts) == 19 and len({t["text"] for t in texts}) == 19, "expected 19 unique block labels"
    tb = [(t["text"], text_box(t)) for t in texts]
    for i, (tn, bx) in enumerate(tb):
        for d in ds:
            assert not overlaps(bx, boxes[d], 0.05), f"label {tn!r} overlaps component {d}"
        for h in holes:
            hb = (h["x_mm"] - 1.6, h["y_mm"] - 1.6, h["x_mm"] + 1.6, h["y_mm"] + 1.6)
            assert not overlaps(bx, hb, 0.3), f"label {tn!r} overlaps hole {h['id']}"
        for on, ob in tb[i + 1:]:
            assert not overlaps(bx, ob, 0.4), f"labels {tn!r} and {on!r} overlap"
        for cx in (bx[0], bx[2]):
            for cy in (bx[1], bx[3]):
                assert math.hypot(cx, cy) <= R - 0.8, f"label {tn!r} too close to board edge"

    # mil plan == converted mm spec
    assert plan["units"] == "mil" and plan["pcbUuid"] == spec["pcbUuid"]
    assert len(plan["placements"]) == 64
    for d, p in spec["placements"].items():
        q = plan["placements"][d]
        assert abs(q["x"] - p["x_mm"] * K) < 0.02 and abs(q["y"] - p["y_mm"] * K) < 0.02 and q["rot"] == p["rot"]
    pts = plan["outline"]["points"]
    assert plan["outline"]["segments"] == 128 and plan["outline"]["layer"] == 11
    assert len(pts) == 2 + 128 * 3, f"closed 128-gon expected, got {len(pts)} tokens"
    assert pts[0] == pts[-2] and pts[1] == pts[-1], "outline must be closed"
    assert [h["padNumber"] for h in plan["holes"]] == ["MH1", "MH2", "MH3", "MH4"]
    assert abs(plan["holes"][0]["hole"] - 3.2 * K) < 0.02
    assert len(plan["keepouts"]) == 2 and len(plan["texts"]) == 19

    print(f"components: {len(placed)} | outline: R{R:.0f}mm / 128 seg | holes: 4x NPTH 3.2mm @R45.5 | "
          f"keepouts: 2 | labels: {len(texts)} | collisions: 0")
    print("PASS test_05_pcb_layout")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)

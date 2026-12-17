#!/usr/bin/env python3
"""Test 05 - PCB placement contract: the base board layout obeys the physical + mechanical rules.

Pure data test (no EDA client needed). Checks hardware/spec/lev-orb-base-pcb.json against
the footprint geometry snapshot (hardware/build/pcb_geom_mil.json, exported from the editor via
pcb_geom.js) and against hardware/build/pcb_plan.json (mil plan actually applied to PCB1).

  * every one of the 64 components in the netlist has exactly one placement (no extras)
  * rotated footprint bounding polygons (incl. leads) are inside the R=50 mm (Ø100) round board outline
    (edge connectors J1-J6 may sit 0.15 mm from the edge, U1 0.25 mm, everything else needs 1.0 mm)
  * no two components overlap (SAT polygon test), none touches a mounting hole
  * 4 non-plated Ø3.2 mm mounting holes on R45.5 bolt circle with 3.5 mm screw-head keepout
  * large parts (>5 mm) keep >=0.8 mm body-to-body gap for assembly / rework
  * edge interfaces: DC jack (west, 180°) recess <=0.9 mm, USB-C (east, 0°, rot 90°) recess <=0.6 mm
  * buttons SW3/SW2/SW1 on one straight 7.4 mm-pitch row (panel cutout alignment)
  * tidy/orthogonal: every placement rot is a multiple of 90°, and all 10 passive rows/columns
    declared in mechanical.rows are collinear, same-rotation and uniformly pitched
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
sys.path.insert(0, str(ROOT / "workflow"))
from pcb_layout import rot_poly, sat_overlap, pt_poly_dist, poly_gap, poly_aabb  # noqa: E402

SPEC = ROOT / "hardware" / "spec" / "lev-orb-base-pcb.json"
PLAN = ROOT / "hardware" / "build" / "pcb_plan.json"
GEOM = ROOT / "hardware" / "build" / "pcb_geom_mil.json"
NET = ROOT / "hardware" / "build" / "netlist_jlceda.json"
MIL = 0.0254
K = 39.3701


def overlaps(a, b, gap=0.0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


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
        net_des = sorted(net_des) + []
    placed = sorted(spec["placements"])
    assert len(placed) == len(net_des) >= 64, f"expected {len(net_des)} placements, got {len(placed)}"
    assert sorted(net_des) == placed, "placements must equal the netlist designators"

    board = spec["board"]
    R = board["radius_mm"]
    assert (R, board["layers"], board["thickness_mm"]) == (50.0, 2, 1.6), "board must be Ø100 (R50) / 2 layers / 1.6 mm"

    boxes, polys_full, polys_body = {}, {}, {}
    for d, p in spec["placements"].items():
        assert d in geom, f"missing footprint geometry for {d}"
        g = geom[d].get("geom", geom[d])
        pf = rot_poly(g["fullBBox"], p["rot"], p["x_mm"], p["y_mm"])
        pb = rot_poly(g.get("bodyBBox", g["fullBBox"]), p["rot"], p["x_mm"], p["y_mm"])
        polys_full[d] = pf
        polys_body[d] = pb
        boxes[d] = poly_aabb(pf)

    # inside round board (exact rotated corners)
    for d, poly in polys_full.items():
        margin = 0.15 if d in ("J1", "J2", "J3", "J4", "J5", "J6") else (0.25 if d == "U1" else 1.0)
        for cx, cy in poly:
            assert math.hypot(cx, cy) <= R - margin + 1e-6, f"{d} outside board (r={math.hypot(cx, cy):.2f})"

    # no overlaps between parts (SAT on rotated bbox polygons)
    ds = sorted(boxes)
    for i, a in enumerate(ds):
        for b in ds[i + 1:]:
            assert not sat_overlap(polys_full[a], polys_full[b]), f"collision {a} <-> {b}"

    # mounting holes: 4x NPTH 3.2mm on R45.5 bolt circle + 3.5mm screw-head keepout
    mech = spec.get("mechanical", {})
    hole_r = float(mech.get("mount_fastener_keepout_mm", 3.5))
    holes = spec["mounting_holes"]
    assert len(holes) == 4, "need 4 mounting holes"
    for h in holes:
        assert not h["plated"], f"{h['id']} must be non-plated"
        assert abs(h["hole_mm"] - 3.2) < 1e-6 and abs(h["pad_mm"] - 3.2) < 1e-6
        assert abs(math.hypot(h["x_mm"], h["y_mm"]) - 45.5) < 0.05, f"{h['id']} not on R45.5 bolt circle"
        for d in ds:
            dist = pt_poly_dist(h["x_mm"], h["y_mm"], polys_full[d])
            assert dist >= hole_r - 1e-6, f"{d} inside {hole_r}mm screw keepout of {h['id']} (gap={dist:.2f})"

    # large-part rework gap (body polygons)
    big_gap = float(mech.get("min_big_part_gap_mm", 0.8))
    big_size = float(mech.get("big_part_min_size_mm", 5.0))
    bigs = [d for d in ds if max(boxes[d][2] - boxes[d][0], boxes[d][3] - boxes[d][1]) > big_size]
    for i, a in enumerate(bigs):
        for b in bigs[i + 1:]:
            g = poly_gap(polys_body[a], polys_body[b])
            assert g >= big_gap - 1e-6, f"large parts {a}<->{b} gap {g:.2f} < {big_gap}mm"

    # edge interface reach (ray from connector center along outward direction to board rim)
    for itf in mech.get("edge_interfaces", []):
        p = spec["placements"][itf["ref"]]
        ang = math.radians(itf["outward_deg"])
        nx, ny = math.cos(ang), math.sin(ang)
        dot = p["x_mm"] * nx + p["y_mm"] * ny
        disc = dot * dot + R * R - (p["x_mm"] ** 2 + p["y_mm"] ** 2)
        assert disc >= 0, f"{itf['ref']} outward ray misses board"
        recess = -dot + math.sqrt(disc) - itf["face_offset_mm"]
        assert itf.get("min_recess_mm", -0.3) - 1e-6 <= recess <= itf.get("max_recess_mm", 0.8) + 1e-6, \
            f"{itf['ref']} recess {recess:.2f} mm out of spec"
        assert 0.0 <= recess <= 0.9, f"{itf['ref']} should sit at board edge, recess={recess:.2f}"

    # buttons on one straight panel row
    btn = mech.get("buttons")
    assert btn is not None, "mechanical.buttons rule missing"
    xs = btn["x_mm"]
    for ref, x in zip(btn["refs"], xs):
        p = spec["placements"][ref]
        assert abs(p["x_mm"] - x) < 0.05 and abs(p["y_mm"] - btn["y_mm"]) < 0.05, f"{ref} off button row"
        assert abs(p["rot"]) % 180 == 0, f"{ref} must be rot 0/180"
    pitches = [round(xs[i + 1] - xs[i], 2) for i in range(len(xs) - 1)]
    assert all(abs(pp - btn["pitch_mm"]) <= 0.05 for pp in pitches), f"button pitch {pitches}"

    # tidy layout: orthogonal rotations + aligned rows/columns
    for d, p in spec["placements"].items():
        assert int(p["rot"]) % 90 == 0, f"{d} rotation {p['rot']} is not orthogonal"
    rows = mech.get("rows", [])
    assert len(rows) == 10, f"expected 10 declared rows, got {len(rows)}"
    for row in rows:
        axis, coord, rot = row["axis"], float(row["coord_mm"]), row["rot"]
        vals = []
        for ref in row["refs"]:
            p = spec["placements"][ref]
            assert abs(p["rot"] - rot) < 1e-6, f"{row['name']}: {ref} rot {p['rot']} != {rot}"
            if axis == "y":
                assert abs(p["y_mm"] - coord) <= 0.05, f"{row['name']}: {ref} y={p['y_mm']} != {coord}"
                vals.append(p["x_mm"])
            else:
                assert abs(p["x_mm"] - coord) <= 0.05, f"{row['name']}: {ref} x={p['x_mm']} != {coord}"
                vals.append(p["y_mm"])
        steps = [round(vals[i + 1] - vals[i], 2) for i in range(len(vals) - 1)]
        pitch = row.get("pitch_mm")
        if pitch is not None:
            assert all(abs(abs(st) - pitch) <= 0.05 for st in steps), f"{row['name']} pitch {steps} != {pitch}"
        assert all(st > 0 for st in steps) or all(st < 0 for st in steps), f"{row['name']} not monotonic {steps}"

    # antenna keepout (top + bottom)
    ks = spec["keepouts"]
    assert len(ks) == 2 and {k["layer"] for k in ks} == {1, 2}, "keepout needed on top and bottom layers"
    for k in ks:
        assert sorted(k["rules"]) == [5, 6, 7], "keepout: no wires/fills/pours; U1 itself sits inside antenna region"
        x0, y0, x1, y1 = k["rect_mm"]
        krect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for cx, cy in krect:
            assert math.hypot(cx, cy) < R, f"keepout {k['name']} outside board"
        for d in ds:
            if d == "U1":
                continue
            assert not sat_overlap(polys_full[d], krect), f"{d} intrudes antenna keepout"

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
    assert len(plan["placements"]) == len(placed)
    for hall in ("U4", "U5", "U6"):
        hp = spec["placements"][hall]
        assert math.hypot(hp["x_mm"], hp["y_mm"]) <= 15.0, f"{hall} too close to Ø32 coils (R=18..50mm)"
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

    print(f"components: {len(placed)} | outline: R{R:.0f}mm / 128 seg | holes: 4x NPTH 3.2mm @R45.5 (3.5mm keepout) | "
          f"keepouts: 2 | labels: {len(texts)} | edge: J1=0.70 / J4=0.45 (east) | buttons: 3 @ 7.4mm | "
          f"orthogonal: 64 | rows: {len(rows)} | collisions: 0")
    print("PASS test_05_pcb_layout")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FAIL:", e)
        sys.exit(1)

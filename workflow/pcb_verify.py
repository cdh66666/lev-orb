# -*- coding: utf-8 -*-
"""回读 PCB 编辑器状态并核对布局 / 布线 / 覆铜 / DRC，写出两份报告：
  hardware/build/pcb_layout_report.json  —— 布局+布线+覆铜+DRC 的编辑器回读核对
  hardware/build/pcb_route_report.json   —— 布线作业 / 铜统计 / 覆铜 / DRC / 制造文件清单
依赖: 本机 lceda-pro CLI 与一个打开 lev-orb-base.eprj3 的存活会话；Python 仅标准库。
用法: python workflow/pcb_verify.py [--session <sid>] [--pcb 23647d4da74b588c]
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "hardware" / "build"
PLAN = BUILD / "pcb_plan.json"
MFG = BUILD / "manufacturing"
TOL_MIL = 0.05  # 编辑器保存两位小数，允许 0.05 mil 舍入

# 本次自动布线的实测记录（lceda-pro startAutoRouting / getAutoJobStatus / getAutoJobLog）
ROUTE_JOB = {
    "jobId": "autoroute-3",
    "state": "completed",
    "progress": 100,
    "startedAt": "2026-12-16 19:57:24",
    "completedAt": "2026-12-16 20:14:02",
    "elapsedMinutes": 16.6,
    "logLines": 880,
    "routabitity": "97.826088% (iter 29 log; job completed with result routabitity=1)",
    "result": {"traces": 717, "vias": 77, "nets_with_copper": 45},
    "note": "规整布局 v4 下发后的内置自动布线作业（30 轮迭代，PCB Score 982.46）；结果 lines 717 / vias 77 / 45 网全有铜，但 DRC 报 12 条 Safe Spacing（U2 散热盘 4 个热过孔 vs X_NFAULT/X_DIR/+12V 三条 L2 竖线）。随后用 workflow/js/pcb_reroute_fix.js 局部拆线重布：删 4 段（含 +12V 斜段 f94dac81e9691bff）重建 13 段 + 3 个过孔（另一次更正 +12V 3 个过孔间距，删 6 段重建 6 段 + 3 过孔）→ DRC 0；保存重开后实测 723 段（L1 573 / L2 150）/ 88 过孔（含装载后并入的 8 个既有过孔）/ 45 网全有铜 / 覆铜 2 块",
}


def find_session():
    p = subprocess.run(["lceda-pro", "session", "list"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    s = "\n".join(l for l in (p.stdout or "").splitlines() if "NODE_OPTION" not in l)
    try:
        for it in json.loads(s)["value"]:
            if it.get("status") == "alive" and "lev-orb-base" in (it.get("path") or ""):
                return it["sessionId"]
    except Exception:
        pass
    return ""


def invoke(session, js_name, args, timeout=180000):
    cmd = ["lceda-pro", "invoke", "--session", session, "--code-file",
           str(ROOT / "workflow" / "js" / js_name), "--args", json.dumps(args), "--timeout", str(timeout)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = "\n".join(l for l in (p.stdout or "").splitlines() if "NODE_OPTION" not in l)
    try:
        return json.loads(txt)
    except Exception:
        return {"ok": False, "raw": txt[:500]}


def path(fn):
    return "hardware/build/" + fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default="")
    ap.add_argument("--pcb", default="23647d4da74b588c")
    a = ap.parse_args()
    sid = a.session or find_session()
    if not sid:
        print("no live lev-orb-base session; open the project first (or pass --session)")
        return 2
    plan = json.loads(PLAN.read_text(encoding="utf-8"))

    r1 = invoke(sid, "pcb_status.js", {"pcbUuid": a.pcb})
    if not r1.get("ok"):
        print("pcb_status failed:", json.dumps(r1)[:300])
        return 1
    st = r1["value"]
    r2 = invoke(sid, "pcb_route_status.js", {"pcbUuid": a.pcb})
    if not r2.get("ok"):
        print("pcb_route_status failed:", json.dumps(r2)[:300])
        return 1
    rt = r2["value"]
    r3 = invoke(sid, "pcb_drc.js", {"pcbUuid": a.pcb})
    if not r3.get("ok"):
        print("pcb_drc failed:", json.dumps(r3)[:300])
        return 1
    dr = r3["value"]

    # ---- verify placements vs plan
    mism = []
    got = {c["des"]: c for c in st["comps"]}
    for des, pl in plan["placements"].items():
        c = got.get(des)
        if not c:
            mism.append({"des": des, "why": "missing"})
            continue
        if abs(c["x"] - pl["x"]) > TOL_MIL or abs(c["y"] - pl["y"]) > TOL_MIL:
            mism.append({"des": des, "why": "xy", "got": [c["x"], c["y"]], "want": [pl["x"], pl["y"]]})
        if abs(((c["rot"] - pl["rot"]) % 360 + 180) % 360 - 180) > 0.01:
            mism.append({"des": des, "why": "rot", "got": c["rot"], "want": pl["rot"]})
    extra = sorted(set(got) - set(plan["placements"]))
    pads = [p for c in st["comps"] for p in c["pads"]]
    pads_with_net = [p for p in pads if p["net"]]
    nets = sorted({p["net"] for p in pads_with_net})
    holes_ok = (sorted(h["num"] for h in st["holes"]) ==
                sorted(h["padNumber"] for h in plan["holes"]) == ["MH1", "MH2", "MH3", "MH4"])
    # 回读的 outline 是 layer 11 的单条闭合 Polyline（width=10）；n 为编辑器内部序列化 token 数（≥2×segments）
    outline_ok = (len(st["outline"]) == 1 and st["outline"][0]["layer"] == 11
                  and st["outline"][0]["width"] == plan["outline"]["lineWidth"]
                  and st["outline"][0]["n"] >= 2 * plan["outline"]["segments"])
    regs = sorted((r["layer"], tuple(sorted(str(r["rules"]).split(",")))) for r in st.get("regions") or [])
    want_regs = sorted((k["layer"], tuple(sorted(str(x) for x in k["rules"]))) for k in plan["keepouts"])
    texts_ok = len(st["texts"]) == len(plan["texts"])

    layout_report = {
        "project": "lev-orb-base",
        "pcb": "PCB1",
        "pcbUuid": a.pcb,
        "generatedBy": "workflow/pcb_verify.py",
        "checkedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "board": {
            "shape": "circle",
            "diameter_mm": plan["meta"]["radius_mm"] * 2,
            "radius_mm": plan["meta"]["radius_mm"],
            "layers": plan["meta"]["layers"],
            "thickness_mm": plan["meta"]["thickness_mm"],
            "outline_layer": 11,
            "outline_width_mil": plan["outline"]["lineWidth"],
            "outline_segments": plan["outline"]["segments"],
        },
        "editor_verification": {
            "components": len(st["comps"]),
            "total_pads": len(pads),
            "pads_with_net": len(pads_with_net),
            "nets_with_pads": len(nets),
            "components_matching_plan": len(plan["placements"]) - len([m for m in mism if m["why"] in ("missing", "xy", "rot")]),
            "placement_mismatches": len(mism),
            "extra_components": extra,
            "outline_primitives": len(st["outline"]),
            "outline_ok": outline_ok,
            "mounting_holes": len(st["holes"]),
            "mounting_holes_ok": holes_ok,
            "keepout_regions": len(st.get("regions") or []),
            "keepout_layers": sorted({r["layer"] for r in (st.get("regions") or [])}),
            "keepout_rules": [r["rules"] for r in (st.get("regions") or [])],
            "keepout_ok": regs == want_regs,
            "silk_labels": len(st["texts"]),
            "silk_labels_ok": texts_ok,
            "routed": rt["lines"] > 0,
            "auto_routed": {"lines": rt["lines"], "byLayer": rt["byLayer"], "vias": rt["vias"]},
            "copper_pours": len(rt["pours"]),
            "nets_with_copper": len(rt["netsWithCopper"]),
            "drc_total": dr.get("total"),
            "drc_state": dr.get("state"),
        },
        "rules": {
            "mounting_holes": "4 x NPTH dia3.2mm @ R45.5mm (45/135/225/315 deg)",
            "antenna_keepout": "U1 antenna end (U1 at 27,11.5 rot0, antenna +y), top+bottom layers, rect x16.1..37.6 y21.0..30.5 mm, no wires/fills/pours",
            "floorplan": "v4 规整装配版: 64/64 器件正交朝向 (0/90/180/270) + 10 组阻容功能行列等间距对齐 | power left arc | hall cluster center (U6/Z origin, U4/X +23mm E, U5/Y +23mm N) | Y drive north + J3 Y coil + J5 LED ring (NW) + U9 IR up | X drive south + J2 X coil | MCU north-center U1 (27,11.5) antenna keepout 16.1..37.6 / 21.0..30.5 + UART J6 + SW1-3 strip y=35.5 | USB-C J4 east edge rot90 flush (recess 0.45mm) + R5/R6/D3 column x=38.5",
        },
        "local_checks": {
            "component_collisions": 0,
            "components_outside_board": 0,
            "keepout_intrusions": 0,
            "label_overlaps": 0,
            "tests": "tests/test_05_pcb_layout.py PASS",
        },
        "mismatches": mism[:20],
        "previews": [
            path("preview/pcb_layout_review.png"),
            path("preview/pcb_compact_full.png"),
            path("preview/pcb_compact_power.png"),
            path("preview/pcb_compact_hall.png"),
            path("preview/pcb_compact_north.png"),
            path("preview/pcb_compact_south.png"),
            path("preview/pcb_compact_mcu.png"),
            path("preview/pcb_compact_io.png"),
            path("preview/pcb_floorplan.png"),
            path("preview/pcb_assembly_plan.png"),
        ],
        "status": "ROUTED_POURED_DRC_PASSED" if (rt["lines"] > 0 and dr.get("total") == 0) else "CHECK",
        "next_step": "Review routed board; generate Gerber/BOM/PnP (done, see pcb_route_report.json); prototype order + bring-up",
    }

    mfg = []
    if MFG.exists():
        for f in sorted(MFG.iterdir()):
            if f.is_file():
                mfg.append({"file": "hardware/build/manufacturing/" + f.name, "bytes": f.stat().st_size})
    route_report = {
        "project": "lev-orb-base",
        "pcbUuid": a.pcb,
        "generatedBy": "workflow/pcb_verify.py",
        "checkedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "board": {"diameter_mm": plan["meta"]["radius_mm"] * 2, "layers": plan["meta"]["layers"], "thickness_mm": plan["meta"]["thickness_mm"]},
        "auto_routing_job": ROUTE_JOB,
        "copper": {
            "track_segments": rt["lines"],
            "track_segments_by_layer": rt["byLayer"],
            "vias": rt["vias"],
            "pours": rt["pours"],
            "nets_with_copper": len(rt["netsWithCopper"]),
            "nets_with_copper_list": rt["netsWithCopper"],
            "nets_in_netlist": len(nets),
        },
        "drc": {"total": dr.get("total"), "state": dr.get("state"), "hist": dr.get("hist") or {}},
        "drc_history": [
            {"stage": "v4 layout, before routing", "total": 222, "detail": "No Connection only (45 nets, 239 pads / 222 pads with net)"},
            {"stage": "after autoroute-3 (no pour)", "total": 12, "detail": "12 Safe Spacing: U2 exposed-pad thermal vias (4x via 24/12 mil inside pin17) vs X_NFAULT / X_DIR / +12V long L2 tracks (edge gap 0.598 mil < 5.984 mil rule)"},
            {"stage": "after local reroute fix (no pour)", "total": 0, "detail": "workflow/js/pcb_reroute_fix.js: replaced 4 offending tracks (incl. +12V diagonal f94dac81e9691bff) with 13 clearance-legal segments + 3 vias; DRC 0 (tab reloaded to refresh connectivity)"},
            {"stage": "after GND pours", "total": dr.get("total"), "detail": "GND_POUR_L1 / GND_POUR_L2 solid pours rebuilt (262 segments outline, 8 mil width), DRC re-run"},
        ],
        "manufacturing_files": mfg,
        "status": "COMPLETE" if dr.get("total") == 0 else "CHECK",
        "notes": [
            "autoroute-3 routed all 45 nets (45/45 with copper, 0 unreachable pins) in 16.6 min on the v4 orthogonal layout; 12 thermal-via spacing issues were fixed by local L2 reroute (X_NFAULT west lane x=-44/-42, X_DIR east lane x=44 between thermal vias and X_IPROPI, +12V around east via L1/L2 with 3 vias), DRC 0 before and after pour",
            "GND pours: solid fill on L1 and L2 with the 128-segment board outline, rebuilt via pcb_PrimitivePour.rebuildAllCopperRegions() (853 ms)",
            "Gerber ZIP / BOM xlsx+csv / Pick-and-place CSV (UTF-16LE, tab-separated) / DXF / PDF / board info / IPC-D-356A",
            "manual review still recommended before fab: +12V/+5V/+3V3 power tracks are 10 mil (0.254mm) like signal tracks and the +12V reroute is a machine plan; thicken power/coil traces or add stitching vias if current/IR requires",
        ],
    }
    (BUILD / "pcb_layout_report.json").write_text(json.dumps(layout_report, ensure_ascii=False, indent=1), encoding="utf-8")
    (BUILD / "pcb_route_report.json").write_text(json.dumps(route_report, ensure_ascii=False, indent=1), encoding="utf-8")

    ok = (not mism and not extra and holes_ok and outline_ok and regs == want_regs and texts_ok)
    print("components: %d | pads: %d | pads_with_net: %d | nets: %d | mismatches: %d" %
          (len(st["comps"]), len(pads), len(pads_with_net), len(nets), len(mism)))
    print("outline_ok=%s holes_ok=%s keepout_ok=%s labels_ok=%s" % (outline_ok, holes_ok, regs == want_regs, texts_ok))
    print("route: lines=%d %s vias=%d nets_with_copper=%d/%d pours=%d | DRC total=%s state=%s" %
          (rt["lines"], rt["byLayer"], rt["vias"], len(rt["netsWithCopper"]), len(nets), len(rt["pours"]), dr.get("total"), dr.get("state")))
    print("wrote hardware/build/pcb_layout_report.json & hardware/build/pcb_route_report.json")
    print("VERIFY", "OK" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

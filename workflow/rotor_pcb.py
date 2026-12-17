#!/usr/bin/env python3
"""Sync lev-orb-rotor schematic -> PCB1, apply Ø50mm circular layout, auto-route,
pour GND, verify DRC, and export manufacturing files + preview PNG.
"""
import argparse
import base64
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / "hardware" / "lev-orb-rotor" / "lev-orb-rotor.eprj3"
SPEC_PCB = ROOT / "hardware" / "spec" / "lev-orb-rotor-pcb.json"
BUILD = ROOT / "hardware" / "build" / "rotor"
MFG = BUILD / "manufacturing"
JS = ROOT / "workflow" / "js"
CLI = shutil.which("lceda-pro") or shutil.which("lceda-pro.exe") or "lceda-pro"
MM2MIL = 1000.0 / 25.4


def _posix(p):
    return str(p).replace("\\", "/")


def cli_value(args, timeout=180):
    p = subprocess.run([CLI] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    out = "\n".join(l for l in (p.stdout or "").splitlines() if "NODE_OPTION" not in l).strip()
    j = json.loads(out)
    if not j.get("ok"):
        raise RuntimeError(f"CLI error: {json.dumps(j, ensure_ascii=False)[:500]}")
    return j.get("value")


def get_session():
    val = cli_value(["session", "list"])
    want = _posix(PROJECT).lower()
    for s in val or []:
        if s.get("status") == "alive" and (s.get("path") or "").replace("\\", "/").lower() == want:
            return s["sessionId"]
    v = cli_value(["open", "--path", _posix(PROJECT), "--headless", "true"])
    time.sleep(2)
    return v["sessionId"]


def invoke(sid, js_name, args, timeout=180):
    return cli_value([
        "invoke", "--session", sid,
        "--code-file", _posix(JS / js_name),
        "--args", json.dumps(args, ensure_ascii=False),
        "--timeout", str(timeout * 1000),
    ], timeout=timeout + 15)


def build_plan(spec, pcb_uuid):
    r_mil = spec["meta"]["radius_mm"] * MM2MIL
    segs = 96
    pts = []
    for i in range(segs + 1):
        a = 2.0 * math.pi * (i % segs) / segs
        if i > 0:
            pts.append("L")
        pts.extend([round(r_mil * math.cos(a), 2), round(r_mil * math.sin(a), 2)])
    placements = {
        d: {"x": round(p["x"] * MM2MIL, 2), "y": round(p["y"] * MM2MIL, 2), "rot": p.get("rot", 0)}
        for d, p in spec["placements_mm"].items()
    }
    holes = [
        {
            "padNumber": h["padNumber"],
            "x": round(h["x_mm"] * MM2MIL, 2),
            "y": round(h["y_mm"] * MM2MIL, 2),
            "hole": round(h["hole_mm"] * MM2MIL, 2),
            "pad": round(h["pad_mm"] * MM2MIL, 2),
            "plated": h.get("plated", False),
        }
        for h in spec["holes"]
    ]
    keepouts = []
    for k in spec["keepouts"]:
        x0, y0, x1, y1 = [round(v * MM2MIL, 2) for v in k["rect_mm"]]
        keepouts.append({
            "name": k["name"],
            "layer": k["layer"],
            "rules": k["rules"],
            "points": [x0, y0, "L", x1, y0, "L", x1, y1, "L", x0, y1, "L", x0, y0],
        })
    texts = [
        {
            "layer": 3,
            "x": round(t["x_mm"] * MM2MIL, 2),
            "y": round(t["y_mm"] * MM2MIL, 2),
            "text": t["text"],
            "fontSize": t.get("fontSize", 30),
            "lineWidth": 6,
            "align": 3,
            "rotation": 0,
        }
        for t in spec.get("texts", [])
    ]
    return {
        "pcbUuid": pcb_uuid,
        "holePrefix": "MH",
        "meta": spec["meta"],
        "outline": {"layer": 11, "lineWidth": 10, "segments": segs, "points": pts},
        "placements": placements,
        "holes": holes,
        "keepouts": keepouts,
        "texts": texts,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-route", action="store_true")
    a = ap.parse_args()

    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "preview").mkdir(parents=True, exist_ok=True)
    MFG.mkdir(parents=True, exist_ok=True)

    spec = json.loads(SPEC_PCB.read_text(encoding="utf-8"))
    sid = get_session()
    state = json.loads((BUILD / "state.json").read_text(encoding="utf-8"))
    pcb_uuid = state["pcbUuid"]
    sch_uuid = state["schUuid"]
    print(f"rotor PCB session={sid} sch={sch_uuid} pcb={pcb_uuid}")

    # 1) Ensure Board binding and importChanges(undefined, true)
    imp_code = f"""
    const boards = await eda.dmt_Board.getAllBoardsInfo() || [];
    const hasBind = boards.some(b => b.schematic && b.schematic.uuid === '{sch_uuid}' && b.pcb && b.pcb.uuid === '{pcb_uuid}');
    if (!hasBind) {{
      await eda.dmt_Board.createBoard('{sch_uuid}', '{pcb_uuid}');
      await eda.dmt_Project.waitForReady(30000);
    }}
    const tab = await eda.dmt_EditorControl.openDocument('{pcb_uuid}');
    await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
    await eda.dmt_EditorControl.activateDocument(tab);
    const r = await eda.pcb_Document.importChanges(undefined, true);
    const comps = await eda.pcb_PrimitiveComponent.getAll() || [];
    await eda.pcb_Document.save();
    return {{ r, nComp: comps.length }};
    """
    imp = cli_value(["invoke", "--session", sid, "--code", imp_code, "--timeout", "60000"])
    print("importChanges ->", imp)

    # 2) Clear copper + apply Ø50mm circular layout
    plan = build_plan(spec, pcb_uuid)
    (BUILD / "pcb_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    invoke(sid, "pcb_clear_copper.js", {"pcbUuid": pcb_uuid})
    ap_res = invoke(sid, "pcb_apply_layout.js", {"plan": plan})
    print("apply_layout ->", ap_res.get("steps"), "warnings:", ap_res.get("warnings"))

    if a.no_route:
        return

    # 3) Auto-route
    st = invoke(sid, "pcb_route_start.js", {"pcbUuid": pcb_uuid})
    job_id = (st.get("job") or {}).get("jobId")
    print("started autoroute:", job_id)
    if job_id:
        for _ in range(90):
            time.sleep(8)
            pl = invoke(sid, "pcb_route_poll.js", {"pcbUuid": pcb_uuid, "jobId": job_id})
            status = pl.get("status") or {}
            print("  route:", status.get("state"), status.get("progress"))
            if status.get("state") in ("completed", "failed", "cancelled"):
                break

    # 4) Pour GND + DRC
    pour = invoke(sid, "pcb_pour.js", {
        "pcbUuid": pcb_uuid, "net": "GND", "layers": [1, 2],
        "outlinePoints": plan["outline"]["points"], "width": 8,
    })
    print("pour ->", pour)
    drc = invoke(sid, "pcb_drc.js", {"pcbUuid": pcb_uuid, "detail": 20})
    (BUILD / "pcb_drc_report.json").write_text(json.dumps(drc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DRC ->", drc.get("total"), drc.get("state"), drc.get("hist"))

    # 5) Capture PCB full preview PNG
    png = invoke(sid, "pcb_export_png.js", {"pcbUuid": pcb_uuid})
    if png and png.get("b64"):
        out_png = BUILD / "preview" / "pcb_rotor_full.png"
        out_png.write_bytes(base64.b64decode(png["b64"]))
        print("captured PCB PNG:", out_png, out_png.stat().st_size, "bytes")

    # 6) Export Gerber + BOM + PnP
    for key, kind, name, opts, outname in [
        ("gerber", "gerber", "lev-orb-rotor-gerber", {"colorSilkscreen": True}, "gerber_lev-orb-rotor.zip"),
        ("bom", "bom", "lev-orb-rotor-bom", {"fileType": "csv"}, "bom_lev-orb-rotor.csv"),
        ("pnp", "pnp", "lev-orb-rotor-cpl", {"fileType": "csv"}, "pnp_lev-orb-rotor.csv"),
    ]:
        r = invoke(sid, "pcb_export_file.js", {"pcbUuid": pcb_uuid, "kind": kind, "fileName": name, "options": opts}, timeout=300)
        if r and r.get("b64"):
            dest = MFG / outname
            dest.write_bytes(base64.b64decode(r["b64"]))
            print("exported", key, dest.name, dest.stat().st_size, "bytes")

    print("ROTOR PCB PIPELINE DONE")


if __name__ == "__main__":
    main()

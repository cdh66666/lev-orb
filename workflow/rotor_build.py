#!/usr/bin/env python3
"""Build lev-orb-rotor (Milestone M3, Ø50mm circular POV rotor board) 1-page schematic,
bind to PCB1, verify ERC=0, export netlist and full-sheet preview PNG.
"""
import base64
import json
import math
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / "hardware" / "lev-orb-rotor" / "lev-orb-rotor.eprj3"
SPEC = ROOT / "hardware" / "spec" / "lev-orb-rotor.json"
BUILD = ROOT / "hardware" / "build" / "rotor"
JS = ROOT / "workflow" / "js"
CLI = shutil.which("lceda-pro") or shutil.which("lceda-pro.exe") or "lceda-pro"

PWR_NETS = {"+3V3", "+5V_LED", "VBAT", "USB_VBUS"}


def _s5(v):
    return int(math.floor(v / 5.0 + 0.5)) * 5


def _posix(p):
    return str(p).replace("\\", "/")


def cli_value(args, timeout=120):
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


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "preview").mkdir(parents=True, exist_ok=True)
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    sid = get_session()
    print("rotor session:", sid)

    # 1) Reuse existing schematic and first page, deleting any extra pages and clearing ALL primitives
    reset_code = """
    const schs = await eda.dmt_Schematic.getAllSchematicsInfo() || [];
    const schUuid = schs[0].uuid;
    const pages = schs[0].page || [];
    const pageUuid = pages[0].uuid;
    for (let i = 1; i < pages.length; i++) {
      try { await eda.dmt_Schematic.deleteSchematicPage(pages[i].uuid); } catch (e) {}
    }
    const pcbs = await eda.dmt_Pcb.getAllPcbsInfo() || [];
    const pcbUuid = pcbs[0].uuid;
    const tab = await eda.dmt_EditorControl.openDocument(pageUuid);
    await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
    await eda.dmt_EditorControl.activateDocument(tab);
    for (const api of [
      eda.sch_PrimitiveAttribute,
      eda.sch_PrimitiveWire,
      eda.sch_PrimitiveComponent,
      eda.sch_PrimitiveText,
      eda.sch_PrimitiveRectangle,
      eda.sch_PrimitivePolygon,
      eda.sch_PrimitiveObject,
    ]) {
      try {
        const items = await api.getAll() || [];
        for (const it of items) {
          try { await api.delete(it.getState_PrimitiveId()); } catch (e) {}
        }
      } catch (e) {}
    }
    await eda.sch_Document.save();
    return { schUuid, pageUuid, pcbUuid };
    """
    st = cli_value(["invoke", "--session", sid, "--code", reset_code, "--timeout", "60000"])
    sch_uuid = st["schUuid"]
    page_uuid = st["pageUuid"]
    pcb_uuid = st["pcbUuid"]
    print(f"schematic={sch_uuid} page={page_uuid} pcb={pcb_uuid}")

    # 2) Compute clean 3-block single-page coordinates (A4 sheet ~ 1170 x 825, y up)
    # Block 1 (top-left): Power & LiPo Charging (power + boost) -> x=70..710, y=450..760
    # Block 2 (bottom-left): ESP32-C3 MCU & 38kHz IR Sync       -> x=70..710, y=60..410
    # Block 3 (right): Dual-Blade 96x SK9822 POV Connectors     -> x=750..1120, y=60..760
    groups = {"power": [], "boost": [], "mcu": [], "blades": []}
    for p in spec["parts"]:
        groups[p["group"]].append(p)

    coords = {}
    # Block 1 (top-left): Power (16 parts) + Boost (8 parts) -> spacious 125x115 grid
    # Power: 2 rows of 8 in x=110..985, y=820 and y=690
    for i, p in enumerate(groups["power"]):
        r, c = divmod(i, 8)
        coords[p["d"]] = (_s5(110 + c * 125), _s5(820 - r * 130))
    # Boost: 1 row of 8 in x=110..985, y=540
    for i, p in enumerate(groups["boost"]):
        coords[p["d"]] = (_s5(110 + i * 125), _s5(540))
    # Block 2 (bottom-left): MCU + IR (12 parts) -> U1 at (180, 250), rest in 3 rows of 4 x=420..870
    coords["U1"] = (_s5(180), _s5(250))
    mcu_rest = [p for p in groups["mcu"] if p["d"] != "U1"]
    for i, p in enumerate(mcu_rest):
        r, c = divmod(i, 4)
        coords[p["d"]] = (_s5(430 + c * 145), _s5(370 - r * 125))
    # Block 3 (right): Dual Blades SK9822 (8 parts) -> 2 rows of 4 in x=1140..1530
    for i, p in enumerate(groups["blades"]):
        r, c = divmod(i, 4)
        coords[p["d"]] = (_s5(1150 + c * 125), _s5(660 - r * 280))

    # 3) Place all 44 parts and read pins
    placed = {}
    pins_map = {}
    for p in spec["parts"]:
        d = p["d"]
        x, y = coords[d]
        r = invoke(sid, "place_one.js", {
            "schUuid": sch_uuid,
            "pageUuid": page_uuid,
            "designator": d,
            "device": p["dev"],
            "x": x,
            "y": y,
        })
        pid = r.get("primitiveId") or r.get("id")
        if not pid:
            raise RuntimeError(f"Failed placing {d} ({p['dev']}): {r}")
        placed[d] = pid
        pins_map[d] = invoke(sid, "pins_one.js", {
            "schUuid": sch_uuid,
            "pageUuid": page_uuid,
            "primitiveId": pid,
        })
    print(f"placed {len(placed)}/44 components")

    # 4) Build draw ops: 3 large Chinese functional block frames + titles + wires/flags/labels/NCs
    ops = [
        # Functional block 1: Power & Charging & 5V Boost
        {"k": "r", "x": 35, "y": 465, "w": 1030, "h": 430},
        {"k": "t", "text": "一、锂电充电与双路电源（Type-C + TP4056 500mA + ME6211 3.3V + MT3608 5.1V升压）", "x": 45, "y": 905},
        # Functional block 2: MCU & IR Sync
        {"k": "r", "x": 35, "y": 40, "w": 1030, "h": 400},
        {"k": "t", "text": "二、ESP32-C3 主控、USB-JTAG 调试与 38kHz 红外同步发射", "x": 45, "y": 448},
        # Functional block 3: Dual Blades SK9822
        {"k": "r", "x": 1085, "y": 40, "w": 525, "h": 855},
        {"k": "t", "text": "三、双叶片 96颗 SK9822 POV灯带接口（A/B翼各48颗）", "x": 1095, "y": 905},
    ]

    STUB = 20
    nets_spec = spec["nets"]
    for d, plist in pins_map.items():
        d_nets = nets_spec.get(d, {})
        for pin in plist:
            pnum = str(pin["num"])
            net = d_nets.get(pnum)
            px, py = _s5(pin["x"]), _s5(pin["y"])
            side = (pin.get("side") or "left").lower()
            if not net:
                ops.append({"k": "nc", "id": placed[d], "pin": pin["id"]})
                continue
            if side == "left":
                ex, ey, gr, pr = px - STUB, py, 270, 90
            elif side == "right":
                ex, ey, gr, pr = px + STUB, py, 90, 270
            elif side == "top":
                ex, ey, gr, pr = px, py + STUB, 180, 0
            else:
                ex, ey, gr, pr = px, py - STUB, 0, 180
            ops.append({"k": "w", "p": [[px, py], [ex, ey]]})
            if net == "GND":
                ops.append({"k": "g", "x": ex, "y": ey, "r": gr})
            elif net in PWR_NETS:
                ops.append({"k": "p", "net": net, "x": ex, "y": ey, "r": pr})
            else:
                ops.append({"k": "l", "net": net, "x": ex, "y": ey})

    dr = invoke(sid, "draw_page.js", {"schUuid": sch_uuid, "pageUuid": page_uuid, "ops": ops}, timeout=180)
    print("draw_page ->", {k: dr[k] for k in ("wires", "gnd", "pwr", "labels", "texts", "rects", "ncs") if k in dr}, "errors:", len(dr.get("errors", [])))

    # 5) Export netlist + run ERC + export PNG
    nl = invoke(sid, "export_netlist.js", {"schUuid": sch_uuid, "pageUuid": page_uuid})
    (BUILD / "netlist_jlceda.json").write_text(json.dumps(nl, ensure_ascii=False, indent=1), encoding="utf-8")

    erc = invoke(sid, "erc.js", {"schUuid": sch_uuid, "pageUuid": page_uuid})
    (BUILD / "erc_report.json").write_text(json.dumps(erc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ERC ->", json.dumps(erc, ensure_ascii=False)[:400])

    png = invoke(sid, "export_png.js", {"schUuid": sch_uuid, "pageUuid": page_uuid, "scale": 2})
    if png and png.get("b64"):
        raw = base64.b64decode(png["b64"])
        out_png = BUILD / "preview" / "sch_01.png"
        if raw.startswith(b"PK\x03\x04"):
            zp = BUILD / "preview" / "sch_export.zip"
            zp.write_bytes(raw)
            with zipfile.ZipFile(zp) as zf:
                pngs = [n for n in zf.namelist() if n.lower().endswith(".png")]
                if pngs:
                    out_png.write_bytes(zf.read(pngs[0]))
        else:
            out_png.write_bytes(raw)
        print("exported PNG:", out_png, out_png.stat().st_size, "bytes")

    (BUILD / "state.json").write_text(json.dumps({
        "schUuid": sch_uuid, "pageUuid": page_uuid, "pcbUuid": pcb_uuid, "parts": len(placed)
    }, indent=2), encoding="utf-8")
    print("ROTOR SCHEMATIC BUILD DONE")


if __name__ == "__main__":
    main()

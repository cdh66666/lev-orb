# -*- coding: utf-8 -*-
"""调用 lceda-pro 截取 PCB 渲染图（全板 + 分区放大）到 hardware/build/preview/。
用法: python workflow/pcb_capture.py [--session <sid>] [--pcb 23647d4da74b588c] [--prefix pcb]
依赖: 本机 lceda-pro CLI 与一个打开 lev-orb-base.eprj3 的存活会话；Python 仅标准库。
"""
import argparse, base64, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "hardware/build/preview"
K = 39.3701
# 区域（mm，x0,y0,x1,y1；y 向上）—— 界面卡 1080×850，取景宽高比约 1.27
ZONES = {
    "power": ("电源区（左弧）", (-52, -31, 0, 13)),
    "hall":  ("霍尔簇（板心）", (-14, -11, 29, 29)),
    "north": ("北区（Y 驱动 / 灯环座 / 按键排）", (-25, 20, 32, 52)),
    "south": ("南区（X 驱动）", (-15, -53, 22, -21)),
    "mcu":   ("主控（U1 ESP32-S3 / U9 红外 / 天线禁布区）", (13, -8, 51, 31)),
    "io":    ("接口（J4 USB-C 东缘 / USB 器件列 / UART0）", (22, -41, 52, 8)),
}


def run_invoke(session, code_file, args, timeout=120000):
    cmd = ["lceda-pro", "invoke", "--session", session, "--code-file", str(code_file),
           "--args", json.dumps(args, ensure_ascii=False), "--timeout", str(timeout)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = "\n".join(l for l in (p.stdout or "").splitlines() if "NODE_OPTION" not in l)
    try:
        return json.loads(txt)
    except Exception:
        return {"ok": False, "raw": txt[:500], "stderr": (p.stderr or "")[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default="")
    ap.add_argument("--pcb", default="23647d4da74b588c")
    ap.add_argument("--prefix", default="pcb_compact")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    session = a.session
    if not session:
        p = subprocess.run(["lceda-pro", "session", "list"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        s = "\n".join(l for l in (p.stdout or "").splitlines() if "NODE_OPTION" not in l)
        try:
            for it in json.loads(s)["value"]:
                if it.get("status") == "alive" and "lev-orb-base" in (it.get("path") or ""):
                    session = it["sessionId"]
        except Exception:
            pass
    if not session:
        print("no live session found; pass --session"); return 2
    js = ROOT / "workflow/js/pcb_export_png.js"
    OUT.mkdir(parents=True, exist_ok=True)
    items = [("full", "全板", None)]
    items += [(k, v[0], v[1]) for k, v in ZONES.items() if not a.only or k in a.only.split(",")]
    ok = True
    for key, title, mm in items:
        if mm is None:
            args = {"pcbUuid": a.pcb, "board": True}
            fn = f"{a.prefix}_full.png"
        else:
            x0, y0, x1, y1 = mm
            # fit both dimensions into 1080x850 viewport (visible width : height ≈ 1.27)
            w, h, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
            if h * 1.27 > w:
                w = h * 1.27
            dx = w / 2
            dy = (w / 1.27) / 2
            region = [(cx - dx) * K, (cy - dy) * K, (cx + dx) * K, (cy + dy) * K]
            args = {"pcbUuid": a.pcb, "region": region}
            fn = f"{a.prefix}_{key}.png"
        r = run_invoke(session, js, args)
        v = r.get("value") or {}
        if r.get("ok") and v.get("b64"):
            data = base64.b64decode(v["b64"])
            (OUT / fn).write_bytes(data)
            print(f"OK   {fn:28s} {v.get('size')} bytes  scale={v.get('scale')}  {title}")
        else:
            ok = False
            print("FAIL", key, json.dumps(r, ensure_ascii=False)[:300])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""导出 PCB 制造文件（Gerber ZIP / BOM xlsx+csv / 坐标 CSV / DXF / PDF / 板信息 / IPC-D-356A）
到 hardware/build/manufacturing/。
依赖: 本机 lceda-pro CLI 与一个打开 lev-orb-base.eprj3 的存活会话；Python 仅标准库。
用法: python workflow/pcb_export.py [--session <sid>] [--pcb 23647d4da74b588c] [--only gerber,bom,...]
"""
import argparse, base64, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "hardware" / "build" / "manufacturing"
JS = ROOT / "workflow" / "js" / "pcb_export_file.js"

# (key, kind, fileName passed to editor, options, output filename, expected magic/desc)
JOBS = [
    ("gerber", "gerber", "lev-orb-base-gerber", {"colorSilkscreen": True}, "gerber_lev-orb-base-gerber.zip", b"PK\x03\x04"),
    ("bom", "bom", "lev-orb-base-bom", {"fileType": "xlsx"}, "bom_lev-orb-base-bom.xlsx", b"PK\x03\x04"),
    ("bom_csv", "bom", "lev-orb-base-bom-csv", {"fileType": "csv"}, "bom_lev-orb-base-bom-csv.csv", b"\xff\xfe"),
    ("pnp", "pnp", "lev-orb-base-cpl", {"fileType": "csv"}, "pnp_lev-orb-base-cpl.csv", b"\xff\xfe"),
    ("dxf", "dxf", "lev-orb-base-dxf", {}, "dxf_lev-orb-base-dxf.dxf", None),
    ("pdf", "pdf", "lev-orb-base-pdf", {}, "pdf_lev-orb-base-pdf.pdf", b"%PDF"),
    ("pinfo", "pinfo", "lev-orb-base-info", {}, "pinfo_lev-orb-base-info.txt", None),
    ("ipc356", "ipc356", "lev-orb-base-ipc356", {}, "ipc356_lev-orb-base-ipc356.356a", None),
]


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default="")
    ap.add_argument("--pcb", default="23647d4da74b588c")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    sid = a.session or find_session()
    if not sid:
        print("no live lev-orb-base session; open the project first (or pass --session)")
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(x for x in a.only.split(",") if x)
    ok = True
    for key, kind, name, opts, outname, magic in JOBS:
        if only and key not in only:
            continue
        args = {"pcbUuid": a.pcb, "kind": kind, "fileName": name, "options": opts}
        cmd = ["lceda-pro", "invoke", "--session", sid, "--code-file", str(JS),
               "--args", json.dumps(args), "--timeout", "300000"]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        txt = "\n".join(l for l in (p.stdout or "").splitlines() if "NODE_OPTION" not in l)
        try:
            r = json.loads(txt)
        except Exception:
            print("FAIL", key, "parse:", txt[:200]); ok = False; continue
        v = r.get("value") or {}
        if not (r.get("ok") and v.get("b64")):
            print("FAIL", key, json.dumps(r, ensure_ascii=False)[:300]); ok = False; continue
        data = base64.b64decode(v["b64"])
        dest = OUT / outname
        dest.write_bytes(data)
        if magic and not data.startswith(magic):
            print("WARN", key, "unexpected header", data[:4]); ok = False
        print("OK  %-8s %-34s %8d bytes  (%s)" % (key, outname, len(data), v.get("type") or ""))
    print("EXPORT", "OK" if ok else "PARTIAL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""lev-orb workflow driver for the 嘉立创EDA专业版 (lceda-pro) CLI.

It turns hardware/spec/lev-orb-base.json (parts + per-pin net table) into a real
schematic inside hardware/lev-orb-base/lev-orb-base.eprj3 by driving the desktop
client headlessly:

  python workflow/levorb.py setup      # reset schematic + 4 named pages
  python workflow/levorb.py build      # setup + place + wire + export netlist
  python workflow/levorb.py netlist    # re-export netlist only
  python workflow/levorb.py erc        # run schematic ERC and dump violations
  python workflow/levorb.py doctor     # print CLI doctor / mode / session state

Only the Python standard library is used. All CLI calls go through `lceda-pro`.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # lev-orb/
PROJECT = ROOT / "hardware" / "lev-orb-base" / "lev-orb-base.eprj3"
SPEC = ROOT / "hardware" / "spec" / "lev-orb-base.json"
BUILD = ROOT / "hardware" / "build"
SIZES = BUILD / "device_sizes.json"
JS = ROOT / "workflow" / "js"
STATE = BUILD / "state.json"
REGISTRY = BUILD / "registry.json"
PINS = BUILD / "pins.json"
NETLIST = BUILD / "netlist_jlceda.json"

CLI = shutil.which("lceda-pro") or shutil.which("lceda-pro.exe") or "lceda-pro"

# layout (schematic source units, y is up). A4 sheet in the title block reports 1170 x 825.
PAGE_W = 1120
START_X = 50
TOP_Y = 780
STUB = 30
PAD_X = 16
PAD_Y = 14


class WorkflowError(RuntimeError):
    pass


def _posix(p):
    return str(p).replace("\\", "/")


def cli(args, timeout=120):
    """Run the CLI, return parsed JSON envelope (dict). Raises on transport failure."""
    cmd = [CLI] + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise WorkflowError(f"CLI timeout after {timeout}s: {' '.join(cmd[:4])}")
    except FileNotFoundError:
        raise WorkflowError("lceda-pro not found on PATH")
    out = (r.stdout or "").strip()
    if not out:
        raise WorkflowError(f"CLI returned no stdout (exit {r.returncode}): {' '.join(cmd[:4])} stderr={r.stderr[:300]}")
    try:
        return json.loads(out)
    except json.JSONDecodeError as e:
        raise WorkflowError(f"CLI stdout is not JSON ({e}): {out[:300]}")


def cli_value(args, timeout=120):
    j = cli(args, timeout=timeout)
    if not j.get("ok"):
        raise WorkflowError(f"CLI error: {json.dumps(j.get('error'), ensure_ascii=False)[:500]}")
    return j.get("value")


def session_id():
    """Find an alive CLI session for PROJECT, or open one headless."""
    j = cli(["session", "list"])
    if j.get("ok"):
        want = _posix(PROJECT).lower()
        for s in j.get("value") or []:
            p = (s.get("path") or "").replace("\\", "/").lower()
            if s.get("status") == "alive" and p == want:
                return s["sessionId"]
    val = cli_value(["open", "--path", _posix(PROJECT), "--headless", "true"])
    sid = val.get("sessionId")
    if not sid:
        raise WorkflowError(f"could not open project session: {val}")
    time.sleep(1.0)
    return sid


def invoke(js_name, args=None, timeout=120000):
    args_file = BUILD / ".args.json"
    args_file.write_text(json.dumps(args or {}, ensure_ascii=False), encoding="utf-8")
    sid = session_id()
    j = cli(["invoke", "--session", sid, "--code-file", _posix(JS / js_name),
             "--args", args_file.read_text(encoding="utf-8"), "--timeout", str(timeout)],
            timeout=timeout / 1000 + 30)
    if not j.get("ok"):
        raise WorkflowError(f"invoke {js_name} failed: {json.dumps(j.get('error'), ensure_ascii=False)[:600]}")
    val = j.get("value")
    if isinstance(val, dict) and val.get("err"):
        raise WorkflowError(f"{js_name}: {val['err']}")
    return val


def load_spec():
    return json.loads(SPEC.read_text(encoding="utf-8"))


def load_sizes():
    return json.loads(SIZES.read_text(encoding="utf-8"))


def cmd_setup():
    spec = load_spec()
    BUILD.mkdir(parents=True, exist_ok=True)
    res = invoke("setup_schematic.js", {"schematicName": spec["project"]["schematic"],
                                        "pageNames": spec["project"]["pages"]})
    pages = res.get("pages") or []
    if len(pages) != len(spec["project"]["pages"]):
        raise WorkflowError(f"expected {len(spec['project']['pages'])} pages, got {pages}")
    state = {"schUuid": res["schUuid"], "schName": res["schName"], "pages": pages,
             "steps": res.get("steps"), "pageInfo": res.get("pageInfo")}
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    return state


def load_state():
    if not STATE.exists():
        raise WorkflowError("no build state; run `python workflow/levorb.py setup` first")
    return json.loads(STATE.read_text(encoding="utf-8"))


def _validate_static(spec):
    parts = spec["parts"]
    ds = [p["d"] for p in parts]
    if len(ds) != len(set(ds)):
        raise WorkflowError("duplicate designators in spec")
    nets = spec["nets"]
    unknown = set(nets) - set(ds)
    if unknown:
        raise WorkflowError(f"nets reference unknown designators: {sorted(unknown)}")


def _stub_line(pin):
    bb = pin["bb"]
    cx = (bb["minX"] + bb["maxX"]) / 2.0
    cy = (bb["minY"] + bb["maxY"]) / 2.0
    dx = pin["x"] - cx
    dy = pin["y"] - cy
    if abs(dx) >= abs(dy):
        ex = pin["x"] + (STUB if dx > 0 else -STUB)
        ey = pin["y"]
    else:
        ex = pin["x"]
        ey = pin["y"] + (STUB if dy > 0 else -STUB)
    return [[pin["x"], pin["y"]], [ex, ey]]


def cmd_build():
    spec = load_spec()
    _validate_static(spec)
    sizes = load_sizes()
    BUILD.mkdir(parents=True, exist_ok=True)

    state = cmd_setup()
    sch_uuid = state["schUuid"]
    pages = state["pages"]
    if len(pages) < len(spec["project"]["pages"]):
        raise WorkflowError("not enough pages in schematic")

    page_of_part = {p["d"]: p["page"] for p in spec["parts"]}
    registry, pins = {}, {}

    for page_idx, page in enumerate(pages):
        parts = [p for p in spec["parts"] if page_of_part[p["d"]] == page_idx]
        x, y, row_h = START_X, TOP_Y, 0
        for part in parts:
            dev = part["dev"]
            if dev not in sizes:
                raise WorkflowError(f"no measured size for device {dev}; add it to device_sizes.json")
            rel = sizes[dev]["rel"]
            w = (rel[2] - rel[0]) + 2 * (STUB + PAD_X)
            h = (rel[3] - rel[1]) + 2 * (STUB + PAD_Y)
            if x + w > PAGE_W and x > START_X:
                x, y, row_h = START_X, y - row_h, 0
            cx = x + (STUB + PAD_X) - rel[0]
            cy = y - rel[3] - (STUB + PAD_Y)
            # snap the component anchor to the 0.1in schematic grid (removes NETOBJECTONGRID warnings)
            cx = round(cx / 10.0) * 10
            cy = round(cy / 10.0) * 10
            r = invoke("place_one.js", {"schUuid": sch_uuid, "pageUuid": page["uuid"],
                                        "designator": part["d"], "device": dev,
                                        "x": round(cx, 2), "y": round(cy, 2)})
            pg = invoke("pins_one.js", {"schUuid": sch_uuid, "pageUuid": page["uuid"],
                                        "primitiveId": r["id"]})
            if not isinstance(pg, list):
                raise WorkflowError(f"pin geometry failed for {part['d']}: {pg}")
            registry[part["d"]] = {"page": page_idx, "pageUuid": page["uuid"],
                                   "primitiveId": r["id"], "device": dev,
                                   "sid": r.get("sid"), "x": round(cx, 2), "y": round(cy, 2)}
            pins[part["d"]] = pg
            x += w
            row_h = max(row_h, h)

    # spec completeness against real symbol pins
    problems = []
    for part in spec["parts"]:
        d = part["d"]
        nums = {p["num"] for p in pins[d]}
        netmap = spec["nets"].get(d, {})
        ncl = set(spec.get("nc", {}).get(d, []))
        bad = set(netmap) - nums
        if bad:
            problems.append(f"{d}: nets for unknown pins {sorted(bad)}")
        missing = nums - set(netmap) - ncl
        if missing:
            problems.append(f"{d}: pins without net and not marked NC: {sorted(missing)}")
    if problems:
        raise WorkflowError("spec/pin mismatch:\n  " + "\n  ".join(problems))

    REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=1), encoding="utf-8")
    PINS.write_text(json.dumps(pins, ensure_ascii=False, indent=1), encoding="utf-8")

    wire_report = {}
    for page_idx, page in enumerate(pages):
        wires, ncs = [], []
        for part in spec["parts"]:
            if part["page"] != page_idx:
                continue
            d = part["d"]
            netmap = spec["nets"].get(d, {})
            ncl = set(spec.get("nc", {}).get(d, []))
            for pin in pins[d]:
                pn = pin["num"]
                if pn in netmap:
                    wires.append({"net": netmap[pn], "line": _stub_line(pin)})
                elif pn in ncl:
                    ncs.append({"primitiveId": registry[d]["primitiveId"], "pinId": pin["id"]})
        res = invoke("wire_page.js", {"schUuid": sch_uuid, "pageUuid": page["uuid"],
                                      "wires": wires, "ncs": ncs})
        wire_report[page["name"]] = res
        if res.get("wireErrors") or res.get("ncErrors"):
            raise WorkflowError(f"wire errors on {page['name']}: {res}")

    net = export_netlist()
    report = {"components": len(registry), "wires": sum(v["wired"] for v in wire_report.values()),
              "nc": sum(v["ncSet"] for v in wire_report.values()),
              "pages": wire_report, "netlist_len": net["len"], "netlist_consistent": net["consistent"]}
    (BUILD / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def export_netlist():
    res = invoke("export_netlist.js", {}, timeout=180000)
    if not isinstance(res, dict) or "text" not in res:
        raise WorkflowError(f"unexpected export result: {str(res)[:300]}")
    NETLIST.write_text(res["text"], encoding="utf-8")
    return res


def cmd_netlist():
    res = export_netlist()
    print(json.dumps({"len": res["len"], "consistent": res["consistent"], "opened": res["opened"]}, ensure_ascii=False))
    return res


def cmd_erc():
    res = invoke("erc.js", {}, timeout=180000)
    (BUILD / "erc_report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def cmd_preview():
    """Export schematic page PNGs into build/preview/ (zip from the editor, extracted with stdlib zipfile)."""
    import base64, io, zipfile
    res = invoke("export_png.js", {}, timeout=120000)
    if not isinstance(res, dict) or not res.get("b64"):
        raise WorkflowError(f"unexpected png export: {str(res)[:200]}")
    out_dir = BUILD / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(res["b64"])))
    saved = []
    for info in z.infolist():
        if not info.filename.lower().endswith(".png"):
            continue
        parts = info.filename.split("_")
        page_no = "x"
        for tok in parts:
            head = tok.split("-")[0]
            if head.isdigit():
                page_no = head
                break
        target = out_dir / f"page{page_no}.png"
        target.write_bytes(z.read(info))
        saved.append({"file": target.name, "name": info.filename, "bytes": info.file_size})
    (out_dir / "index.json").write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
    return saved


def cmd_doctor():
    out = {}
    for name, args in [("version", ["--help"]), ("doctor", ["doctor"]), ("mode", ["mode", "query"]),
                       ("sessions", ["session", "list"])]:
        try:
            out[name] = cli(args)
        except Exception as e:  # noqa
            out[name] = {"error": str(e)}
    return out


def main(argv):
    cmds = {"setup": cmd_setup, "build": cmd_build, "netlist": cmd_netlist,
            "erc": cmd_erc, "preview": cmd_preview, "doctor": cmd_doctor}
    if len(argv) < 2 or argv[1] not in cmds:
        print("usage: levorb.py {setup|build|netlist|erc|doctor}")
        return 2
    try:
        res = cmds[argv[1]]()
        if argv[1] in ("build", "setup", "erc", "preview"):
            print(json.dumps(res, ensure_ascii=False, indent=1)[:4000])
        elif argv[1] == "doctor":
            print(json.dumps(res, ensure_ascii=False)[:1500])
        return 0
    except WorkflowError as e:
        print("WORKFLOW ERROR:", e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

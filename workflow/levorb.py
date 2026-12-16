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


def _nc_ops(spec):
    return None


def cmd_build():
    """Build the whole schematic from the hand-authored layout (workflow/layout.py)."""
    import layout as L
    spec = load_spec()
    _validate_static(spec)

    state = cmd_setup()
    sch_uuid = state["schUuid"]
    pages = state["pages"]
    if len(pages) != len(spec["project"]["pages"]):
        raise WorkflowError("page count mismatch between schematic and spec")

    registry, pins, pin_ids, wire_report = {}, {}, {}, {}
    for idx, page in enumerate(pages):
        lay = L.Layout(page["name"])
        place_fn, wire_fn = L.PAGES[idx]
        place_fn(lay)

        want = [p["d"] for p in spec["parts"] if p["page"] == idx]
        got = [p[0] for p in lay.places]
        if sorted(want) != sorted(got):
            raise WorkflowError(f"page {page['name']}: layout places {sorted(got)} but spec wants {sorted(want)}")

        for d, x, y, rot in lay.places:
            part = next(p for p in spec["parts"] if p["d"] == d)
            dev = part["dev"]
            pargs = {"schUuid": sch_uuid, "pageUuid": page["uuid"],
                     "designator": d, "device": dev, "x": x, "y": y, "rotation": rot}
            if part.get("props"):
                pargs["properties"] = part["props"]   # e.g. Name formula that matches the library device
            r = invoke("place_one.js", pargs)
            pg = invoke("pins_one.js", {"schUuid": sch_uuid, "pageUuid": page["uuid"],
                                        "primitiveId": r["id"]})
            if not isinstance(pg, list):
                raise WorkflowError(f"pin geometry failed for {d}: {pg}")
            registry[d] = {"page": idx, "pageUuid": page["uuid"], "primitiveId": r["id"],
                           "device": dev, "sid": r.get("sid"), "x": x, "y": y, "rot": rot}
            pins[d] = {p["num"]: [p["x"], p["y"]] for p in pg}
            lay.pin_ids[d] = {p["num"]: p["id"] for p in pg}

        # spec completeness against real symbol pins
        problems = []
        for d in want:
            nums = set(pins[d])
            netmap = spec["nets"].get(d, {})
            ncl = set(spec.get("nc", {}).get(d, []))
            bad = set(netmap) - nums
            if bad:
                problems.append(f"{d}: nets for unknown pins {sorted(bad)}")
            missing = nums - set(netmap) - ncl
            if missing:
                problems.append(f"{d}: pins without net and not marked NC: {sorted(missing)}")
        if problems:
            raise WorkflowError("spec/pin mismatch://n  " + "\n  ".join(problems))

        # expose only the pins of parts placed on this page (anchor-relative, schematic coords)
        lay.pins = {d: {n: tuple(v) for n, v in pins[d].items()} for d in lay.pin_ids}
        wire_fn(lay)

        ops = []
        # human-style symbols: hide the long supplier/device name text so only the designator stays
        for d in lay.pin_ids:
            ops.append({"k": "attr", "id": registry[d]["primitiveId"], "key": "Name",
                        "valueVisible": False, "keyVisible": False})
        for op in lay.ops:
            if op["k"] == "nc":
                d, num = op["d"], op["num"]
                if d not in lay.pin_ids or num not in lay.pin_ids[d]:
                    raise WorkflowError(f"NC for unknown pin {d}.{num}")
                ops.append({"k": "nc", "id": registry[d]["primitiveId"], "pin": lay.pin_ids[d][num]})
            else:
                ops.append(op)
        res = invoke("draw_page.js", {"schUuid": sch_uuid, "pageUuid": page["uuid"], "ops": ops}, timeout=300000)
        wire_report[page["name"]] = res
        if res.get("errors"):
            raise WorkflowError(f"draw errors on {page['name']}: {json.dumps(res['errors'][:8], ensure_ascii=False)}")

    REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=1), encoding="utf-8")
    PINS.write_text(json.dumps({d: [{"num": n, "x": xy[0], "y": xy[1], "id": lay.pin_ids.get(d, {}).get(n)}
                                    for n, xy in m.items()] for d, m in pins.items()},
                               ensure_ascii=False, indent=1), encoding="utf-8")

    net = export_netlist()
    time.sleep(2.0)
    net = export_netlist()
    mism = compare_netlist(spec, net["text"])
    if mism:
        raise WorkflowError(f"netlist mismatch ({len(mism)}): {mism[:12]}")
    report = {"components": len(registry), "pages": wire_report,
              "netlist_len": net["len"], "netlist_consistent": net["consistent"], "mismatches": 0}
    (BUILD / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def compare_netlist(spec, text):
    """Per-pin net check of the exported netlist against the spec."""
    net = json.loads(text)
    comps = {}
    for c in net["components"].values():
        d = c["props"]["Designator"]
        comps[d] = {pi["number"]: (pi.get("net") or "").upper() for pi in c["pinInfoMap"].values()}
    bad = []
    for part in spec["parts"]:
        d = part["d"]
        got = comps.get(d, {})
        want = {k: v.upper() for k, v in spec["nets"].get(d, {}).items()}
        for num, g in got.items():
            exp = want.get(num, "")
            if g != exp:
                bad.append((d, num, exp, g))
    return bad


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

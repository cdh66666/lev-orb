# -*- coding: utf-8 -*-
"""把紧凑版底座 PCB 布局画成带中文分区图例的平面示意图（纯数据，可选：需 Pillow）。
输入: hardware/spec/lev-orb-base-pcb.json + hardware/build/pcb_geom_mil.json
输出: hardware/build/preview/pcb_floorplan.png
"""
from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "hardware/spec/lev-orb-base-pcb.json"
GEOM = ROOT / "hardware/build/pcb_geom_mil.json"
OUT = ROOT / "hardware/build/preview/pcb_floorplan.png"
MIL = 0.0254
W = 1600
BG = (11, 15, 26)
BOARD = (18, 34, 33)
EDGE = (230, 196, 70)
TXT = (232, 238, 250)
SUB = (148, 164, 194)
ACC = (255, 208, 84)


def font(size, bold=False):
    p = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(p, size)
    except Exception:
        return ImageFont.load_default()


def main():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    geom = json.loads(GEOM.read_text(encoding="utf-8"))
    geom = geom.get("value", geom)
    R = spec["board"]["radius_mm"]
    cx, cy, S = 660, 840, 12.0

    im = Image.new("RGB", (W, W), BG)
    d = ImageDraw.Draw(im, "RGBA")

    def X(x): return cx + x * S
    def Y(y): return cy - y * S

    zones = [
        ("①", "电源（左弧）", "DC-005 12V（朝西）→ B340A → LM2596S-5.0（100 µH）→ AMS1117-3.3；C8/C5/C6 滤波列 x=1", (255, 150, 60), (-30.5, -7.0, 18.5, 24.0)),
        ("②", "霍尔簇（板心 R23）", "U6/Z 原点，U4/X 东 23、U5/Y 北 23；RC 成行成列（4/2.5 mm 等间距）", (70, 200, 240), (-1.0, 8.0, 14.0, 21.0)),
        ("③", "北区 · Y 驱动 / 按键 / 灯环", "U3 → J3；SW3/2/1 直线 y=35.5（7.4 mm）；J5 (-15,31.5)；C12/C16 自举对", (120, 190, 90), (-8.5, 34.5, 17.5, 15.5)),
        ("④", "南区 · X 线圈驱动", "U2 DRV8876 → J2 端子（0,-45.2）；R7/R9/R14 成行 4 mm；C11/C13 对称", (170, 120, 240), (0.0, -36.5, 21.0, 12.0)),
        ("⑤", "主控（北中）", "U1 ESP32-S3（27.0,11.5）天线朝北；天线禁布区随移 16.1–37.6 / 21.0–30.5", (80, 140, 250), (26.0, 14.0, 12.5, 15.0)),
        ("⑥", "接口 / USB 器件（东）", "J4 USB-C 东缘 rot90（内凹 0.45）；U9 朝上（32,-1）；R5/R6/D3 列；UART0 J6", (255, 110, 120), (36.0, -8.0, 16.0, 24.0)),
    ]

    d.ellipse([X(-R), Y(R), X(R), Y(-R)], fill=BOARD, outline=EDGE, width=4)
    for rr in (R - 1.2, 23.0):
        d.ellipse([X(-rr), Y(rr), X(rr), Y(-rr)], outline=(255, 255, 255, 22), width=2)

    for tag, name, sub, col, (zx, zy, rx, ry) in zones:
        box = [X(zx - rx), Y(zy + ry), X(zx + rx), Y(zy - ry)]
        d.rounded_rectangle(box, radius=24, fill=(col[0], col[1], col[2], 34), outline=(col[0], col[1], col[2], 150), width=2)

    for k in spec["keepouts"][:1]:
        x0, y0, x1, y1 = k["rect_mm"]
        d.rectangle([X(x0), Y(y1), X(x1), Y(y0)], fill=(255, 90, 90, 38), outline=(255, 90, 90, 230), width=3)

    for h in spec["mounting_holes"]:
        r = 1.9
        d.ellipse([X(h["x_mm"] - r), Y(h["y_mm"] + r), X(h["x_mm"] + r), Y(h["y_mm"] - r)],
                  fill=BG, outline=(220, 225, 235), width=3)

    for des, p in spec["placements"].items():
        b = geom[des]["geom"]["fullBBox"]
        pts = [(b["minX"] * MIL, b["minY"] * MIL), (b["maxX"] * MIL, b["minY"] * MIL),
               (b["maxX"] * MIL, b["maxY"] * MIL), (b["minX"] * MIL, b["maxY"] * MIL)]
        c, s = math.cos(math.radians(p["rot"])), math.sin(math.radians(p["rot"]))
        q = [(X(p["x_mm"] + x * c - y * s), Y(p["y_mm"] + x * s + y * c)) for x, y in pts]
        if des.startswith("U") or des.startswith("J"):
            fill, out = (44, 74, 120, 235), (150, 200, 255, 255)
        elif des.startswith(("L", "D", "C1", "C4")):
            fill, out = (120, 72, 44, 235), (255, 180, 120, 255)
        elif des.startswith("SW"):
            fill, out = (80, 60, 130, 235), (200, 170, 255, 255)
        else:
            fill, out = (40, 100, 80, 225), (120, 220, 170, 240)
        d.polygon(q, fill=fill, outline=out, width=2)
        if des.startswith(("U", "J", "SW", "L")):
            d.text((X(p["x_mm"]) - 9, Y(p["y_mm"]) - 9), des, font=font(13, True), fill=(255, 255, 255))

    # title
    d.text((64, 40), "lev-orb 底座板 · Ø100 mm 规整装配版 v4（正交朝向 + 行列对齐）", font=font(42, True), fill=TXT)
    d.text((66, 106), "2 层 FR-4 · 1.6 mm · 64 器件 / 45 网络 · 4×Ø3.2 孔（R45.5）· 紧固件禁布 R3.5 · 大件间距 ≥0.8 mm · 64/64 正交朝向",
           font=font(22), fill=SUB)

    # legend panel
    lx, ly = 1300, 200
    d.rounded_rectangle([lx - 24, ly - 22, W - 24, 1265], radius=18, fill=(16, 22, 38), outline=(40, 52, 78), width=2)
    d.text((lx, ly), "功能分区", font=font(28, True), fill=ACC)
    y = ly + 54
    f_name, f_desc = font(22, True), font(16)
    for tag, name, sub, col, _ in zones:
        d.rounded_rectangle([lx, y + 2, lx + 26, y + 28], radius=6, fill=(col[0], col[1], col[2], 230))
        d.text((lx + 36, y), f"{tag} {name}", font=f_name, fill=TXT)
        # wrap desc to 2 lines
        line, lines = "", []
        for ch in sub:
            if d.textlength(line + ch, font=f_desc) > 226:
                lines.append(line); line = ch
            else:
                line += ch
        if line: lines.append(line)
        for i, ln in enumerate(lines[:2]):
            d.text((lx + 36, y + 32 + i * 21), ln, font=f_desc, fill=SUB)
        y += 44 + 21 * len(lines[:2]) + 24
    # keepout legend
    d.rectangle([lx, y + 4, lx + 26, y + 24], fill=(255, 90, 90, 90), outline=(255, 90, 90, 240), width=2)
    d.text((lx + 36, y - 1), "U1 天线禁布区（顶/底）", font=f_name, fill=(255, 130, 130))
    d.text((lx + 36, y + 31), "禁走线 / 填充 / 覆铜；仅 U1 自身", font=f_desc, fill=SUB)
    y += 100
    d.line([lx, y, W - 48, y], fill=(40, 52, 78), width=2)
    d.text((lx, y + 14), "64 器件 · 0 碰撞 · 10 组行列对齐", font=font(20, True), fill=TXT)
    d.text((lx, y + 46), "接口内凹 0.70/0.45 mm · 5 测试（布局/机械契约）", font=font(17), fill=SUB)

    # dimension line
    y0 = Y(-R) + 50
    d.line([X(-R), y0, X(R), y0], fill=ACC, width=3)
    d.line([X(-R), y0 - 12, X(-R), y0 + 12], fill=ACC, width=3)
    d.line([X(R), y0 - 12, X(R), y0 + 12], fill=ACC, width=3)
    label = "Ø100 mm（R = 50 mm）"
    lw = d.textlength(label, font=font(26, True))
    d.rectangle([cx - lw / 2 - 16, y0 - 24, cx + lw / 2 + 16, y0 + 22], fill=BG)
    d.text((cx - lw / 2, y0 - 20), label, font=font(26, True), fill=ACC)
    d.text((64, 1548), "来源：hardware/spec/lev-orb-base-pcb.json + pcb_geom_mil.json；装配/接口细节见 pcb_assembly_plan.png，坐标以计划 JSON 为准。",
           font=font(18), fill=(110, 124, 150))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT, optimize=True)
    print("saved", OUT)


if __name__ == "__main__":
    main()

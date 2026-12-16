# -*- coding: utf-8 -*-
"""把硬件评审用的真实 PCB 渲染截图（hardware/build/preview/pcb_compact_*.png）拼成一张评审图
pcb_layout_review.png（全板 + 6 个分区放大 + 中文标注）。截图由 workflow/pcb_capture.py 导出，本脚本只做排版。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
PRE = ROOT / "hardware" / "build" / "preview"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_R = "C:/Windows/Fonts/msyh.ttc"

BG = (13, 18, 32)
CARD = (20, 27, 45)
LINE = (45, 58, 86)
TITLE = (255, 214, 74)
TEXT = (232, 238, 250)
SUB = (150, 168, 196)

W = 1600
PAD = 36
GAP = 28


def font(path, size):
    return ImageFont.truetype(path, size)


def fit(img, w):
    h = round(img.height * w / img.width)
    return img.resize((w, h), Image.LANCZOS)


def main():
    full = Image.open(PRE / "pcb_compact_full.png").convert("RGB")
    cells = [
        ("pcb_compact_power.png", "① 电源区（左弧）", "J1 DC-005 朝西贴边（内凹 0.70mm）→ B340A → LM2596S-5.0（100µH）→ AMS1117-3.3；C8/C5/C6 滤波列 x=1；红=顶层铜，蓝=底层"),
        ("pcb_compact_hall.png", "② 霍尔簇（板心）", "U6/Z 原点，U4/X 东 23mm，U5/Y 北 23mm；RC 成行成列（4 / 2.5mm 等间距）"),
        ("pcb_compact_north.png", "③ 北区（Y 驱动 / 灯环 / 按键排）", "U3 DRV8876 → J3 Y 端子；J5 灯环座 (-15,31.5)；SW3/2/1 直线 y=35.5、7.4mm；C12/C16 自举对；U9 红外"),
        ("pcb_compact_south.png", "④ 南区（X 轴）", "U2 DRV8876 → J2 X 线圈端子（0,-45.2）；R7/R9/R14 成行 4mm；C11/C13 对称"),
        ("pcb_compact_mcu.png", "⑤ 主控 / 红外（北中 + 东）", "U1 ESP32-S3 (27.0,11.5) 天线朝北，禁布区随移 16.1–37.6 / 21.0–30.5；U9 (32,-1) 感光面朝上；去耦/配置两行 4mm"),
        ("pcb_compact_io.png", "⑥ 接口（USB-C 东缘 / UART / USB 列）", "J4 USB-C 东缘 rot90（内凹 0.45mm）、R5/R6/D3 列 x=38.5 间距 5mm、C28、J6 UART0、MH4 紧固件禁布"),
    ]
    colw = (W - 2 * PAD - GAP) // 2
    full_w = 1080
    full_h = round(full.height * full_w / full.width)
    rows = (len(cells) + 1) // 2
    probe = Image.open(PRE / cells[0][0]).convert("RGB")
    ch = round(probe.height * colw / probe.width)   # 单元格截图高度（按真实尺寸缩放）
    header_h = 150
    cap_h = 112                                     # 标题 + 两行说明
    H = header_h + full_h + 58 + rows * (ch + cap_h + GAP) + PAD
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    f_title, f_sub = font(FONT_B, 46), font(FONT_R, 22)
    f_cap, f_desc = font(FONT_B, 24), font(FONT_R, 18)
    f_foot = font(FONT_R, 17)

    # header
    d.text((PAD, 34), "lev-orb 底座板 · 布线 / 覆铜评审（规整装配版 v4 · Ø100）", font=f_title, fill=TITLE)
    d.text((PAD, 96), "Ø100 · 2 层 1.6mm · 64 器件 / 45 网 · autoroute-3 16.6 min → 局部重布 12→0 → 723 段 / 88 过孔 · 双面 GND 覆铜 · DRC 0 · 64/64 正交 · 10 组行列",
           font=f_sub, fill=SUB)

    # full board
    fx = (W - full_w) // 2
    im.paste(fit(full, full_w), (fx, header_h))
    d.rectangle([fx - 1, header_h - 1, fx + full_w, header_h + full_h], outline=LINE)
    cap = "全板：Ø100 圆板 · autoroute-3 布通 45/45 网，局部重布后 DRC 0 · USB-C 东缘正交贴边 · 3 按键直线 7.4mm · 顶层红 / 底层蓝 · 色块为双面 GND 覆铜"
    tw = d.textlength(cap, font=f_cap)
    d.text(((W - tw) / 2, header_h + full_h + 14), cap, font=f_cap, fill=TEXT)

    y = header_h + full_h + 72
    for i, (fn, title, desc) in enumerate(cells):
        col = i % 2
        x = PAD + col * (colw + GAP)
        d.rounded_rectangle([x, y, x + colw + 10, y + ch + cap_h - 6], radius=12, fill=CARD, outline=LINE)
        img = fit(Image.open(PRE / fn).convert("RGB"), colw - 10)
        ih = img.height
        im.paste(img, (x + 5, y + 6))
        d.text((x + 16, y + 6 + ih + 8), title, font=f_cap, fill=TITLE)
        words, line, lines = [], "", []
        for chx in desc:
            if d.textlength(line + chx, font=f_desc) > colw - 24:
                lines.append(line); line = chx
            else:
                line += chx
        if line: lines.append(line)
        for li, ln in enumerate(lines[:2]):
            d.text((x + 16, y + 6 + ih + 42 + li * 25), ln, font=f_desc, fill=SUB)
        if col == 1:
            y += ch + cap_h + GAP

    d.text((PAD, H - 32), "数据来源：hardware/build/pcb_plan.json ← hardware/spec/lev-orb-base-pcb.json（含 mechanical 规则）；截图 workflow/pcb_capture.py；装配示意 workflow/pcb_assembly_plan.py",
           font=f_foot, fill=(110, 124, 150))
    out = PRE / "pcb_layout_review.png"
    im.save(out, optimize=True)
    print("saved", out, im.size)


if __name__ == "__main__":
    main()

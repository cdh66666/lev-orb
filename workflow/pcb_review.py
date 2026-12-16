# -*- coding: utf-8 -*-
"""把 hardware/build/preview/pcb_layout_*.png 拼成一张布局评审图 pcb_layout_review.png。
输入为嘉立创EDA专业版渲染的真实截图（pcb_export_png.js 导出），本脚本只做排版与中文标注。"""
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
    full = Image.open(PRE / "pcb_layout_full.png").convert("RGB")
    cells = [
        ("pcb_layout_power.png", "① 电源区（左）", "DC-005 12V 输入 → B340A 防反接 → LM2596S-5.0（100µH）→ AMS1117-3.3"),
        ("pcb_layout_hall.png", "② 霍尔簇（板心）", "U6/Z 在原点，U4/X 向东 23mm，U5/Y 向北 23mm；RC 退耦贴脚"),
        ("pcb_layout_north.png", "③ 北区（Y 轴）", "U3 DRV8876 + 自举/VM 退耦 → J3 Y 线圈端子；J5 灯环座 + U9 红外同步"),
        ("pcb_layout_south.png", "④ 南区（X 轴）", "U2 DRV8876 + 自举/VM 退耦 → J2 X 线圈端子（与北区镜像对称）"),
        ("pcb_layout_east.png", "⑤ 东区（主控 / 接口）", "U1 ESP32-S3-WROOM-1，天线朝外 + 禁布区；USB-C J4、UART J6、U9 红外"),
        ("pcb_layout_switches.png", "⑥ 按键区（丝印修正后）", "RESET / BOOT / USER 标签上移，避开 SW1–SW3 位号；MH1 = 4×Ø3.2 非金属化安装孔之一"),
    ]
    colw = (W - 2 * PAD - GAP) // 2
    full_w = 1080
    full_h = round(full.height * full_w / full.width)
    rows = (len(cells) + 1) // 2
    # compute cell heights
    ch = round(850 * colw / 1080)
    header_h = 150
    cap_h = 96
    H = header_h + full_h + 58 + rows * (ch + cap_h + GAP) + PAD
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    f_title, f_sub = font(FONT_B, 46), font(FONT_R, 22)
    f_cap, f_desc = font(FONT_B, 24), font(FONT_R, 18)
    f_foot = font(FONT_R, 17)

    # header
    d.text((PAD, 34), "lev-orb 底座板 · PCB 布局 v1（布线前评审）", font=f_title, fill=TITLE)
    d.text((PAD, 96), "Ø160 mm 圆形 FR-4 · 2 层 / 1.6 mm · 64 器件 / 45 网络 · 4×Ø3.2 非金属化安装孔 · U1 天线禁布区 · 当前仅飞线（尚未布线）",
           font=f_sub, fill=SUB)

    # full board
    fx = (W - full_w) // 2
    im.paste(fit(full, full_w), (fx, header_h))
    d.rectangle([fx - 1, header_h - 1, fx + full_w, header_h + full_h], outline=LINE)
    cap = "全板（嘉立创EDA专业版渲染）：圆形板框 R=80 mm · 64 个器件全部落位 · 蓝色飞线为尚未布线的连接"
    tw = d.textlength(cap, font=f_cap)
    d.text(((W - tw) / 2, header_h + full_h + 14), cap, font=f_cap, fill=TEXT)

    y = header_h + full_h + 72
    for i, (fn, title, desc) in enumerate(cells):
        col = i % 2
        x = PAD + col * (colw + GAP)
        d.rounded_rectangle([x, y, x + colw + 10, y + ch + cap_h - 6], radius=12, fill=CARD, outline=LINE)
        img = fit(Image.open(PRE / fn).convert("RGB"), colw)
        im.paste(img, (x + 5, y + 6))
        d.text((x + 16, y + ch + 10), title, font=f_cap, fill=TITLE)
        # wrap description to panel width
        words, line, lines = [], "", []
        for chx in desc:
            if d.textlength(line + chx, font=f_desc) > colw - 24:
                lines.append(line); line = chx
            else:
                line += chx
        if line: lines.append(line)
        for li, ln in enumerate(lines[:2]):
            d.text((x + 16, y + ch + 44 + li * 24), ln, font=f_desc, fill=SUB)
        if col == 1:
            y += ch + cap_h + GAP

    # footer
    d.text((PAD, H - 32), "数据来源：hardware/build/pcb_plan.json（mil）← hardware/spec/lev-orb-base-pcb.json（mm）；截图 workflow/js/pcb_export_png.js",
           font=f_foot, fill=(110, 124, 150))
    out = PRE / "pcb_layout_review.png"
    im.save(out, optimize=True)
    print("saved", out, im.size)


if __name__ == "__main__":
    main()

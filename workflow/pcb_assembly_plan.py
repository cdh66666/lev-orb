# -*- coding: utf-8 -*-
"""机械装配 / 接口布局图（纯数据，需 Pillow）。
输入: hardware/spec/lev-orb-base-pcb.json + hardware/build/pcb_geom_mil.json
输出: hardware/build/preview/pcb_assembly_plan.png

图上标注：板框/安装孔紧固件禁布、对外接口位置与朝向（J1 西、J4 USB-C 东缘 rot90、J2/J3 线圈端子、
J5 灯环座、J6 UART）、按键直线间距、U1 天线禁布区、U9 朝上采光、装配顺序与外壳开孔参考。
"""
from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "hardware/spec/lev-orb-base-pcb.json"
GEOM = ROOT / "hardware/build/pcb_geom_mil.json"
OUT = ROOT / "hardware/build/preview/pcb_assembly_plan.png"
MIL = 0.0254
W, H = 1800, 1280
BG = (10, 14, 24)
BOARD = (17, 31, 32)
EDGE = (232, 198, 74)
TXT = (235, 240, 250)
SUB = (152, 168, 198)
ACC = (255, 208, 84)
DIM = (120, 210, 255)
WARN = (255, 120, 120)


def font(size, bold=False):
    p = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(p, size)
    except Exception:
        return ImageFont.load_default()


def dashed_circle(d, cx, cy, r, col, width=2, dash=10, gap=7):
    n = max(12, int(2 * math.pi * r / (dash + gap)))
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        # draw every other segment
        if i % 2 == 0:
            d.arc([cx - r, cy - r, cx + r, cy + r], math.degrees(a0), math.degrees(a1), fill=col, width=width)


def dashed_line(d, p0, p1, col, width=2, dash=9, gap=6):
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L == 0:
        return
    n = int(L / (dash + gap)) + 1
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    for i in range(n):
        s = i * (dash + gap)
        e = min(L, s + dash)
        if s >= L:
            break
        d.line([x0 + ux * s, y0 + uy * s, x0 + ux * e, y0 + uy * e], fill=col, width=width)


def arrow(d, p0, p1, col, width=4, head=13):
    d.line([p0, p1], fill=col, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for da in (2.55, -2.55):
        d.line([p1, (p1[0] + head * math.cos(ang + da), p1[1] + head * math.sin(ang + da))], fill=col, width=width)


def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""
            continue
        if d.textlength(cur + ch, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def main():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    geom = json.loads(GEOM.read_text(encoding="utf-8"))
    geom = geom.get("value", geom)
    R = spec["board"]["radius_mm"]
    mech = spec.get("mechanical", {})
    cx, cy, S = 585, 650, 7.2

    def X(x): return cx + x * S
    def Y(y): return cy - y * S

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im, "RGBA")

    # title
    d.text((56, 32), "lev-orb 底座板 · 机械装配 / 接口 / 规整布局（Ø100 mm · v4）", font=font(40, True), fill=TXT)
    d.text((58, 92), "板框 Ø100 mm · 2 层 FR-4 1.6 mm · 4×Ø3.2 非金属化安装孔 @ R45.5 · 64 器件 / 45 网络 · 64/64 正交朝向 + 10 组行列对齐",
           font=font(19), fill=SUB)

    # board
    d.ellipse([X(-R), Y(R), X(R), Y(-R)], fill=BOARD, outline=EDGE, width=4)
    d.ellipse([X(-R + 1.2), Y(R - 1.2), X(R - 1.2), Y(-R + 1.2)], outline=(255, 255, 255, 26), width=2)
    # axes
    dashed_line(d, (X(-R), Y(0)), (X(R), Y(0)), (255, 255, 255, 45), 2, 8, 8)
    dashed_line(d, (X(0), Y(-R)), (X(0), Y(R)), (255, 255, 255, 45), 2, 8, 8)
    d.text((X(R) - 120, Y(0) - 26), "+X", font=font(16, True), fill=SUB)
    d.text((X(0) + 10, Y(R) + 8), "+Y", font=font(16, True), fill=SUB)

    # antenna keepout
    for k in spec["keepouts"][:1]:
        x0, y0, x1, y1 = k["rect_mm"]
        box = [X(x0), Y(y1), X(x1), Y(y0)]
        d.rectangle(box, fill=(255, 80, 80, 30), outline=(255, 90, 90, 230), width=3)
        for kk in range(0, 40):
            off = -60 + kk * 10
            d.line([X(x0) + off, Y(y1), X(x0) + off + 40, Y(y0)], fill=(255, 90, 90, 55), width=1)
        d.text((X(x0) + 4, Y(y1) - 19), "ANT KEEPOUT", font=font(11, True), fill=(255, 150, 150))

    # components
    for des, p in spec["placements"].items():
        b = geom[des]["geom"]["fullBBox"]
        pts = [(b["minX"] * MIL, b["minY"] * MIL), (b["maxX"] * MIL, b["minY"] * MIL),
               (b["maxX"] * MIL, b["maxY"] * MIL), (b["minX"] * MIL, b["maxY"] * MIL)]
        c, s = math.cos(math.radians(p["rot"])), math.sin(math.radians(p["rot"]))
        q = [(X(p["x_mm"] + x * c - y * s), Y(p["y_mm"] + x * s + y * c)) for x, y in pts]
        if des.startswith("J"):
            fill, out = (92, 54, 36, 235), (255, 170, 90, 255)
        elif des.startswith("U"):
            fill, out = (36, 64, 112, 235), (140, 195, 255, 255)
        elif des.startswith("SW"):
            fill, out = (84, 58, 140, 235), (205, 170, 255, 255)
        elif des.startswith(("L", "D")) or des in ("C1", "C4"):
            fill, out = (102, 62, 34, 235), (255, 180, 110, 255)
        else:
            fill, out = (32, 78, 66, 210), (100, 190, 150, 220)
        d.polygon(q, fill=fill, outline=out, width=2)
        if des.startswith(("J", "U", "SW", "L")):
            d.text((X(p["x_mm"]) - 9, Y(p["y_mm"]) - 9), des, font=font(13, True), fill=(255, 255, 255))

    # mounting holes + screw keepout circles
    for h in spec["mounting_holes"]:
        r = h["hole_mm"] / 2
        d.ellipse([X(h["x_mm"] - r), Y(h["y_mm"] + r), X(h["x_mm"] + r), Y(h["y_mm"] - r)],
                  fill=(6, 8, 14), outline=(245, 245, 245), width=3)
        kr = float(mech.get("mount_fastener_keepout_mm", 3.5))
        dashed_circle(d, X(h["x_mm"]), Y(h["y_mm"]), kr * S, (255, 110, 110, 230), 2, 8, 5)
        d.text((X(h["x_mm"]) + 9, Y(h["y_mm"]) + 6), h["id"], font=font(15, True), fill=(255, 190, 190))

    # buttons row + dimension
    btn = mech.get("buttons")
    if btn:
        refs, xs, y = btn["refs"], btn["x_mm"], btn["y_mm"]
        full = {r: spec["placements"][r] for r in refs}
        yline = y
        dashed_line(d, (X(xs[0] - 4), Y(yline)), (X(xs[-1] + 4), Y(yline)), DIM, 2, 8, 6)
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]
            ya = yline - 5.6
            d.line([X(xa), Y(ya), X(xb), Y(ya)], fill=DIM, width=2)
            for xx in (xa, xb):
                d.line([X(xx), Y(ya) - 6, X(xx), Y(ya) + 6], fill=DIM, width=2)
            mid = (xa + xb) / 2
            d.text((X(mid) - 16, Y(ya) - 23), f"{btn['pitch_mm']:.1f}", font=font(15, True), fill=DIM)
        labels = {"SW1": "RESET", "SW2": "BOOT", "SW3": "USER"}
        for r in refs:
            p = spec["placements"][r]
            d.text((X(p["x_mm"]) - 22, Y(p["y_mm"]) - 48), labels.get(r, r), font=font(13, True), fill=(225, 210, 255))

    # interface arrows & callouts
    arr = (255, 200, 80, 255)
    # J1 west
    p1 = spec["placements"]["J1"]
    arrow(d, (X(p1["x_mm"] - 4), Y(p1["y_mm"] - 4)), (X(-R - 7), Y(0)), arr, 4)
    d.text((24, Y(0) - 30), "J1 DC-005 12V IN", font=font(16, True), fill=arr)
    d.text((24, Y(0) - 8), "朝西 · 端口内凹 0.7 mm", font=font(13), fill=SUB)
    d.text((24, Y(0) + 14), "外壳开孔 Ø8.0（y=0）", font=font(13), fill=SUB)

    # J4 east edge (orthogonal rot 90, radial 0 deg)
    p4 = spec["placements"]["J4"]
    arrow(d, (X(p4["x_mm"] + 4.0), Y(p4["y_mm"])), (X(R + 9), Y(0)), arr, 4)
    tx, ty = 700, 1028
    d.text((tx, ty), "J4 USB-C 东缘 rot 90 正交（朝东 0°）", font=font(14, True), fill=arr)
    d.text((tx, ty + 19), "端口内凹 0.45 mm · 外壳东侧开槽 10.5×4.5", font=font(12), fill=SUB)

    # J2 / J3 terminals
    for ref, yy, name in (("J3", 1, "Y"), ("J2", -1, "X")):
        p = spec["placements"][ref]
        arrow(d, (X(p["x_mm"] + 7), Y(p["y_mm"] + yy * 2)), (X(11), Y(yy * (R + 2))), arr, 3)
        if yy > 0:
            ty2 = Y(R) - 72
            d.text((X(11), ty2), f"{ref} {name} COIL 端子 KF301-5.0", font=font(15, True), fill=arr)
            d.text((X(11), ty2 + 19), "导线+螺丝刀净空 ≥12 mm（北侧留线槽）", font=font(13), fill=SUB)
        else:
            ty2 = Y(-R) + 14
            d.text((X(-25), ty2), f"{ref} {name} COIL 端子 KF301-5.0", font=font(15, True), fill=arr)
            d.text((X(-25), ty2 + 19), "导线+螺丝刀净空 ≥12 mm（南侧留线槽）", font=font(13), fill=SUB)

    # J5 LED ring connector
    p5 = spec["placements"]["J5"]
    arrow(d, (X(p5["x_mm"] - 5), Y(p5["y_mm"] + 4.5)), (352, 240), (150, 230, 140, 255), 3)
    d.text((228, 188), "J5 LED RING 3P XH", font=font(15, True), fill=(160, 235, 150))
    d.text((228, 208), "垂直插拔 · 上方净空 ≥15 mm", font=font(13), fill=SUB)

    # J6 UART
    p6 = spec["placements"]["J6"]
    d.text((X(p6["x_mm"]) - 92, Y(p6["y_mm"]) + 78), "J6 UART0 4P（内部调试）", font=font(12, True), fill=(160, 220, 255))
    # U9 IR lens-up
    p9 = spec["placements"]["U9"]
    d.ellipse([X(p9["x_mm"]) - 14, Y(p9["y_mm"]) - 14, X(p9["x_mm"]) + 14, Y(p9["y_mm"]) + 14],
              outline=(255, 150, 255, 255), width=2)
    arrow(d, (X(p9["x_mm"]), Y(p9["y_mm"]) - 18), (X(p9["x_mm"]), Y(p9["y_mm"]) - 44), (255, 150, 255, 255), 3)

    # dimension line
    y0 = Y(-R) + 92
    d.line([X(-R), y0, X(R), y0], fill=ACC, width=3)
    for xx in (-R, R):
        d.line([X(xx), y0 - 10, X(xx), y0 + 10], fill=ACC, width=3)
    lab = "Ø100 mm（R = 50 mm）"
    lw = d.textlength(lab, font=font(22, True))
    d.rectangle([cx - lw / 2 - 14, y0 - 20, cx + lw / 2 + 14, y0 + 20], fill=BG)
    d.text((cx - lw / 2, y0 - 17), lab, font=font(22, True), fill=ACC)
    d.text((X(-R) - 10, y0 + 16), "螺钉紧固件禁布 R3.5 mm（红虚线圈）", font=font(14), fill=(255, 170, 170))

    # ---------- right info panel ----------
    px0, py = 1010, 146
    pw = W - px0 - 36
    d.rounded_rectangle([px0, py, W - 30, H - 34], radius=18, fill=(15, 21, 36), outline=(44, 58, 86), width=2)
    x = px0 + 24
    y = py + 20
    maxw = pw - 42

    def section(title, col=ACC):
        nonlocal y
        d.text((x, y), title, font=font(23, True), fill=col)
        y += 36

    def line(txt, fnt=None, col=SUB, gap=25):
        nonlocal y
        fnt = fnt or font(16)
        for ln in wrap(d, txt, fnt, maxw):
            d.text((x, y), ln, font=fnt, fill=col)
            y += gap

    section("板框 / 安装")
    for ln in [
        "Ø100 mm 圆板（R50），2 层 FR-4，板厚 1.6 mm",
        "4×Ø3.2 mm 非金属化孔，R45.5 螺栓圆：±32.17, ±32.17 mm",
        "M3 铜柱 + 螺钉头 R3.5 mm 禁布（红虚线圈内无器件）",
        "四孔对称 45°：以 J1 朝西 / J3 朝北 / USB-C 朝东为唯一装配方向",
    ]:
        line("• " + ln, font(16), TXT, 25)
    y += 6

    section("对外接口（外壳开孔基准）", (255, 190, 90))
    for ln in [
        "J1 DC-005：x=-38.5, y=0 朝西；端口内凹 0.70 mm；开孔 Ø8.0",
        "J4 USB-C：x=44.33, y=0（东缘 rot 90 正交）；端口内凹 0.45 mm；外壳东侧开 10.5×4.5 槽",
        "J2 X 线圈 / J3 Y 线圈（KF301-5.0-2P）：板南/北缘；压线+螺丝刀纵向净空 ≥12 mm",
        "J5 LED 灯环（XH 3P）：(-15, 31.5)，垂直插拔；上方净空 ≥15 mm",
        "J6 UART0（XH 4P）：(24.5, -33.5)，内部调试，不对外壳开孔",
        "U9 IR：(32.0, -1.0) 感光面朝上，顶盖开 IR 透光窗；U1：(27.0, 11.5)，天线禁布区 16.1–37.6 / 21.0–30.5",
    ]:
        line("• " + ln, font(15), TXT, 23)
    y += 6

    section("按键 / 光路", (205, 170, 255))
    for ln in [
        "SW3 USER / SW2 BOOT / SW1 RESET：同一 y=35.5 直线排布，x=10.0 / 17.4 / 24.8，间距 7.4 mm",
        "顶盖 3×按键导孔按同一直线与间距开孔（Ø4.0 推杆 + 帽）",
        "U9 TSOP38238（32,-1，紫圈↑）：引脚 90° 折弯、感光面朝上，顶盖留 IR 透光窗；远离灯环接线与高器件遮挡",
    ]:
        line("• " + ln, font(15), TXT, 23)
    y += 6

    section("装配顺序 / 结构检查", (150, 230, 150))
    for i, ln in enumerate([
        "SMT 先焊：U1/U2/U3/U7/U8/霍尔/阻容；再焊 THT：J1–J6、SW1–3；最后折弯焊接 U9。",
        "板固定：4×M3 铜柱 + 尼龙垫圈；禁布圈内无器件、无丝印压孔。",
        "返修间距：>5 mm 大件本体间隙 ≥0.8 mm（U7–L1 1.6 / C4–U8 1.1 / 其余 ≥0.8）。",
        "建议板面以上净高 ≥18 mm（XH/KF301 插头 + 线弯），铜柱高度按外壳定。",
    ], 1):
        line(f"{i}. {ln}", font(15), TXT, 24)
    y += 6

    section("本轮（v4 规整 + 可布线）关键改动", (255, 150, 120))
    for ln in [
        "v3 的 J4 斜 60°（非正交）使自动布线判 USB_DP/DN/CC1/CC2 6 个焊盘不可达（布通率仅 91.3%）；本轮改东缘 rot 90 正交贴边（内凹 0.45 mm）",
        "U1 移至北中偏东 (27.0, 11.5)，天线禁布区随移 16.1–37.6 / 21.0–30.5；U9 移至 (32, -1) 朝上采光",
        "所有 64 器件仅 0/90/180/270 正交朝向；10 组阻容行/列等间距对齐（mechanical.rows，测试强制校验）",
        "U1 去耦/配置 R2/C26/C25 与 R1/C27/R3 两行 4 mm 等距；USB R5/R6/D3 列 x=38.5 间距 5 mm；C28 对齐 x=32.5",
        "按键 SW3/2/1 保持直线 y=35.5、7.4 mm 间距；J5 (-15,31.5)、J1 西、J2/J3 南北保持",
    ]:
        line("• " + ln, font(14), (235, 200, 180), 22)

    d.text((56, H - 32), "来源：hardware/spec/lev-orb-base-pcb.json（mechanical 约束）+ pcb_geom_mil.json；图为俯视装配示意，尺寸以 JSON 为准。",
           font=font(14), fill=(110, 125, 152))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT, optimize=True)
    print("saved", OUT, im.size)


if __name__ == "__main__":
    main()

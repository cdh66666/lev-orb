#!/usr/bin/env python3
"""Hand-authored lev-orb schematic layouts (block style, direct wiring).

Each page has two functions:
  place_pN(b)  -> part placements  (designator, anchor x, anchor y, rotation)
  wire_pN(b)   -> drawing ops      (wires, power flags, net labels, texts, boxes, NC marks)

Coordinates are schematic units (10 mil).  y points up (A4 sheet ~1170 x 825,
title block occupies the bottom-right below y~261).
Grid rule: EDA ERC rule NETOBJECTONGRID wants every net object (wire vertex,
power flag anchor, component anchor) on the 5-unit schematic grid, so all
placements and wire/flag/label coordinates are snapped to multiples of 5 here.

Style rules (human engineer style):
  * wires inside a block are drawn pin-to-pin as real copper lines; where
    several pins share a net they are chained into ONE polyline (an EDA wire
    only carries a net when it is a single connected polyline or carries a
    flag/label, so a net is never split into dangling pieces);
  * signals that stay inside a block are drawn as real wires between pins;
  * power rails use GND / +12V / +5V / +3V3 net flags;
  * net labels only where a signal leaves the block (MCU fan-out, page links);
  * each functional block sits in a thin rectangle with a title above it.

Pin lookups:  b.P(designator, pin_number) -> (x, y)  (measured after placement)
Flag rotation cheat-sheet (empirically verified, anchor == connection pin):
  Power: 0 = symbol up, 90 = left, 180 = down, 270 = right
  GND  : 0 = symbol down, 90 = right, 180 = up, 270 = left
"""

import math


def _s5(v):
    """Snap a coordinate to the 5-unit schematic grid (half away from zero)."""
    return int(math.floor(v / 5.0 + 0.5)) * 5


class Layout:
    def __init__(self, name):
        self.name = name
        self.places = []          # [(d, x, y, rot), ...]
        self.pins = {}            # d -> {num: (x, y)}
        self.pin_ids = {}         # d -> {num: pinId}
        self.ops = []

    # ---------- phase 1 ----------
    def put(self, d, x, y, rot=0):
        self.places.append((d, _s5(x), _s5(y), rot))

    # ---------- phase 2 helpers ----------
    def P(self, d, num):
        return self.pins[d][str(num)]

    def W(self, *pts, net=None):
        # Human-style drawings do not paint net names on every wire (the EDA
        # renders an explicit net= as on-wire text).  Nets are carried by
        # power flags and by explicit net labels placed where a signal leaves
        # a block, or by drawing the whole shared net as ONE polyline.
        # All vertices snap to the 5-unit grid; consecutive duplicates are
        # dropped (zero-length stubs collapse onto the pin, which is fine
        # because the flag/label sits at that same snapped point).
        # `net` is accepted for readability but not emitted.
        p = []
        for x, y in pts:
            q = [_s5(x), _s5(y)]
            if p and p[-1] == q:
                continue
            p.append(q)
        if len(p) < 2:
            return
        self.ops.append({"k": "w", "net": None, "p": p})

    def G(self, x, y, r=0):
        self.ops.append({"k": "g", "x": _s5(x), "y": _s5(y), "r": r})

    def PW(self, net, x, y, r=0):
        self.ops.append({"k": "p", "net": net, "x": _s5(x), "y": _s5(y), "r": r})

    def L(self, net, x, y):
        self.ops.append({"k": "l", "net": net, "x": _s5(x), "y": _s5(y)})

    def T(self, text, x, y):
        self.ops.append({"k": "t", "text": text, "x": int(x), "y": int(y)})

    def R(self, x, y, w, h):
        self.ops.append({"k": "r", "x": int(x), "y": int(y), "w": int(w), "h": int(h)})

    def NC(self, d, num):
        self.ops.append({"k": "nc", "d": d, "num": str(num)})


def _stub_label(b, px, py, dx, dy, net):
    """Short wire from a pin to (px+dx, py+dy) carrying `net`, with a net label at the end."""
    b.W((px, py), (px + dx, py + dy), net=net)
    b.L(net, px + dx, py + dy)


# =====================================================================
# PAGE 0 - 01 电源与接口
# =====================================================================
def place_p0(b):
    # A. 12V input / reverse protection / input caps
    b.put("J1", 100, 700, 0)
    b.put("D1", 215, 710, 180)
    b.put("C1", 285, 690, 0)      # new cap symbol is vertical at rot 0 (pin1 top)
    b.put("C2", 330, 690, 270)
    b.put("C3", 395, 690, 270)    # C15850 cap symbol is horizontal at rot 0 -> rot 270 = vertical pin1 top
    # B. 12V -> 5V buck (LM2596S-5.0)
    b.put("U7", 770, 680, 0)
    b.put("D4", 770, 745, 180)
    b.put("D2", 665, 670, 270)
    b.put("L1", 620, 690, 180)
    b.put("C4", 562, 670, 270)
    b.put("C5", 520, 670, 270)
    b.put("C8", 478, 670, 270)
    # C. 5V -> 3.3V (AMS1117-3.3)
    b.put("U8", 960, 690, 0)
    b.put("C6", 1045, 670, 270)   # same C15850 symbol -> rot 270 vertical, pin1 top at y=690
    b.put("C7", 1085, 670, 270)
    # D. USB-C power sink (rotated 180 so signals fan out into open space on the right)
    b.put("J4", 360, 460, 180)
    b.put("C28", 540, 395, 270)
    b.put("D3", 620, 415, 180)
    b.put("R5", 520, 435, 0)
    b.put("R6", 520, 495, 0)
    # E. UART0 debug header
    b.put("J6", 900, 440, 0)


def wire_p0(b):
    # ---------------- A: 12V input ----------------
    b.R(48, 622, 382, 130)
    b.T("A · 12V 输入 / 防反接 / 滤波", 56, 758)
    j1_1, j1_2, j1_3 = b.P("J1", "1"), b.P("J1", "2"), b.P("J1", "3")
    d1_1, d1_2 = b.P("D1", "1"), b.P("D1", "2")
    # J1.1 -> D1.A (pin2)
    b.W(j1_1, d1_2, net="VIN_12V")
    b.L("VIN_12V", 160, 710)
    # D1.K (pin1) -> +12V rail through C1.1 / C2.1 / C3.1 -> +12V flag
    # (pins must sit on polyline vertices, a mid-segment pin is not picked up by EDA)
    b.W(d1_1, b.P("C1", "1"), b.P("C2", "1"), b.P("C3", "1"), (404, d1_1[1]), (404, 728), net="+12V")
    b.L("+12V", 246, 710)
    b.PW("+12V", 404, 728, 0)
    # J1 GND pins (2, 3) -> one GND flag below
    b.W(j1_3, (146, j1_3[1]), (146, j1_2[1]), j1_2, net="GND")
    b.G(146, j1_2[1], 0)
    # bulk + ceramic caps to GND
    for d in ("C1", "C2", "C3"):
        p = b.P(d, "2")
        b.W(p, (p[0], 652), net="GND")
        b.G(p[0], 652, 0)

    # ---------------- B: buck ----------------
    b.R(444, 590, 398, 162)
    b.T("B · 12V→5V 降压（LM2596S-5.0/NOPB · 3A）", 452, 758)
    u7 = {n: b.P("U7", str(n)) for n in range(1, 7)}
    # VIN(1) <- +12V flag
    b.W(u7[1], (u7[1][0] - 14, u7[1][1]), (u7[1][0] - 14, u7[1][1] + 16), net="+12V")
    b.PW("+12V", u7[1][0] - 14, u7[1][1] + 16, 0)
    # SW node: OUT(2) -> D2.K(pin1) -> L1.1
    b.W(u7[2], b.P("D2", "1"), b.P("L1", "1"), net="BUCK_SW")
    b.L("BUCK_SW", 674, 690)
    # D2 anode -> GND
    b.W(b.P("D2", "2"), (b.P("D2", "2")[0], 632), net="GND")
    b.G(b.P("D2", "2")[0], 632, 0)
    # L1.2 -> +5V rail through C4/C5/C8 tops -> +5V flag
    b.W(b.P("L1", "2"), (590, 690), b.P("C4", "1"), b.P("C5", "1"), b.P("C8", "1"), (456, 690), (456, 714), net="+5V")
    b.PW("+5V", 456, 714, 0)
    for d in ("C4", "C5", "C8"):
        p = b.P(d, "2")
        b.W(p, (p[0], 632), net="GND")
        b.G(p[0], 632, 0)
    # FB(4) -> +5V rail (runs below the cap GND flags, joins the rail at x=590)
    b.W(u7[4], (u7[4][0] - 10, u7[4][1]), (u7[4][0] - 10, 602), (590, 602), (590, 690), net="+5V")
    b.L("+5V", 610, 602)
    # ON/OFF(5) -> GND via net label (keeps the flag glyph clear of the FB wire)
    b.W(u7[5], (u7[5][0], u7[5][1] - 34), net="GND")
    b.L("GND", u7[5][0], u7[5][1] - 34)
    # GND(3) -> GND flag pointing left
    b.W(u7[3], (u7[3][0] - 17, u7[3][1]), net="GND")
    b.G(u7[3][0] - 17, u7[3][1], 270)
    # GND(6) -> GND
    b.W(u7[6], (u7[6][0] + 17, u7[6][1]), (u7[6][0] + 17, u7[6][1] - 16), net="GND")
    b.G(u7[6][0] + 17, u7[6][1] - 16, 0)
    # D4: reverse-protection across LM2596S (pin2 A = +5V, pin1 K = +12V)
    d4_1, d4_2 = b.P("D4", "1"), b.P("D4", "2")
    b.W(d4_2, (d4_2[0] - 15, d4_2[1]), net="+5V")
    b.PW("+5V", d4_2[0] - 15, d4_2[1], 0)
    b.W(d4_1, (d4_1[0] + 15, d4_1[1]), net="+12V")
    b.PW("+12V", d4_1[0] + 15, d4_1[1], 0)

    # ---------------- C: 3.3V LDO ----------------
    b.R(852, 600, 266, 152)
    b.T("C · 5V→3.3V（AMS1117-3.3）", 860, 758)
    u8 = {n: b.P("U8", str(n)) for n in range(1, 5)}
    # GND(1) -> GND flag above
    b.W(u8[1], (u8[1][0] - 10, u8[1][1]), (u8[1][0] - 10, u8[1][1] + 18), net="GND")
    b.G(u8[1][0] - 10, u8[1][1] + 18, 180)
    # VIN(3) <- +5V flag hanging down in the corridor between the VOUT loop and the body
    b.W(u8[3], (890, u8[3][1]), (890, 662), net="+5V")
    b.PW("+5V", 890, 662, 180)
    # VOUT(2) tied to VOUT(4) by a loop under the body (left leg at x=868 clears the flag)
    b.W(u8[2], (868, 690), (868, 630), (1028, 630), (1028, 690), u8[4], net="+3V3")
    b.L("+3V3", 950, 630)
    # +3V3 rail through C6.1 / C7.1 -> +3V3 flag
    b.W(u8[4], b.P("C6", "1"), b.P("C7", "1"), (1104, 690), (1104, 714), net="+3V3")
    b.PW("+3V3", 1104, 714, 0)
    for d in ("C6", "C7"):
        p = b.P(d, "2")
        b.W(p, (p[0], 632), net="GND")
        b.G(p[0], 632, 0)

    # ---------------- D: USB-C ----------------
    b.R(286, 338, 490, 222)
    b.T("D · USB-C 供电（仅取电，USB_DP/DN 以标签去 02 页）", 294, 566)
    j4 = lambda n: b.P("J4", n)
    # GND pins A1B12 (bottom row) / B1A12 (top row) -> short stub + flag
    b.W(j4("A1B12"), (440, j4("A1B12")[1]), (440, 382), net="GND")
    b.G(440, 382, 0)
    b.W(j4("B1A12"), (440, j4("B1A12")[1]), (440, 538), net="GND")
    b.G(440, 538, 0)
    # VBUS: one polyline B4A9 -> down at x=600 into D3.2 -> C28.1 -> A4B9
    b.W(j4("B4A9"), (600, j4("B4A9")[1]), b.P("D3", "2"), b.P("C28", "1"), j4("A4B9"), net="USB_VBUS")
    b.L("USB_VBUS", 452, 415)
    # C28.2 -> GND
    p = b.P("C28", "2")
    b.W(p, (p[0], 358), net="GND")
    b.G(p[0], 358, 0)
    # D3.K(pin1) -> +5V flag
    q = b.P("D3", "1")
    b.W(q, (q[0], 432), net="+5V")
    b.PW("+5V", q[0], 432, 0)
    # CC1 / CC2 5.1k pulldown (R5 flag points up above the 435 rail; R6 flag hangs
    # below at x=580, clear of both the VBUS rail at y=415 and the C28 designator)
    b.W(j4("A5"), b.P("R5", "1"), net="CC1")
    b.L("CC1", 470, b.P("R5", "1")[1])
    b.W(b.P("R5", "2"), (560, b.P("R5", "2")[1]), net="GND")
    b.G(560, b.P("R5", "2")[1], 180)
    b.W(j4("B5"), b.P("R6", "1"), net="CC2")
    b.L("CC2", 470, b.P("R6", "1")[1])
    b.W(b.P("R6", "2"), (580, b.P("R6", "2")[1]), (580, 475), net="GND")
    b.G(580, 475, 0)
    # USB data pairs -> net labels (staggered columns so the texts do not collide)
    b.W(j4("B7"), (432, j4("B7")[1]), net="USB_DN"); b.L("USB_DN", 432, j4("B7")[1])
    b.W(j4("A6"), (466, j4("A6")[1]), net="USB_DP"); b.L("USB_DP", 466, j4("A6")[1])
    b.W(j4("A7"), (432, j4("A7")[1]), net="USB_DN"); b.L("USB_DN", 432, j4("A7")[1])
    b.W(j4("B6"), (466, j4("B6")[1]), net="USB_DP"); b.L("USB_DP", 466, j4("B6")[1])
    # SBU pins unused
    b.NC("J4", "B8"); b.NC("J4", "A8")
    # shell pins 4..1 (tips collinear at x=325) -> vertical tie + tail to GND flag
    p4, p1 = j4("4"), j4("1")
    b.W(p4, j4("3"), j4("2"), p1, (302, p1[1]), (302, 470), net="GND")
    b.G(302, 470, 0)

    # ---------------- E: UART0 header ----------------
    b.R(808, 384, 200, 144)
    b.T("E · 调试串口 UART0（3.3V TTL）", 816, 534)
    j6 = lambda n: b.P("J6", n)
    b.W(j6("1"), (862, j6("1")[1]), (862, 472), net="+3V3")
    b.PW("+3V3", 862, 472, 0)
    _stub_label(b, j6("2")[0], j6("2")[1], -51, 0, "U0TXD")
    _stub_label(b, j6("3")[0], j6("3")[1], -33, 0, "U0RXD")
    b.W(j6("4"), (868, j6("4")[1]), (868, 408), net="GND")
    b.G(868, 408, 0)

    # ---------------- notes ----------------
    b.T("设计说明", 820, 366)
    b.T("1. +12V 由 DC-005 输入，经 D1 防反接后供 X/Y 线圈 H 桥（03 页）。", 820, 342)
    b.T("2. LM2596S-5.0 降到 +5V（3A），AMS1117-3.3 再降到 +3V3。", 820, 318)
    b.T("3. USB-C 仅取电：CC1/CC2 各接 5.1k 下拉；数据线 USB_DP/DN 去 02 页。", 820, 294)
    b.T("4. 同一块内的连线直接画通，块间信号才用网络标签；电源用符号。", 820, 270)


# =====================================================================
# PAGE 1 - 02 主控 MCU
# =====================================================================
def place_p1(b):
    b.put("U1", 480, 560, 0)
    # EN / RESET cluster
    b.put("R1", 270, 620, 270)
    b.put("C27", 300, 548, 270)
    b.put("SW1", 200, 540, 0)
    # BOOT cluster
    b.put("R2", 660, 495, 270)
    b.put("SW2", 630, 435, 0)
    # USER cluster (kept 10 units lower so the title clears the EN box bottom)
    b.put("R3", 320, 410, 270)
    b.put("SW3", 300, 320, 0)
    # LED ring
    b.put("R4", 770, 450, 0)
    b.put("J5", 870, 450, 0)
    # IR sync
    b.put("U9", 890, 338, 0)
    b.put("C23", 820, 300, 270)    # pin1 top = +5V, pin2 bottom = GND
    # 3V3 decoupling
    b.put("C25", 660, 732, 180)
    b.put("C26", 710, 732, 270)


def wire_p1(b):
    b.T("U1 · ESP32-S3-WROOM-1-N16R8", 395, 712)
    u1 = lambda n: b.P("U1", str(n))
    # unused module pins -> no-connect marks
    for num in (16, 18, 19, 20, 24, 25, 26, 28, 29, 30, 31, 32, 33, 34, 35):
        b.NC("U1", num)

    # ---------------- EN / RESET cluster ----------------
    b.R(150, 490, 176, 194)
    b.T("复位 EN · 上电延时", 158, 690)
    # EN network: one polyline SW1.1 -> SW1.2 -> R1.2 -> C27.1 -> U1.3
    r1a, r1b = b.P("R1", "1"), b.P("R1", "2")          # 1: +3V3 (top), 2: EN (bottom)
    c27a, c27b = b.P("C27", "1"), b.P("C27", "2")      # 1: EN (top), 2: GND (bottom)
    sw1 = lambda n: b.P("SW1", n)
    b.W(sw1("1"), sw1("2"), (245, sw1("2")[1]), (245, r1b[1]), r1b, (285, r1b[1]),
        (285, c27a[1]), c27a, (c27a[0], 585), u1(3), net="EN_MCU")
    b.L("EN_MCU", 330, 585)
    b.W(r1a, (r1a[0], r1a[1] + 18), net="+3V3")
    b.PW("+3V3", r1a[0], r1a[1] + 18, 0)
    b.W(c27b, (c27b[0], c27b[1] - 14), net="GND")
    b.G(c27b[0], c27b[1] - 14, 0)
    b.W(sw1("3"), (sw1("3")[0], sw1("3")[1] - 16), net="GND")
    b.G(sw1("3")[0], sw1("3")[1] - 16, 0)
    b.W(sw1("4"), (sw1("4")[0], sw1("4")[1] - 16), net="GND")
    b.G(sw1("4")[0], sw1("4")[1] - 16, 0)

    # ---------------- U1 power pins ----------------
    # pin1 GND -> flag above
    b.W(u1(1), (352, u1(1)[1]), (352, 632), net="GND")
    b.G(352, 632, 180)
    # pin2 +3V3 -> flag below
    b.W(u1(2), (366, u1(2)[1]), net="+3V3")
    b.L("+3V3", 366, u1(2)[1])
    # pins 40/41 GND: vertical tie at the pin tips, flag above pin 41
    b.W(u1(40), u1(41), (u1(41)[0], u1(41)[1] + 30), net="GND")
    b.G(u1(41)[0], u1(41)[1] + 30, 180)

    # ---------------- left fan-out (page links -> labels) ----------------
    left = [(4, "X_PWM"), (5, "X_DIR"), (6, "Y_PWM"), (7, "Y_DIR"),
            (8, "X_nSLEEP"), (9, "Y_nSLEEP"), (10, "X_nFAULT"), (11, "Y_nFAULT"),
            (12, "HALL_Y"), (13, "USB_DN"), (14, "USB_DP")]
    for n, name in left:
        p = u1(n)
        _stub_label(b, p[0], p[1], -62, 0, name)

    # ---------------- right side: BOOT cluster ----------------
    b.R(604, 382, 110, 174)
    b.T("BOOT", 612, 540)
    _stub_label(b, u1(36)[0], u1(36)[1], 29, 0, "U0RXD")
    _stub_label(b, u1(37)[0], u1(37)[1], 29, 0, "U0TXD")
    _stub_label(b, u1(38)[0], u1(38)[1], 29, 0, "Y_IPROPI")
    _stub_label(b, u1(39)[0], u1(39)[1], 29, 0, "X_IPROPI")
    r2a, r2b = b.P("R2", "1"), b.P("R2", "2")          # 1: +3V3 (top), 2: BOOT_N (bottom)
    b.W(r2a, (r2a[0], r2a[1] + 16), net="+3V3")
    b.PW("+3V3", r2a[0], r2a[1] + 16, 0)
    sw2 = lambda n: b.P("SW2", n)
    # BOOT_N: U1.27 -> up -> SW2.1 -> across pin row -> SW2.2 -> up -> R2.2
    b.W(u1(27), (sw2("1")[0], 475), sw2("1"), sw2("2"), (sw2("2")[0], 475), r2b, net="BOOT_N")
    b.L("BOOT_N", 570, 475)
    b.W(sw2("3"), (sw2("3")[0], sw2("3")[1] - 18), net="GND")
    b.G(sw2("3")[0], sw2("3")[1] - 18, 0)
    b.W(sw2("4"), (sw2("4")[0], sw2("4")[1] - 18), net="GND")
    b.G(sw2("4")[0], sw2("4")[1] - 18, 0)

    # ---------------- bottom pins ----------------
    # pin15 HALL_X / pin17 HALL_Z -> down then short horizontal label tails
    b.W(u1(15), (u1(15)[0], 398), (402, 398), net="HALL_X")
    b.L("HALL_X", 402, 398)
    b.W(u1(17), (u1(17)[0], 382), (402, 382), net="HALL_Z")
    b.L("HALL_Z", 402, 382)
    # pin21 USER_BTN: one polyline U1.21 -> (490,374) -> (300,374) -> R3.2 -> SW3.2 -> SW3.1
    r3a, r3b = b.P("R3", "1"), b.P("R3", "2")
    sw3 = lambda n: b.P("SW3", n)
    b.W(u1(21), (u1(21)[0], 374), (300, 374), (300, r3b[1]), r3b, sw3("2"), sw3("1"), net="USER_BTN")
    b.L("USER_BTN", 305, 374)
    b.W(r3a, (r3a[0], r3a[1] + 20), net="+3V3")
    b.PW("+3V3", r3a[0], r3a[1] + 20, 0)
    b.W(sw3("3"), (sw3("3")[0], sw3("3")[1] - 16), net="GND")
    b.G(sw3("3")[0], sw3("3")[1] - 16, 0)
    b.W(sw3("4"), (sw3("4")[0], sw3("4")[1] - 16), net="GND")
    b.G(sw3("4")[0], sw3("4")[1] - 16, 0)
    b.R(256, 266, 96, 204)
    b.T("USER 按键", 262, 476)

    # pin22 PPS_SYNC -> U9.1: down, right below the USER block, up into the IR block
    b.W(u1(22), (u1(22)[0], 272), (798, 272), (798, 348), b.P("U9", "1"), net="PPS_SYNC")
    b.L("PPS_SYNC", 524, 272)

    # ---------------- LED ring ----------------
    b.R(730, 404, 204, 102)
    b.T("灯环 LED · 5V / DIN", 738, 512)
    # pin23 LED_MCU -> R4.1 (down, right under the BOOT box, up into the LED block)
    b.W(u1(23), (u1(23)[0], 364), (744, 364), (744, 450), b.P("R4", "1"), net="LED_MCU")
    b.L("LED_MCU", 610, 364)
    # R4.2 -> J5.2 (LED_DIN)
    b.W(b.P("R4", "2"), b.P("J5", "2"), net="LED_DIN")
    b.L("LED_DIN", 800, 450)
    # J5.1 +5V
    b.W(b.P("J5", "1"), (838, b.P("J5", "1")[1]), (838, 480), net="+5V")
    b.PW("+5V", 838, 480, 0)
    # J5.3 GND
    b.W(b.P("J5", "3"), (838, b.P("J5", "3")[1]), (838, 428), net="GND")
    b.G(838, 428, 0)

    # ---------------- 3V3 decoupling ----------------
    for d in ("C25", "C26"):
        a, c = b.P(d, "1"), b.P(d, "2")
        b.W(a, (a[0], a[1] + 18), net="+3V3")
        b.PW("+3V3", a[0], a[1] + 18, 0)
        b.W(c, (c[0], c[1] - 18), net="GND")
        b.G(c[0], c[1] - 18, 0)
    b.T("3V3 去耦：C25 22uF + C26 100nF（靠近 U1 的 3V3/GND 引脚）", 596, 790)

    # ---------------- IR sync (TSOP38238) ----------------
    b.R(784, 236, 200, 166)
    b.T("红外 38k 同步", 852, 384)
    u9 = lambda n: b.P("U9", n)
    # pin2 GND -> flag pointing left
    b.W(u9("2"), (862, u9("2")[1]), net="GND")
    b.G(862, u9("2")[1], 270)
    # pin3 +3V3 -> left, then into C23.1 (top pin); +3V3 flag stands on the bend
    b.W(u9("3"), (846, u9("3")[1]), (846, b.P("C23", "1")[1]), (830, b.P("C23", "1")[1]), b.P("C23", "1"), net="+3V3")
    b.PW("+3V3", 830, b.P("C23", "1")[1], 0)
    # C23.2 (bottom pin) -> short stub down -> GND flag
    b.W(b.P("C23", "2"), (b.P("C23", "2")[0], 262), net="GND")
    b.G(b.P("C23", "2")[0], 262, 0)

    # ---------------- notes ----------------
    b.T("设计说明", 40, 472)
    b.T("1. C25 22uF + C26 100nF 就近去耦 U1 的 3V3/GND。", 40, 448)
    b.T("2. EN：R1 10k 上拉 + C27 1uF 延时，SW1 复位。", 40, 424)
    b.T("3. BOOT_N(IO0)：R2 10k 上拉，SW2 按下进下载。", 40, 400)
    b.T("4. USER_BTN(IO21)：R3 上拉，SW3 按下为低。", 40, 376)
    b.T("5. 跨页信号用网络标签：线圈驱动 03 页、霍尔 04 页。", 40, 352)
    b.T("6. LED_MCU 经 R4 330R 驱动灯环 DIN；PPS_SYNC 接红外管。", 40, 328)


# =====================================================================
# PAGE 2 - 03 线圈驱动（X / Y 两个对称通道）
# =====================================================================
CH2 = [
    dict(ux=360, uy=600, axis="X", U="U2", C9="C9", C11="C11", C13="C13", C15="C15",
         R7="R7", R9="R9", R14="R14", J2="J2"),
    dict(ux=840, uy=600, axis="Y", U="U3", C9="C10", C11="C12", C13="C14", C15="C16",
         R7="R8", R9="R10", R14="R15", J2="J3"),
]


def place_p2(b):
    for c in CH2:
        ux, uy = c["ux"], c["uy"]
        b.put(c["U"], ux, uy, 0)
        b.put(c["C9"], ux + 105, uy + 10, 90)      # charge-pump flying cap (pin1 bottom)
        b.put(c["C11"], ux + 90, uy - 60, 270)     # VCP reservoir (pin1 top, pin2 bottom on VM rail)
        b.put(c["C13"], ux + 120, uy - 100, 270)   # VM bulk 10uF (C15850 symbol: rot270 -> pin1 top at uy-80)
        b.put(c["C15"], ux + 155, uy - 100, 270)   # VM 100nF (35 units right of C13 so the designators clear)
        b.put(c["R7"], ux - 90, uy - 70, 270)      # IPROPI 300R -> GND (top pin at uy-50)
        b.put(c["R9"], ux - 140, uy - 70, 270)     # nFAULT 10k pull-up
        b.put(c["R14"], ux - 180, uy - 70, 270)    # nSLEEP 10k pull-down
        b.put(c["J2"], ux + 20, uy - 140, 180)     # coil terminal


def wire_p2(b):
    for c in CH2:
        ux, uy = c["ux"], c["uy"]
        ax = c["axis"]
        U, C9, C11, C13, C15 = c["U"], c["C9"], c["C11"], c["C13"], c["C15"]
        R7, R9, R14, J2 = c["R7"], c["R9"], c["R14"], c["J2"]
        n = lambda s: f"{ax}_{s}"
        U30 = lambda k: b.P(U, str(k))

        b.R(ux - 218, 436, 410, 258)
        b.T(f"{ax} 轴 H 桥 · DRV8876（PH/EN 模式 · 3.5A）", ux - 210, 700)

        # ---- left control pins: staircase fan-out to a clean label column ----
        # Riser x steps left 10 per row (300/290/280/270); the label column sits
        # at ux-135 (=225) so the right-extending label text (~40 units) ends
        # before the innermost riser and never crosses a wire.
        for i, nm in enumerate(("PWM", "DIR", "nSLEEP", "nFAULT")):
            px, py = ux - 55, uy + 35 - 10 * i      # pin x=305, y 635/625/615/605
            ty = uy + 80 - 25 * i                    # rows 680/655/630/605
            tx = ux - 60 - 10 * i                    # risers 300/290/280/270
            ex = ux - 135                            # label column 225
            b.W((px, py), (tx, py), (tx, ty), (ex, ty), net=n(nm))
            b.L(n(nm), ex, ty)
        # pin5 VREF -> +3V3: drop at x=240 (left of the IPROPI drop at 255), flag hangs down
        b.W((ux - 55, uy - 5), (ux - 120, uy - 5), (ux - 120, uy - 25), net="+3V3")
        b.PW("+3V3", ux - 120, uy - 25, 180)
        # pin6 IPROPI -> R7.1 (top), R7.2 -> GND
        r7t = b.P(R7, "1")
        b.W((ux - 55, uy - 15), (ux - 105, uy - 15), (ux - 105, r7t[1]), r7t, net=n("IPROPI"))
        b.L(n("IPROPI"), ux - 100, uy - 15)
        b.W(b.P(R7, "2"), (b.P(R7, "2")[0], b.P(R7, "2")[1] - 15), net="GND")
        b.G(b.P(R7, "2")[0], b.P(R7, "2")[1] - 15, 0)
        # pin7 IMODE -> GND
        b.W((ux - 55, uy - 25), (ux - 70, uy - 25), (ux - 70, uy - 45), net="GND")
        b.G(ux - 70, uy - 45, 0)
        # pin8 OUT1 -> J2.1 (COIL_A)
        b.W((ux - 55, uy - 35), (ux - 55, uy - 145), b.P(J2, "1"), net=n("COIL_A"))
        b.L(n("COIL_A"), ux - 28, uy - 145)

        # ---- right side ----
        # pin16 PMODE + pin15 GND: tie at the pin tips, flag above
        b.W((ux + 55, uy + 25), (ux + 55, uy + 35), (ux + 55, uy + 50), net="GND")
        b.G(ux + 55, uy + 50, 180)
        # pin13 CPH -> C9.1 (bottom)
        c9a, c9b = b.P(C9, "1"), b.P(C9, "2")
        b.W((ux + 55, uy + 5), (c9a[0], uy + 5), c9a, net=n("CPH"))
        b.L(n("CPH"), ux + 63, uy + 5)
        # pin14 CPL -> C9.2 (top)
        b.W((ux + 55, uy + 15), (c9b[0] - 10, uy + 15), (c9b[0] - 10, c9b[1]), c9b, net=n("CPL"))
        b.L(n("CPL"), ux + 63, uy + 15)
        # pin12 VCP -> C11.1 (top); C11.2 -> VM rail
        b.W((ux + 55, uy - 5), (b.P(C11, "1")[0], uy - 5), b.P(C11, "1"), net=n("VCP"))
        b.L(n("VCP"), ux + 63, uy - 5)
        # pin11 VM -> VM rail (y = uy-80); C11.2, C13.1, C15.1 hang on it; +12V flag at right end
        vm_y = uy - 80
        b.W((ux + 55, uy - 15), (ux + 72, uy - 15), (ux + 72, vm_y),
            b.P(C11, "2"), b.P(C13, "1"), b.P(C15, "1"), (ux + 170, vm_y), (ux + 170, vm_y + 16), net="+12V")
        b.PW("+12V", ux + 170, vm_y + 16, 0)
        for d in (C13, C15):
            a, p2 = b.P(d, "1"), b.P(d, "2")
            b.W(p2, (p2[0], p2[1] - 16), net="GND")
            b.G(p2[0], p2[1] - 16, 0)
        # pin9 PGND -> GND flag tucked left of the OUT2/COIL_B lane (clear of its label)
        b.W((ux + 55, uy - 35), (ux + 55, uy - 45), (ux + 45, uy - 45), (ux + 45, uy - 60), net="GND")
        b.G(ux + 45, uy - 60, 0)
        # pin10 OUT2 -> J2.2 (COIL_B): lane right of PGND flag, along y = uy-135
        b.W((ux + 55, uy - 25), (ux + 65, uy - 25), (ux + 65, uy - 135), b.P(J2, "2"), net=n("COIL_B"))
        b.L(n("COIL_B"), ux + 65, uy - 90)
        # pin17 EP (exposed pad) -> GND above
        b.W((ux, uy + 65), (ux, uy + 78), net="GND")
        b.G(ux, uy + 78, 180)

        # ---- bias / sense resistors ----
        # R7 = IPROPI -> GND (done above with pin6)
        # R14: top = nSLEEP, bottom = GND
        r14a, r14b = b.P(R14, "1"), b.P(R14, "2")
        b.W(r14a, (r14a[0], r14a[1] + 20), net=n("nSLEEP"))
        b.L(n("nSLEEP"), r14a[0], r14a[1] + 20)
        b.W(r14b, (r14b[0], r14b[1] - 15), net="GND")
        b.G(r14b[0], r14b[1] - 15, 0)
        # R9: top = +3V3, bottom = nFAULT
        r9a, r9b = b.P(R9, "1"), b.P(R9, "2")
        b.W(r9a, (r9a[0], r9a[1] + 15), net="+3V3")
        b.PW("+3V3", r9a[0], r9a[1] + 15, 0)
        b.W(r9b, (r9b[0], r9b[1] - 20), net=n("nFAULT"))
        b.L(n("nFAULT"), r9b[0], r9b[1] - 20)

    # ---- page notes ----
    b.T("设计说明", 100, 408)
    b.T("1. 每个 H 桥一路：DRV8876（PH/EN，PMODE 接地），R_IPROPI=300R → I_TRIP≈2.4A。", 100, 384)
    b.T("2. C9 22nF 为电荷泵飞跨电容；C11 1uF 为 VCP 储能（返回 VM）；C13/C15 为 VM 去耦。", 100, 360)
    b.T("3. R9 10k 上拉 nFAULT；R14 10k 下拉 nSLEEP（上电默认休眠，MCU 拉高使能）。", 100, 336)
    b.T("4. PWM/DIR/nSLEEP/nFAULT/IPROPI 以网络标签连到 02 页；线圈端子 J2 / J3 直连。", 100, 312)


# =====================================================================
# PAGE 3 - 04 霍尔传感（X / Y / Z 三个对称通道）
# =====================================================================
CH3 = [
    dict(ux=300, axis="X", U="U4", C="C17", R="R11", CF="C20"),
    dict(ux=620, axis="Y", U="U5", C="C18", R="R12", CF="C21"),
    dict(ux=940, axis="Z", U="U6", C="C19", R="R13", CF="C22"),
]


def place_p3(b):
    for c in CH3:
        ux = c["ux"]
        b.put(c["U"], ux, 600, 0)
        b.put(c["C"], ux - 50, 655, 90)       # 100nF VCC decoupling (pin1 bottom = VCC, pin2 top = GND)
        b.put(c["R"], ux - 95, 600, 180)      # 100R series (pin1 right = HALL_x_S, pin2 left = HALL_x)
        b.put(c["CF"], ux - 155, 585, 270)    # 10nF filter (0402, pin1 top = HALL_x, pin2 bottom = GND)


def wire_p3(b):
    for c in CH3:
        ux = c["ux"]
        ax = c["axis"]
        U, C, R, CF = c["U"], c["C"], c["R"], c["CF"]
        u = lambda k: b.P(U, str(k))

        b.R(ux - 232, 520, 284, 190)
        b.T(f"通道 {ax} · DRV5055Z3 + RC 滤波", ux - 224, 716)

        # VCC: one polyline U.1 -> left corner (+3V3 flag) -> up -> C.1
        cc1 = b.P(C, "1")
        fx = cc1[0] - 40
        b.W(u(1), (fx, u(1)[1]), (fx, cc1[1]), cc1, net="+3V3")
        b.PW("+3V3", fx, cc1[1], 0)
        # C.2 (top) -> GND flag above
        b.W(b.P(C, "2"), (ux - 50, 686), net="GND")
        b.G(ux - 50, 686, 180)
        # U GND (pin3) -> GND
        b.W(u(3), (ux - 32, u(3)[1]), (ux - 32, u(3)[1] - 16), net="GND")
        b.G(ux - 32, u(3)[1] - 16, 0)
        # OUT (pin2) -> R.1 (HALL_x_S)
        b.W(u(2), b.P(R, "1"), net=f"HALL_{ax}_S")
        b.L(f"HALL_{ax}_S", ux - 58, 600)
        # R.2 -> filter node (CF.1) -> label HALL_x
        b.W(b.P(R, "2"), b.P(CF, "1"), (ux - 192, 600), net=f"HALL_{ax}")
        b.L(f"HALL_{ax}", ux - 192, 600)
        # CF.2 -> GND
        p = b.P(CF, "2")
        b.W(p, (p[0], 540), net="GND")
        b.G(p[0], 540, 0)    # ---- page notes ----
    b.T("设计说明", 100, 486)
    b.T("1. 三路 DRV5055Z3（3.3V 供电）分别测 X / Y / Z 磁场，输出各经 100R + 10nF 低通进 MCU ADC。", 100, 462)
    b.T("2. 100R / 10nF 截止频率约 160kHz，用于抑制 2kHz PWM 与开关噪声。", 100, 438)
    b.T("3. HALL_x 网络标签与 02 页 MCU 的 ADC 引脚对应；HALL_x_S 为传感器原始输出。", 100, 414)


# =====================================================================
PAGES = [
    (place_p0, wire_p0),
    (place_p1, wire_p1),
    (place_p2, wire_p2),
    (place_p3, wire_p3),
]

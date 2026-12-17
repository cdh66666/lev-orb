# -*- coding: utf-8 -*-
"""lev-orb 整机 3D 建模图后处理（Pillow，无 numpy 依赖）。
输入：hardware/build/3d/renders/*.png（workflow/build_3d_scene.py 的 Blender Cycles 原始渲染，1200×1500）
输出：
  hardware/build/3d/post/<shot>.png   辉光 + 底部中文标注条（成品图，README 图库用）
  hardware/build/3d/lev-orb-3d_overview.png  9 宫格总览（含标题 / 关键尺寸 / 每图说明）
另：把若干成品另存为 JPEG 缩略图到 docs/images/3d_*.jpg（减小 README 流量，原 PNG 保留）。
用法：python workflow/postfx_3d.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
REN = ROOT / "hardware" / "build" / "3d" / "renders"
POST = ROOT / "hardware" / "build" / "3d" / "post"
OVER = ROOT / "hardware" / "build" / "3d" / "lev-orb-3d_overview.png"
DOCIMG = ROOT / "docs" / "images"

FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_R = "C:/Windows/Fonts/msyh.ttc"

BG = (9, 12, 20)
CARD = (16, 21, 34)
LINE = (44, 58, 86)
TITLE = (255, 214, 74)
TEXT = (232, 238, 250)
SUB = (150, 168, 198)
ACCENT = (92, 170, 255)

# (文件, 顺序标题, 说明)
SHOTS = [
    ("full_hero", "整机主视图 · 磁悬浮 + 自转 POV 光轨球",
     "底座 Ø120×47 + 亚克力空心球 Ø110，气隙 35mm；球内 3 层球壳光轨（96 LED × 128 切片）形成地球"),
    ("full_night", "整机夜景 · 仅球体与灯环发光",
     "环境光关闭：球内 POV 光轨（金=陆地 / 蓝=海洋）与底座 16 位灯环自发光；总高 192mm"),
    ("full_front", "整机正视 · 正交比例",
     "底座高 47 : 气隙 35 : 球 Ø110；J4 USB-C 东侧、3 按键按下不压盖；球内可见立轴与三层球壳"),
    ("base_assembled", "底座总成 · 顶盖闭合",
     "铝壳 Ø120 + 顶盖（铝环 / 磨砂扩散环 / 烟色窗）；16 位 WS2812 灯环 @R52.4；3 个按键针孔"),
    ("base_open", "底座总成 · 开盖见真实 PCB",
     "导入当前 Ø100 PCB 真实 3D（lev-orb-base.obj.zip，64 器件 3D 模型）；J1 西 / J4 东 / J3 北 / J2 南"),
    ("base_coils", "底座内部 · 4 线圈 + 环磁（隐去 PCB 与顶盖）",
     "4×Ø32 线圈 @(±34,0)/(0,±34) 接 X/Y 驱动；上置 Ø100/Ø60 环磁（N52 排斥式悬浮）z=17.2–27.2"),
    ("base_exploded", "底座爆炸图（自下而上）",
     "铝壳+4 线圈 → 环磁 → 真实 PCB（蓝阻焊）→ 16 位 LED 环 → 顶盖；对应 PCB 安全间距与净高约束"),
    ("orb_detail", "悬浮球转子 · 双叶片 POV 盘",
     "Ø50 转子 PCB（ESP32-C3 + LiPo 400mAh + TP4056 + MT3608）+ 6 条半圆弧 ×16 = 96 颗 LED + Ø4 立轴"),
    ("orb_exploded", "悬浮球爆炸图（自上而下）",
     "亚克力球壳 Ø110（磨砂示意外壳）→ 双叶片 96 LED 转子 → 磁轭/环磁/立轴/枢轴（磁悬浮悬浮端）"),
]


def font(path, size):
    return ImageFont.truetype(path, size)


def enhance(img, thresh=155, r1=22, r2=5, s1=0.55, s2=0.40):
    """辉光：提取高亮像素 → 两级高斯模糊 → 滤色叠加（低阈值扣掉背景/地板）。"""
    g = img.convert("L")
    lut = [0] * 256
    den = float(255 - thresh)
    for v in range(256):
        if v <= thresh:
            lut[v] = 0
        else:
            x = (v - thresh) / den
            lut[v] = int(255 * (x ** 1.5))
    m = g.point(lut)
    bright = ImageChops.multiply(img, Image.merge("RGB", (m, m, m)))
    b1 = ImageEnhance.Brightness(bright.filter(ImageFilter.GaussianBlur(r1))).enhance(s1)
    b2 = ImageEnhance.Brightness(bright.filter(ImageFilter.GaussianBlur(r2))).enhance(s2)
    out = ImageChops.add(img, b1)
    out = ImageChops.add(out, b2)
    return out


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=f) > maxw and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def with_caption(img, title, desc):
    W = img.width
    f_t, f_d, f_s = font(FONT_B, 31), font(FONT_R, 19), font(FONT_R, 15)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = wrap(probe, desc, f_d, W - 96)
    bar_h = 22 + 38 + 8 + len(lines) * 27 + 18
    H = img.height + bar_h
    im = Image.new("RGB", (W, H), BG)
    im.paste(img, (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, img.height, W - 1, H - 1], fill=BG)
    d.line([(0, img.height), (W, img.height)], fill=LINE, width=2)
    d.rectangle([40, img.height + 24, 46, img.height + 24 + 36], fill=TITLE)
    d.text((60, img.height + 18), title, font=f_t, fill=TEXT)
    d.text((W - 44 - d.textlength("lev-orb · 真实 3D 建模渲染", font=f_s), img.height + 28),
           "lev-orb · 真实 3D 建模渲染", font=f_s, fill=SUB)
    y = img.height + 62
    for ln in lines:
        d.text((60, y), ln, font=f_d, fill=SUB)
        y += 27
    return im


def main():
    POST.mkdir(parents=True, exist_ok=True)
    DOCIMG.mkdir(parents=True, exist_ok=True)
    tiles = []
    for fn, title, desc in SHOTS:
        p = REN / (fn + ".png")
        if not p.exists():
            raise SystemExit("missing render: " + str(p))
        raw = Image.open(p).convert("RGB")
        enh = enhance(raw)
        tile = with_caption(enh, title, desc)
        tile.save(POST / (fn + ".png"), optimize=True)
        # 缩略 JPEG 进 docs/images（README / 文档引用）
        small = tile.resize((900, round(tile.height * 900 / tile.width)), Image.LANCZOS)
        small.save(DOCIMG / ("3d_" + fn + ".jpg"), quality=88, optimize=True)
        tiles.append((enh, title, desc))
        print("POST", fn, tile.size)

    # ---------------- 总览 9 宫格 ----------------
    W = 1800
    PAD, GAP = 44, 26
    colw = (W - 2 * PAD - 2 * GAP) // 3
    img_h = round(1500 * colw / 1200)
    f_h1, f_h2 = font(FONT_B, 44), font(FONT_R, 21)
    f_tt, f_dd, f_tag, f_foot = font(FONT_B, 23), font(FONT_R, 15), font(FONT_R, 15), font(FONT_R, 15)
    header_h = 148
    cap_h = 118
    rows = 3
    H = header_h + rows * (img_h + cap_h + GAP) + 54
    ov = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(ov)
    d.text((PAD, 30), "lev-orb 浮光球 · 整机 3D 建模与装配总览", font=f_h1, fill=TITLE)
    d.text((PAD, 92), "底座 Ø120×47（真实 Ø100 PCB 3D 导入）+ 悬浮球 Ø110（气隙 35）· 96 LED 双叶片 POV 转子 · 9 张 Cycles 渲染 · 2026-12-17 第 9 轮",
           font=f_h2, fill=SUB)
    d.line([(PAD, header_h - 12), (W - PAD, header_h - 12)], fill=LINE, width=2)
    for i, (enh, title, desc) in enumerate(tiles):
        r, c = divmod(i, 3)
        x = PAD + c * (colw + GAP)
        y = header_h + r * (img_h + cap_h + GAP)
        th = enh.resize((colw, img_h), Image.LANCZOS)
        ov.paste(th, (x, y))
        d.rectangle([x - 1, y - 1, x + colw, y + img_h], outline=LINE)
        d.text((x + 2, y + img_h + 8), title, font=f_tt, fill=TEXT)
        y2 = y + img_h + 38
        for ln in wrap(d, desc, f_dd, colw - 6)[:3]:
            d.text((x + 2, y2), ln, font=f_dd, fill=SUB)
            y2 += 22
    d.text((PAD, H - 40), "生成：python workflow/build_3d_scene.py（Blender 5.1 Cycles / RTX 4060）→ python workflow/postfx_3d.py    ·    尺寸来源 hardware/spec/lev-orb-mech.json    ·    说明 docs/08-3D装配与采购清单.md",
           font=f_foot, fill=SUB)
    ov.save(OVER, optimize=True)
    ov.convert("RGB").resize((1200, round(H * 1200 / W)), Image.LANCZOS).save(DOCIMG / "3d_overview.jpg", quality=88, optimize=True)
    print("OVERVIEW", OVER, ov.size)


if __name__ == "__main__":
    main()

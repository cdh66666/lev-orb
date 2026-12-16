# -*- coding: utf-8 -*-
"""lev-orb 底座板：把 mm 规格 (hardware/spec/lev-orb-base-pcb.json) 转成编辑器用的 mil 布局计划 (hardware/build/pcb_plan.json)。

用法: python workflow/pcb_layout.py [--check]
  --check  只做本地几何校验（板内、碰撞、安装孔、禁布区），不写文件
输出: hardware/build/pcb_plan.json（mil，y 向上，板中心为原点）
"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = 39.3701  # 1 mm = 39.3701 mil
MIL = 0.0254


def r2(v):
    return round(v, 2)


def circle_points_mil(cx, cy, radius_mm, segs=128):
    """闭合多边形点列 [x0,y0,'L',x1,y1,'L',...,x0,y0]（mil）。"""
    r = radius_mm * K
    pts = [r2(cx * K + r), r2(cy * K)]
    for i in range(1, segs + 1):
        a = 2 * math.pi * i / segs
        pts += ['L', r2(cx * K + r * math.cos(a)), r2(cy * K + r * math.sin(a))]
    return pts


def rect_points_mil(x0, y0, x1, y1):
    return [r2(x0 * K), r2(y0 * K), 'L', r2(x1 * K), r2(y0 * K), 'L',
            r2(x1 * K), r2(y1 * K), 'L', r2(x0 * K), r2(y1 * K), 'L', r2(x0 * K), r2(y0 * K)]


def rot_bbox(des, geom, rot):
    """fullBBox in mm rotated CCW by rot degrees about the footprint origin."""
    b = geom['fullBBox']
    pts = [(b['minX'] * MIL, b['minY'] * MIL), (b['maxX'] * MIL, b['minY'] * MIL),
           (b['minX'] * MIL, b['maxY'] * MIL), (b['maxX'] * MIL, b['maxY'] * MIL)]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    xs = [x * c - y * s for x, y in pts]
    ys = [x * s + y * c for x, y in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def overlaps(a, b, gap=0.05):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def main():
    spec = json.load(open(os.path.join(ROOT, 'hardware/spec/lev-orb-base-pcb.json'), encoding='utf-8'))
    geom_path = os.path.join(ROOT, 'hardware/build/pcb_geom_mil.json')
    if not os.path.exists(geom_path):
        # fall back to tmp snapshot if present
        geom_path = os.path.join(os.path.dirname(ROOT), 'tmp/pcb_geom_out.json')
    raw = json.load(open(geom_path, encoding='utf-8'))
    if 'value' in raw:
        raw = raw['value']
    # normalize to {des: {fullBBox(mil), bodyBBox(mil)}}
    G = {}
    for des, v in raw.items():
        g = v.get('geom', v)
        G[des] = {'fullBBox': g['fullBBox'], 'bodyBBox': g.get('bodyBBox', g['fullBBox']), 'fp': v.get('fp', '')}

    board = spec['board']
    R = board['radius_mm']
    segs = board.get('outline_segments', 128)
    outline = circle_points_mil(board['center_mm'][0], board['center_mm'][1], R, segs)

    placements = {}
    boxes = {}
    errors = []
    for des, p in spec['placements'].items():
        placements[des] = {'x': r2(p['x_mm'] * K), 'y': r2(p['y_mm'] * K), 'rot': p['rot']}
        if des not in G:
            errors.append('no geometry for ' + des)
            continue
        bb = rot_bbox(des, G[des], p['rot'])
        boxes[des] = (p['x_mm'] + bb[0], p['y_mm'] + bb[1], p['x_mm'] + bb[2], p['y_mm'] + bb[3])

    # --- local checks (mm) ---
    des_list = sorted(boxes)
    for i, a in enumerate(des_list):
        ax = boxes[a]
        # inside circular board (with 1.5mm edge margin)
        margin = 0.15 if a in ('J1', 'J2', 'J3', 'J4', 'J5', 'J6') else (0.25 if a == 'U1' else 1.0)  # edge connectors / antenna module sit close to the outline
        for cx in (ax[0], ax[2]):
            for cy in (ax[1], ax[3]):
                if math.hypot(cx, cy) > R - margin:
                    errors.append('outside board margin: %s corner (%.1f,%.1f) r=%.1f' % (a, cx, cy, math.hypot(cx, cy)))
        for b in des_list[i + 1:]:
            if overlaps(ax, boxes[b]):
                errors.append('collision: %s <-> %s' % (a, b))
        # mounting holes
        for h in spec['mounting_holes']:
            hb = (h['x_mm'] - h['pad_mm'] / 2 - 0.5, h['y_mm'] - h['pad_mm'] / 2 - 0.5,
                  h['x_mm'] + h['pad_mm'] / 2 + 0.5, h['y_mm'] + h['pad_mm'] / 2 + 0.5)
            if overlaps(ax, hb, 0):
                errors.append('collision with hole %s: %s' % (h['id'], a))

    # keepouts: components must not intrude (note fullBBox of U1 includes antenna area intentionally)
    for k in spec['keepouts']:
        kr = k['rect_mm']
        for d in des_list:
            ax = boxes[d]
            if overlaps(ax, tuple(kr), -0.05):
                if d == 'U1':
                    continue  # U1 antenna sits above the keepout; copper pour/tracks blocked there
                errors.append('keepout %s intruded by %s' % (k['name'], d))

    # text labels vs components / holes / each other (approx glyph box: 0.60*size per char, 1.0*size tall)
    def text_box(t):
        w = 0.60 * t['size_mil'] * len(t['text']) * MIL
        h = t['size_mil'] * MIL
        x0, y0 = t['x_mm'], t['y_mm']
        if t.get('align', 3) == 3:   # LEFT_BOTTOM
            return (x0, y0, x0 + w, y0 + h)
        return (x0 - w / 2, y0 - h / 2, x0 + w / 2, y0 + h / 2)

    tboxes = [(t['text'], text_box(t)) for t in spec['texts']]
    for i, (tn, tb) in enumerate(tboxes):
        for d in des_list:
            if overlaps(tb, boxes[d], 0.05):
                errors.append('text overlap: %r <-> %s' % (tn, d))
        for h in spec['mounting_holes']:
            hb = (h['x_mm'] - h['hole_mm'] / 2, h['y_mm'] - h['hole_mm'] / 2,
                  h['x_mm'] + h['hole_mm'] / 2, h['y_mm'] + h['hole_mm'] / 2)
            if overlaps(tb, hb, 0.3):
                errors.append('text vs hole: %r <-> %s' % (tn, h['id']))
        for ox, ob in tboxes[i + 1:]:
            if overlaps(tb, ob, 0.4):
                errors.append('text-vs-text: %r <-> %r' % (tn, ox))
        for cx in (tb[0], tb[2]):
            for cy in (tb[1], tb[3]):
                if math.hypot(cx, cy) > R - 0.8:
                    errors.append('text outside: %r corner (%.1f,%.1f) r=%.1f' % (tn, cx, cy, math.hypot(cx, cy)))

    # --- build plan (mil) ---
    holes = []
    for h in spec['mounting_holes']:
        holes.append({'padNumber': h['id'], 'x': r2(h['x_mm'] * K), 'y': r2(h['y_mm'] * K),
                      'pad': r2(h['pad_mm'] * K), 'hole': r2(h['hole_mm'] * K) * 1.0,
                      'plated': bool(h['plated'])})
    keepouts = []
    for k in spec['keepouts']:
        x0, y0, x1, y1 = k['rect_mm']
        keepouts.append({'name': k['name'], 'layer': k['layer'], 'rules': k['rules'],
                         'points': rect_points_mil(x0, y0, x1, y1)})
    texts = []
    for t in spec['texts']:
        texts.append({'text': t['text'], 'x': r2(t['x_mm'] * K), 'y': r2(t['y_mm'] * K),
                      'fontSize': t['size_mil'], 'lineWidth': t['line_mil'], 'layer': t['layer'],
                      'align': t['align'], 'rotation': t.get('rot', 0)})

    plan = {
        'project': spec['project'],
        'units': 'mil',
        'pcbUuid': spec['pcbUuid'],
        'outline': {'layer': 11, 'lineWidth': board.get('outline_width_mil', 10), 'segments': segs,
                    'radius_mil': r2(R * K), 'points': outline},
        'holes': holes,
        'holePrefix': 'MH',
        'keepouts': keepouts,
        'keepoutPrefix': 'ANT_KEEPOUT',
        'texts': texts,
        'placements': placements,
        'meta': {'radius_mm': R, 'thickness_mm': board['thickness_mm'], 'layers': board['layers'],
                 'n_components': len(placements), 'n_texts': len(texts)},
    }
    out_path = os.path.join(ROOT, 'hardware/build/pcb_plan.json')
    if '--check' not in sys.argv:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        json.dump(plan, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'ok': not errors, 'errors': errors, 'n_components': len(placements),
                      'n_texts': len(texts), 'outline_points': len(outline) // 3 + 1,
                      'written': None if '--check' in sys.argv else out_path}, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())

# -*- coding: utf-8 -*-
"""lev-orb 底座板：把 mm 规格 (hardware/spec/lev-orb-base-pcb.json) 转成编辑器用的 mil 布局计划
(hardware/build/pcb_plan.json)，并做本地几何 + 机械装配校验。

用法: python workflow/pcb_layout.py [--check]
  --check  只做本地校验（板内、碰撞、安装孔紧固件禁布、大件返修间距、接口贴边、禁布区、丝印），不写文件
输出: hardware/build/pcb_plan.json（mil，y 向上，板中心为原点）

机械装配规则（来自 spec.mechanical）：
  * 安装孔 3.5 mm 紧固件禁布（M3 螺钉头/铜柱不得压到任何器件，按旋转后外框精确多边形计距）
  * 大件（最长边 > 5 mm）之间本体间隙 >= 0.8 mm（返修/焊接可达）
  * 板边接口（J1 电源座、J4 USB-C）端口面 recess 范围：-0.3 mm（可略外探）~ 上限（≤0.9/0.6 mm）
  * 按键 SW3/SW2/SW1 同 y 直线、7.4 mm 等间距（面板开孔对齐）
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


def rot_poly(box, rot, cx=0.0, cy=0.0):
    """fullBBox/bodyBBox (mil) -> 4 个旋转后的角点（mm，可平移到 cx,cy）。"""
    pts = [(box['minX'] * MIL, box['minY'] * MIL), (box['maxX'] * MIL, box['minY'] * MIL),
           (box['maxX'] * MIL, box['maxY'] * MIL), (box['minX'] * MIL, box['maxY'] * MIL)]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(x * c - y * s + cx, x * s + y * c + cy) for x, y in pts]


def poly_aabb(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


def sat_overlap(a, b):
    """两个凸多边形是否重叠（分离轴定理，严格相交/接触视为重叠）。"""
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            nx, ny = y2 - y1, -(x2 - x1)
            L = math.hypot(nx, ny)
            if L == 0:
                continue
            nx /= L
            ny /= L
            pa = [x * nx + y * ny for x, y in a]
            pb = [x * nx + y * ny for x, y in b]
            if max(pa) <= min(pb) + 1e-9 or max(pb) <= min(pa) + 1e-9:
                return False
    return True


def _pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def pt_poly_dist(px, py, poly):
    if len(poly) == 4:
        # point-in-convex-polygon
        inside = True
        for i in range(4):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % 4]
            if (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1) < -1e-9:
                inside = False
                break
        if inside:
            return 0.0
    elif len(poly) == 4:
        pass
    return min(_pt_seg(px, py, poly[i][0], poly[i][1], poly[(i + 1) % len(poly)][0], poly[(i + 1) % len(poly)][1])
               for i in range(len(poly)))


def poly_gap(a, b):
    if sat_overlap(a, b):
        return 0.0
    d = 1e9
    for p in a:
        d = min(d, pt_poly_dist(p[0], p[1], b))
    for p in b:
        d = min(d, pt_poly_dist(p[0], p[1], a))
    return d


def overlaps(a, b, gap=0.05):
    """AABB (x0,y0,x1,y1) 重叠（用于丝印文字等轴对齐小矩形）。"""
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def main():
    spec = json.load(open(os.path.join(ROOT, 'hardware/spec/lev-orb-base-pcb.json'), encoding='utf-8'))
    geom_path = os.path.join(ROOT, 'hardware/build/pcb_geom_mil.json')
    if not os.path.exists(geom_path):
        geom_path = os.path.join(os.path.dirname(ROOT), 'tmp/pcb_geom_out.json')
    raw = json.load(open(geom_path, encoding='utf-8'))
    if 'value' in raw:
        raw = raw['value']
    G = {}
    for des, v in raw.items():
        g = v.get('geom', v)
        G[des] = {'fullBBox': g['fullBBox'], 'bodyBBox': g.get('bodyBBox', g['fullBBox']), 'fp': v.get('fp', '')}

    board = spec['board']
    R = board['radius_mm']
    segs = board.get('outline_segments', 128)
    outline = circle_points_mil(board['center_mm'][0], board['center_mm'][1], R, segs)
    mech = spec.get('mechanical', {})
    hole_r = float(mech.get('mount_fastener_keepout_mm', 3.5))
    min_big_gap = float(mech.get('min_big_part_gap_mm', 0.8))
    big_size = float(mech.get('big_part_min_size_mm', 5.0))

    placements = {}
    boxes = {}
    polys_full = {}
    polys_body = {}
    errors = []
    for des, p in spec['placements'].items():
        placements[des] = {'x': r2(p['x_mm'] * K), 'y': r2(p['y_mm'] * K), 'rot': p['rot']}
        if des not in G:
            errors.append('no geometry for ' + des)
            continue
        pf = rot_poly(G[des]['fullBBox'], p['rot'], p['x_mm'], p['y_mm'])
        pb = rot_poly(G[des]['bodyBBox'], p['rot'], p['x_mm'], p['y_mm'])
        polys_full[des] = pf
        polys_body[des] = pb
        boxes[des] = poly_aabb(pf)
    des_list = sorted(boxes)

    # --- local checks (mm) ---
    for a in des_list:
        ax = boxes[a]
        # inside circular board: exact rotated corners
        margin = 0.15 if a in ('J1', 'J2', 'J3', 'J4', 'J5', 'J6') else (0.25 if a == 'U1' else 1.0)
        for cx, cy in polys_full[a]:
            if math.hypot(cx, cy) > R - margin:
                errors.append('outside board margin: %s corner (%.1f,%.1f) r=%.2f lim=%.2f' %
                              (a, cx, cy, math.hypot(cx, cy), R - margin))
        for b in des_list:
            if a >= b:
                continue
            if sat_overlap(polys_full[a], polys_full[b]):
                errors.append('collision: %s <-> %s' % (a, b))

    # 安装孔 3.5mm 紧固件禁布（按旋转后外框精确多边形到孔心距离）
    for h in spec['mounting_holes']:
        for d in des_list:
            dist = pt_poly_dist(h['x_mm'], h['y_mm'], polys_full[d])
            if dist < hole_r:
                errors.append('hole fastener keepout %s <-> %s gap=%.2f (<%.1f)' % (h['id'], d, dist, hole_r))

    # 大件返修间距
    bigs = [d for d in des_list
            if max(boxes[d][2] - boxes[d][0], boxes[d][3] - boxes[d][1]) > big_size]
    for i, a in enumerate(bigs):
        for b in bigs[i + 1:]:
            g = poly_gap(polys_body[a], polys_body[b])
            if g < min_big_gap:
                errors.append('big part gap %s <-> %s = %.2f mm (<%.1f)' % (a, b, g, min_big_gap))

    # 板边接口贴边程度（端口面 recess）
    edge_report = {}
    for itf in mech.get('edge_interfaces', []):
        ref = itf['ref']
        if ref not in spec['placements']:
            continue
        p = spec['placements'][ref]
        ang = math.radians(itf['outward_deg'])
        nx, ny = math.cos(ang), math.sin(ang)
        dot = p['x_mm'] * nx + p['y_mm'] * ny
        rad = p['x_mm'] ** 2 + p['y_mm'] ** 2
        disc = dot * dot + R * R - rad
        if disc < 0:
            errors.append('edge interface %s ray misses board' % ref)
            continue
        t = -dot + math.sqrt(disc)
        recess = t - itf['face_offset_mm']
        edge_report[ref] = round(recess, 2)
        if recess < itf.get('min_recess_mm', -0.3) - 1e-6 or recess > itf.get('max_recess_mm', 0.8) + 1e-6:
            errors.append('edge interface %s recess %.2f mm out of [%.1f, %.1f]' %
                          (ref, recess, itf.get('min_recess_mm', -0.3), itf.get('max_recess_mm', 0.8)))

    # 按键直线/等间距（面板开孔）
    btn = mech.get('buttons')
    btn_report = {}
    if btn:
        xs = btn.get('x_mm', [])
        refs = btn.get('refs', [])
        for ref, x in zip(refs, xs):
            p = spec['placements'].get(ref)
            if not p:
                errors.append('button %s missing' % ref)
                continue
            if abs(p['x_mm'] - x) > 0.05 or abs(p['y_mm'] - btn.get('y_mm', 0)) > 0.05:
                errors.append('button %s not on panel row: (%.2f,%.2f)' % (ref, p['x_mm'], p['y_mm']))
            if abs(p['rot']) % 180 != 0:
                errors.append('button %s must be rot 0/180 for panel plunger' % ref)
            btn_report[ref] = (p['x_mm'], p['y_mm'])
        if len(xs) > 1:
            pitches = [round(xs[i + 1] - xs[i], 2) for i in range(len(xs) - 1)]
            if any(abs(pp - btn.get('pitch_mm', 7.4)) > 0.05 for pp in pitches):
                errors.append('button pitch %s != %.1f' % (pitches, btn.get('pitch_mm', 7.4)))

    # 正交朝向 + 成行成列（规整布局契约）
    for des, p in spec['placements'].items():
        if int(p['rot']) % 90 != 0:
            errors.append('rot not orthogonal: %s rot=%s' % (des, p['rot']))
    rows_report = []
    for row in mech.get('rows', []):
        refs = row.get('refs', [])
        axis, coord, rot = row.get('axis'), float(row.get('coord_mm', 0)), row.get('rot')
        pts = []
        for ref in refs:
            p = spec['placements'].get(ref)
            if not p:
                errors.append('row %s missing %s' % (row.get('name'), ref))
                continue
            if abs(p['rot'] - rot) > 1e-6:
                errors.append('row %s: %s rot=%s != %s' % (row.get('name'), ref, p['rot'], rot))
            if axis == 'y':
                if abs(p['y_mm'] - coord) > 0.05:
                    errors.append('row %s: %s y=%.2f != %.2f' % (row.get('name'), ref, p['y_mm'], coord))
                pts.append(p['x_mm'])
            elif axis == 'x':
                if abs(p['x_mm'] - coord) > 0.05:
                    errors.append('row %s: %s x=%.2f != %.2f' % (row.get('name'), ref, p['x_mm'], coord))
                pts.append(p['y_mm'])
        if len(pts) == len(refs) and len(pts) > 1:
            steps = [round(pts[i + 1] - pts[i], 2) for i in range(len(pts) - 1)]
            pitch = row.get('pitch_mm')
            if pitch is not None:
                if any(abs(abs(st) - pitch) > 0.05 for st in steps):
                    errors.append('row %s pitch %s != %.2f' % (row.get('name'), steps, pitch))
                if not (all(st > 0 for st in steps) or all(st < 0 for st in steps)):
                    errors.append('row %s not monotonic %s' % (row.get('name'), steps))
            elif not (all(st > 0 for st in steps) or all(st < 0 for st in steps)):
                errors.append('row %s not monotonic %s' % (row.get('name'), steps))
            rows_report.append({'name': row.get('name'), 'axis': axis, 'coord_mm': coord, 'rot': rot,
                                'refs': refs, 'pitch_mm': pitch, 'steps': steps})
        elif len(pts) == len(refs):
            rows_report.append({'name': row.get('name'), 'axis': axis, 'coord_mm': coord, 'rot': rot,
                                'refs': refs, 'pitch_mm': row.get('pitch_mm'), 'steps': []})

    # keepouts: components must not intrude (note U1 fullBBox includes antenna area intentionally)
    for k in spec['keepouts']:
        kr = k['rect_mm']
        krect = [(kr[0], kr[1]), (kr[2], kr[1]), (kr[2], kr[3]), (kr[0], kr[3])]
        for d in des_list:
            if sat_overlap(polys_full[d], krect):
                if d == 'U1':
                    continue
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
                      'mechanical': {'edge_recess_mm': edge_report, 'buttons': btn_report,
                                     'hole_keepout_mm': hole_r, 'min_big_part_gap_mm': min_big_gap,
                                     'n_rows': len(rows_report), 'rows': rows_report},
                      'written': None if '--check' in sys.argv else out_path}, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())

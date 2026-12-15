// Draw one schematic page from a primitive op list (wires, flags, labels, texts, rects, NC marks, attr tweaks).
// ops: {k:'w', p:[[x,y],...], net?:string}   wire polyline (net = explicit net name)
//    | {k:'g', x,y,r}                        GND flag (r: 0 down, 90 right, 180 up, 270 left)
//    | {k:'p', net,x,y,r}                    power flag (r: 0 up, 90 left, 180 down, 270 right)
//    | {k:'l', net,x,y}                      net label on a wire
//    | {k:'t', text,x,y}                     text
//    | {k:'r', x,y,w,h}                      rectangle box (x,y = bottom-left)
//    | {k:'nc', id, pin}                     no-connect mark
//    | {k:'attr', id, key, valueVisible, keyVisible}  component attribute display tweak
const A = __CLI__.args;
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const sch = await eda.dmt_Schematic.getSchematicInfo(A.schUuid);
const page = (await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p => p.uuid === A.pageUuid);
if (!sch || !page) return { err: 'sch/page not found' };
const identity = { projectId: pid, schematicName: sch.name, pageName: page.name };
const out = { wires: 0, gnd: 0, pwr: 0, labels: 0, texts: 0, rects: 0, ncs: 0, attrs: 0, errors: [] };
const err = (k, e, extra) => { if (out.errors.length < 60) out.errors.push({ k, e: (e && (e.message || e.code)) || String(e), extra }); };
for (const op of (A.ops || [])) {
  try {
    if (op.k === 'w') {
      const args = { ...identity, line: op.p };
      if (op.net) args.net = op.net;
      const r = await eda.sch_SourcePrimitiveWire.add(args);
      if (r.ok) out.wires++; else err('w', r.error, [op.net, op.p[0]]);
    } else if (op.k === 'g') {
      const r = await eda.sch_SourcePrimitiveComponent.addNetFlag({ ...identity, type: 'Ground', net: 'GND', x: op.x, y: op.y, rotation: op.r || 0 });
      if (r.ok) out.gnd++; else err('g', r.error, [op.x, op.y]);
    } else if (op.k === 'p') {
      const r = await eda.sch_SourcePrimitiveComponent.addNetFlag({ ...identity, type: 'Power', net: op.net, x: op.x, y: op.y, rotation: op.r || 0 });
      if (r.ok) out.pwr++; else err('p', r.error, [op.net, op.x, op.y]);
    } else if (op.k === 'l') {
      const r = await eda.sch_SourcePrimitiveAttribute.addNetLabel({ ...identity, net: op.net, x: op.x, y: op.y });
      if (r.ok) out.labels++; else err('l', r.error, [op.net, op.x, op.y]);
    } else if (op.k === 't') {
      const r = await eda.sch_SourcePrimitiveText.add({ ...identity, text: op.text, x: op.x, y: op.y, rotation: 0 });
      if (r.ok) out.texts++; else err('t', r.error, op.text);
    } else if (op.k === 'r') {
      const r = await eda.sch_SourcePrimitiveRectangle.add({ ...identity, x: op.x, y: op.y, width: op.w, height: op.h });
      if (r.ok) out.rects++; else err('r', r.error, [op.x, op.y]);
    } else if (op.k === 'nc') {
      const r = await eda.sch_SourcePin.setNoConnect({ ...identity, primitiveId: op.id, pinId: op.pin, noConnect: true });
      if (r.ok) out.ncs++; else err('nc', r.error, op.pin);
    } else if (op.k === 'attr') {
      const r = await eda.sch_SourcePrimitiveComponent.updateAttribute({ ...identity, primitiveId: op.id, key: op.key, valueVisible: op.valueVisible, keyVisible: op.keyVisible });
      if (r.ok) out.attrs++; else err('attr', r.error, [op.key, op.id]);
    }
  } catch (e) { err(op.k, e, op); }
}
const per = await eda.sch_SourceDocument.waitForPersistReady({ projectId: pid, timeoutMs: 30000 }).catch(e => ({ ok: false, err: String(e) }));
out.persist = per.ok ? 'ok' : JSON.stringify(per).slice(0, 120);
return out;

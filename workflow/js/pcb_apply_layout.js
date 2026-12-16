// Apply the lev-orb base PCB layout plan (mil units) to PCB1. Idempotent:
// existing outline / mounting holes / keepouts / block-label texts from a previous run are removed first,
// then components are moved to the planned coordinates, and the board furniture is created.
// args: { plan: <hardware/build/pcb_plan.json> }
const A = __CLI__.args;
const plan = A.plan;
if (!plan) return { err: 'missing plan' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(plan.pcbUuid);
if (!tab) return { err: 'cannot open pcb ' + plan.pcbUuid };
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
try { await eda.dmt_EditorControl.activateDocument(tab); } catch (e) {}
await sleep(300);

const out = { steps: [], warnings: [] };

// 1) components
const all = await eda.pcb_PrimitiveComponent.getAll();
const byDes = {};
for (const c of all) byDes[c.getState_Designator()] = c;
const want = Object.keys(plan.placements);
const missing = want.filter(d => !byDes[d]);
const extra = all.map(c => c.getState_Designator()).filter(d => !(d in plan.placements));
if (missing.length) return { err: 'missing components: ' + missing.join(',') };
if (extra.length) return { err: 'unplanned components on PCB: ' + extra.join(',') };
for (const d of want) {
  const p = plan.placements[d];
  const r = await eda.pcb_PrimitiveComponent.modify(byDes[d].getState_PrimitiveId(), { x: p.x, y: p.y, rotation: p.rot });
  if (!r) out.warnings.push('modify returned falsy for ' + d);
}
out.steps.push('moved ' + want.length + ' components');

// 2) cleanup old layout furniture (idempotent reruns)
let removed = 0;
for (const pl of (await eda.pcb_PrimitivePolyline.getAll() || [])) {
  if (pl.getState_Layer() === 11) { await eda.pcb_PrimitivePolyline.delete(pl.getState_PrimitiveId()); removed++; }
}
// NOTE: Region name is not persisted by PCB_PrimitiveRegion.create (getState_RegionName -> undefined),
// and getAll() sometimes returns null until the PCB tab is re-activated. Every region on this board
// is one of our antenna keepouts, so delete them all (idempotent) and recreate them below.
async function listRegions() {
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const rgs = await eda.pcb_PrimitiveRegion.getAll();
      if (Array.isArray(rgs)) return rgs;
    } catch (e) {}
    try {
      const t = await eda.dmt_EditorControl.openDocument(plan.pcbUuid);
      await eda.dmt_EditorControl.waitForDocumentReady(t, 20000);
      await eda.dmt_EditorControl.activateDocument(t);
      await sleep(700);
    } catch (e) {}
  }
  out.warnings.push('could not list keepout regions');
  return [];
}
const oldRegions = await listRegions();
for (const rg of oldRegions) {
  await eda.pcb_PrimitiveRegion.delete(rg.getState_PrimitiveId());
  removed++;
}
for (const pd of (await eda.pcb_PrimitivePad.getAll() || [])) {
  const pn = pd.getState_PadNumber() || '';
  if (pn.indexOf(plan.holePrefix) === 0) { await eda.pcb_PrimitivePad.delete(pd.getState_PrimitiveId()); removed++; }
}
// All free strings on silk layers are our block labels (library designator silk lives inside footprints),
// so remove all of them before recreating the planned set (works even when plan.texts is empty).
for (const st of (await eda.pcb_PrimitiveString.getAll() || [])) {
  const ly = st.getState_Layer();
  if (ly === 3 || ly === 4) { await eda.pcb_PrimitiveString.delete(st.getState_PrimitiveId()); removed++; }
}
out.steps.push('cleaned ' + removed + ' old furniture primitives');

// 3) board outline (closed polyline on board outline layer)
const outlinePoly = eda.pcb_MathPolygon.createPolygon(plan.outline.points);
if (!outlinePoly) return { err: 'outline polygon invalid' };
const outline = await eda.pcb_PrimitivePolyline.create('', plan.outline.layer, outlinePoly, plan.outline.lineWidth, false);
out.outlineId = outline && outline.getState_PrimitiveId ? outline.getState_PrimitiveId() : null;
out.steps.push('outline created (' + plan.outline.segments + ' segments)');

// 4) mounting holes
out.holes = [];
for (const h of plan.holes) {
  const pad = await eda.pcb_PrimitivePad.create(12, h.padNumber, h.x, h.y, 0,
    ['ELLIPSE', h.pad, h.pad], '', ['ROUND', h.hole], 0, 0, 0, !!h.plated, 0);
  out.holes.push(pad ? pad.getState_PrimitiveId() : null);
}
out.steps.push('mounting holes created: ' + out.holes.length);

// 5) keepout regions
out.keepouts = [];
for (const k of plan.keepouts) {
  const cp = eda.pcb_MathPolygon.createComplexPolygon([k.points]);
  if (!cp) { out.warnings.push('keepout polygon invalid: ' + k.name); continue; }
  const rg = await eda.pcb_PrimitiveRegion.create(k.layer, cp, k.rules, k.name, 10, false);
  out.keepouts.push({ id: rg && rg.getState_PrimitiveId ? rg.getState_PrimitiveId() : null, name: k.name });
}
out.steps.push('keepouts created: ' + out.keepouts.length);

// 6) silkscreen block labels
out.texts = [];
for (const t of plan.texts) {
  const s = await eda.pcb_PrimitiveString.create(t.layer, t.x, t.y, t.text, 'default',
    t.fontSize, t.lineWidth, t.align, t.rotation || 0, false, 0, false, false);
  out.texts.push(s && s.getState_PrimitiveId ? s.getState_PrimitiveId() : null);
}
out.steps.push('texts created: ' + out.texts.length);

out.save = await eda.pcb_Document.save();
out.nComp = (await eda.pcb_PrimitiveComponent.getAllPrimitiveId() || []).length;
return out;

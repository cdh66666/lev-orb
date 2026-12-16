// Idempotent GND copper pour on top/bottom layers (args: {pcbUuid, net, layers, outlinePoints, width}).
const A = __CLI__.args || {};
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const net = A.net || 'GND';
const layers = A.layers || [1, 2];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
await eda.dmt_EditorControl.activateDocument(tab);
await sleep(400);
const out = { removed: 0, created: [], rebuild: null };
// cleanup old pours (this board only has our GND pours)
try {
  for (const p of (await eda.pcb_PrimitivePour.getAll() || [])) {
    await eda.pcb_PrimitivePour.delete(p.getState_PrimitiveId());
    out.removed++;
  }
} catch (e) { out.warn = String(e).slice(0, 200); }
const poly = eda.pcb_MathPolygon.createComplexPolygon([A.outlinePoints]);
if (!poly) return { err: 'invalid outline polygon for pour' };
for (const ly of layers) {
  const r = await eda.pcb_PrimitivePour.create(net, ly, poly, 'solid', false, 'GND_POUR_L' + ly, ly === 1 ? 1 : 2, A.width || 8, false);
  out.created.push(r && r.getState_PrimitiveId ? r.getState_PrimitiveId() : null);
}
try {
  const t0 = Date.now();
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  out.rebuild = Date.now() - t0;
} catch (e) { out.rebuildErr = String(e).slice(0, 300); }
out.save = await eda.pcb_Document.save();
out.pours = (await eda.pcb_PrimitivePour.getAll() || []).length;
return out;

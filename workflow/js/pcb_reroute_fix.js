// Apply a local reroute (replace offending track segments with clearance-legal detours).
// args: { plan: { replacements: [{ net, deleteIds:[...], segments:[{net,layer,x0,y0,x1,y1,w}], vias:[{net,x,y}] }] } }
const A = __CLI__.args || {};
const plan = A.plan;
if (!plan || !plan.replacements) return { err: 'missing plan.replacements' };
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
try { await eda.dmt_EditorControl.activateDocument(tab); } catch (e) {}
await sleep(300);

const out = { deleted: [], deletedVias: [], createdLines: [], createdVias: [], errors: [] };
// 1) delete old segments / vias
for (const rep of plan.replacements) {
  for (const id of (rep.deleteIds || [rep.deleteId])) {
    try {
      await eda.pcb_PrimitiveLine.delete(id);
      out.deleted.push(id);
    } catch (e) { out.errors.push('del ' + id + ': ' + String(e).slice(0, 120)); }
  }
  for (const id of (rep.deleteViaIds || [])) {
    try {
      await eda.pcb_PrimitiveVia.delete(id);
      out.deletedVias.push(id);
    } catch (e) { out.errors.push('delVia ' + id + ': ' + String(e).slice(0, 120)); }
  }
}
// 2) create new segments
for (const rep of plan.replacements) {
  for (const s of (rep.segments || [])) {
    try {
      const ln = await eda.pcb_PrimitiveLine.create(s.net, s.layer, s.x0, s.y0, s.x1, s.y1, s.w || 10, false);
      out.createdLines.push(ln ? ln.getState_PrimitiveId() : null);
    } catch (e) { out.errors.push('line ' + rep.net + ': ' + String(e).slice(0, 160)); }
  }
  for (const v of (rep.vias || [])) {
    try {
      const via = await eda.pcb_PrimitiveVia.create(v.net, v.x, v.y, v.h || 12, v.d || 24, 0, null, null, false);
      out.createdVias.push(via ? via.getState_PrimitiveId() : null);
    } catch (e) { out.errors.push('via ' + rep.net + ': ' + String(e).slice(0, 160)); }
  }
}
// 3) save
try { out.saved = !!(await eda.pcb_Document.save()); } catch (e) { out.errors.push('save: ' + String(e).slice(0, 120)); }
out.nLines = out.createdLines.filter(x => x).length;
out.nVias = out.createdVias.filter(x => x).length;
return out;

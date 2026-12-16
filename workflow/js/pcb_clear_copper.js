// Remove all routed copper: track lines, vias, pours (keeps pads/components/zones).
// args: { pcbUuid }
const A = __CLI__.args || {};
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(A.pcbUuid);
if (!tab) return { err: 'cannot open pcb ' + A.pcbUuid };
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
try { await eda.dmt_EditorControl.activateDocument(tab); } catch (e) {}
await sleep(300);
const out = { lines: 0, vias: 0, pours: 0 };
for (const ln of (await eda.pcb_PrimitiveLine.getAll() || [])) {
  try { await eda.pcb_PrimitiveLine.delete(ln.getState_PrimitiveId()); out.lines++; } catch (e) {}
}
for (const v of (await eda.pcb_PrimitiveVia.getAll() || [])) {
  try { await eda.pcb_PrimitiveVia.delete(v.getState_PrimitiveId()); out.vias++; } catch (e) {}
}
for (const p of (await eda.pcb_PrimitivePour.getAll() || [])) {
  try { await eda.pcb_PrimitivePour.delete(p.getState_PrimitiveId()); out.pours++; } catch (e) {}
}
await sleep(300);
out.left = {
  lines: (await eda.pcb_PrimitiveLine.getAll() || []).length,
  vias: (await eda.pcb_PrimitiveVia.getAll() || []).length,
  pours: (await eda.pcb_PrimitivePour.getAll() || []).length,
};
try { out.save = await eda.pcb_Document.save(); } catch (e) { out.saveErr = String(e); }
return out;

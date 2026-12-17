// Import schematic changes into the active PCB document and save.
// args: { pcbUuid }
const A = __CLI__.args || {};
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
if (!tab) return { err: 'cannot open pcb ' + pcbUuid };
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
try { await eda.dmt_EditorControl.activateDocument(tab); } catch (e) {}
await sleep(400);
const out = {};
try {
  let schUuid = A.schUuid;
  if (!schUuid) {
    const schs = await eda.dmt_Schematic.getAllSchematicsInfo() || [];
    if (schs.length) schUuid = schs[0].uuid;
  }
  out.schUuid = schUuid;
  // Pass schematic uuid and force=true so headless mode applies changes without waiting on a confirmation dialog.
  out.importChanges = await eda.pcb_Document.importChanges(schUuid, true);
} catch (e) {
  out.importErr = String(e).slice(0, 500);
}
await sleep(600);
try {
  const comps = await eda.pcb_PrimitiveComponent.getAll() || [];
  out.nComp = comps.length;
  out.hasD4 = comps.some(c => c.getState_Designator() === 'D4');
  out.save = await eda.pcb_Document.save();
} catch (e) {
  out.statErr = String(e).slice(0, 300);
}
return out;

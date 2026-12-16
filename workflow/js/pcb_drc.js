// Run PCB DRC on a board and return a compact summary (args: {pcbUuid, detail?}).
const A = __CLI__.args || {};
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
await eda.dmt_EditorControl.activateDocument(tab);
await sleep(300);
const out = { pcbUuid };
try {
  const d = await eda.pcb_Drc.checkDetailed({});
  const hist = {};
  const samples = {};
  for (const v of (d.violations || [])) {
    const key = (v.ruleName || '') + ' | ' + (v.errorType || '');
    hist[key] = (hist[key] || 0) + 1;
    if (!samples[key]) samples[key] = { pos: v.position, o1: v.obj1Type, o2: v.obj2Type, layerIds: v.layerIds };
  }
  out.total = d.totalCount;
  out.state = d.state;
  out.hist = hist;
  out.samples = samples;
  if (A.detail) out.violations = (d.violations || []).slice(0, A.detail);
} catch (e) { out.err = String(e).slice(0, 400); }
return out;

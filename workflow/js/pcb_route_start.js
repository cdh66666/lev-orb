// Start the built-in PCB auto-router as an async job (args: { pcbUuid?, props? }).
const A = __CLI__.args || {};
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
if (!tab) return { err: 'cannot open pcb' };
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r => setTimeout(r, 600));
const out = {};
try {
  const props = A.props || {};
  if (typeof EPCB_AutoRoutingOptimization !== 'undefined' && typeof props.optimization === 'string') props.optimization = EPCB_AutoRoutingOptimization[props.optimization];
  out.job = await eda.pcb_Document.startAutoRouting(props);
} catch (e) { out.err = String(e).slice(0, 500); }
return out;

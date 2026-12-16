// Summarize routed copper on PCB: track/via counts, net coverage, pours (args: {pcbUuid}).
const A = __CLI__.args || {};
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
await eda.dmt_EditorControl.activateDocument(tab);
await sleep(300);
const out = { lines: 0, byLayer: {}, vias: 0, viaNets: {}, netsWithCopper: [], pours: [] };
try {
  const lines = await eda.pcb_PrimitiveLine.getAll() || [];
  const nets = new Set();
  for (const l of lines) {
    out.lines++;
    let ly = null, net = '';
    try { ly = l.getState_Layer(); } catch (e) {}
    try { net = String(l.getState_Net() || ''); } catch (e) {}
    out.byLayer[ly] = (out.byLayer[ly] || 0) + 1;
    if (net) nets.add(net);
  }
  const vias = await eda.pcb_PrimitiveVia.getAll() || [];
  out.vias = vias.length;
  for (const v of vias) {
    let net = ''; try { net = String(v.getState_Net() || ''); } catch (e) {}
    out.viaNets[net] = (out.viaNets[net] || 0) + 1;
    if (net) nets.add(net);
  }
  out.netsWithCopper = Array.from(nets).sort();
  const pours = await eda.pcb_PrimitivePour.getAll() || [];
  for (const p of pours) {
    const r = {};
    for (const k of ['getState_PourName', 'getState_Layer', 'getState_Net', 'getState_PourFillMethod']) { try { r[k] = String(p[k]()); } catch (e) {} }
    out.pours.push(r);
  }
} catch (e) { out.err = String(e).slice(0, 400); }
return out;

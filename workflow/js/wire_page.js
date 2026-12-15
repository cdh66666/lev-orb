// Add stub wires (each carrying its net name) on one page, then mark no-connect pins.
// args: { schUuid, pageUuid, wires: [{net, line}], ncs: [{primitiveId, pinId}], persist?: ms }
const A = __CLI__.args;
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const sch = await eda.dmt_Schematic.getSchematicInfo(A.schUuid);
const page = (await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p => p.uuid === A.pageUuid);
if (!sch || !page) return { err: 'sch/page not found' };
const identity = { projectId: pid, schematicName: sch.name, pageName: page.name };
const out = { wired: 0, wireErrors: [], ncSet: 0, ncErrors: [] };

for (const w of (A.wires || [])) {
  const res = await eda.sch_SourcePrimitiveWire.add({ ...identity, line: w.line, net: w.net });
  if (res.ok) out.wired++;
  else out.wireErrors.push({ net: w.net, at: w.line[0], error: res.error });
}
for (const c of (A.ncs || [])) {
  const res = await eda.sch_SourcePin.setNoConnect({ ...identity, primitiveId: c.primitiveId, pinId: c.pinId, noConnect: true });
  if (res.ok) out.ncSet++;
  else out.ncErrors.push({ pin: c.pinId, error: res.error });
}
const per = await eda.sch_SourceDocument.waitForPersistReady({ projectId: pid, timeoutMs: A.persist || 20000 }).catch(e => ({ ok: false, err: String(e) }));
out.persist = per.ok ? (per.value && per.value.pendingDocs ? ('pending=' + per.value.pendingDocs.length) : 'ok') : JSON.stringify(per).slice(0, 200);
return out;

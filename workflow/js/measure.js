// Measure symbols: place each device at a scratch point, read pin geometry (with bodyBBox), remove it.
// args: { schematicName, pageName, devices: ["<device name>", ...] }
const A = __CLI__.args;
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const identity = { projectId: pid, schematicName: A.schematicName, pageName: A.pageName };
const out = {};
for (const dn of A.devices) {
  const rec = { device: dn };
  try {
    const hits = await eda.lib_Device.search(dn, undefined, undefined, undefined, 8, 1);
    const dev = hits.find(h => h.name === dn) || hits.find(h => h.name === dn.replace(/\*/g, '')) || null;
    if (!dev) { rec.err = 'no exact hit; got ' + hits.map(h => h.name).join(' | '); out[dn] = rec; continue; }
    rec.name = dev.name; rec.sid = dev.supplierId; rec.footprint = dev.footprintName;
    const res = await eda.sch_SourcePrimitiveComponent.add({ ...identity, libraryUuid: dev.libraryUuid, name: dev.name, x: 300, y: 300, designator: 'ZZ1' });
    if (!res.ok) { rec.err = JSON.stringify(res.error); out[dn] = rec; continue; }
    const g = await eda.sch_SourcePin.getGeometry({ ...identity, primitiveId: res.value.primitiveId });
    if (g.ok) rec.pins = g.value.map(p => ({ n: p.pinName, num: p.pinNumber, x: p.x, y: p.y, side: p.side, len: p.length, bb: p.bodyBBox }));
    else rec.err = JSON.stringify(g.error);
    await eda.sch_SourcePrimitiveComponent.remove({ ...identity, primitiveId: res.value.primitiveId });
  } catch (e) { rec.err = String(e); }
  out[dn] = rec;
}
return out;

// Measure footprint geometry (mm) for every placed component: body & full bbox + pad centers.
// args: {}
const all = await eda.pcb_PrimitiveComponent.getAll();
const MIL = 0.0254;
const out = {};
const cache = {};
for (const c of all) {
  const des = c.getState_Designator();
  const fp = c.getState_Footprint();
  let g = cache[fp.uuid];
  if (g === undefined) {
    try { g = await eda.lib_Footprint.getGeometry(fp.uuid, 'project'); } catch (e) { g = null; }
    if (!g) { try { g = await eda.lib_Footprint.getGeometry(fp.uuid, fp.libraryUuid); } catch (e) { g = null; } }
    cache[fp.uuid] = g;
  }
  if (!g) { out[des] = { fp: fp.name, err: 'no geometry' }; continue; }
  const mm = b => [b.minX * MIL, b.minY * MIL, b.maxX * MIL, b.maxY * MIL].map(v => Math.round(v * 1000) / 1000);
  out[des] = { fp: fp.name, fpUuid: fp.uuid, body_mm: mm(g.bodyBBox), full_mm: mm(g.fullBBox) };
}
return out;

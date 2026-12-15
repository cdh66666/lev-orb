// Read pin geometry for one placed component.
// args: { schUuid, pageUuid, primitiveId }
const A = __CLI__.args;
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const sch = await eda.dmt_Schematic.getSchematicInfo(A.schUuid);
const page = (await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p => p.uuid === A.pageUuid);
if (!sch || !page) return { err: 'sch/page not found' };
const g = await eda.sch_SourcePin.getGeometry({
  projectId: pid,
  schematicName: sch.name,
  pageName: page.name,
  primitiveId: A.primitiveId,
});
if (!g.ok) return { err: JSON.stringify(g.error) };
return g.value.map(p => ({
  id: p.pinId, n: p.pinName, num: p.pinNumber,
  x: p.x, y: p.y, side: p.side, len: p.length, bb: p.bodyBBox,
}));

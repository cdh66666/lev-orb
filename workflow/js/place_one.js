// Place one component on a page.
// args: { schUuid, pageUuid, designator, device, x, y, rotation? }
const A = __CLI__.args;
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const sch = await eda.dmt_Schematic.getSchematicInfo(A.schUuid);
const page = (await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p => p.uuid === A.pageUuid);
if (!sch || !page) return { err: 'sch/page not found' };

const hits = await eda.lib_Device.search(A.device, undefined, undefined, undefined, 8, 1);
const dev = hits.find(h => h.name === A.device);
if (!dev) return { err: 'device not found: ' + A.device + ' hits=' + hits.map(h => h.name).join('|') };

const res = await eda.sch_SourcePrimitiveComponent.add({
  projectId: pid,
  schematicName: sch.name,
  pageName: page.name,
  libraryUuid: dev.libraryUuid,
  name: dev.name,
  x: A.x,
  y: A.y,
  designator: A.designator,
  rotation: A.rotation || 0,
});
if (!res.ok) return { err: JSON.stringify(res.error) };
return { id: res.value.primitiveId, designator: res.value.designator, device: dev.name, sid: dev.supplierId };

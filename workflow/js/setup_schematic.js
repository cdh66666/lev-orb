// Reset the project schematic: delete existing schematics, create one, rename it, ensure pages exist and rename them.
// args: { schematicName: string, pageNames: [string] }
const A = __CLI__.args;
const out = { steps: [] };

let schs = await eda.dmt_Schematic.getAllSchematicsInfo();
for (const s of schs) {
  try {
    await eda.dmt_Schematic.deleteSchematic(s.uuid);
    out.steps.push('deleted schematic ' + s.name);
  } catch (e) {
    out.steps.push('delete error ' + s.name + ': ' + String(e));
  }
}
await eda.dmt_Project.waitForReady(30000);
schs = await eda.dmt_Schematic.getAllSchematicsInfo();
let su;
if (schs.length > 0) {
  su = schs[0].uuid;
  out.steps.push('reused schematic ' + schs[0].name);
} else {
  su = await eda.dmt_Schematic.createSchematic();
  out.steps.push('created schematic');
}
if (!su) throw new Error('no schematic uuid');
await eda.dmt_Project.waitForReady(30000);

await eda.dmt_Schematic.modifySchematicName(su, A.schematicName);
await eda.dmt_Project.waitForReady(30000);

let info = await eda.dmt_Schematic.getSchematicInfo(su);
out.firstPages = (info.page || []).map(p => p.name);

let guard = 0;
while ((info.page || []).length < A.pageNames.length && guard < 12) {
  await eda.dmt_Schematic.createSchematicPage(su);
  await eda.dmt_Project.waitForReady(30000);
  info = await eda.dmt_Schematic.getSchematicInfo(su);
  guard++;
}

let pages = (await eda.dmt_Schematic.getAllSchematicPagesInfo()).filter(p => p.parentSchematicUuid === su);
out.pagesBefore = pages.map(p => p.name);
for (let i = 0; i < pages.length && i < A.pageNames.length; i++) {
  await eda.dmt_Schematic.modifySchematicPageName(pages[i].uuid, A.pageNames[i]);
}
await eda.dmt_Project.waitForReady(30000);
pages = (await eda.dmt_Schematic.getAllSchematicPagesInfo()).filter(p => p.parentSchematicUuid === su);

out.schUuid = su;
out.schName = (await eda.dmt_Schematic.getSchematicInfo(su)).name;
out.pages = pages.map((p, i) => ({ index: i, uuid: p.uuid, name: p.name }));
try {
  const pi = await eda.dmt_Schematic.getSchematicPageInfo(pages[0].uuid);
  out.pageInfoKeys = Object.keys(pi || {});
  out.pageInfo = JSON.stringify(pi).slice(0, 1200);
} catch (e) { out.pageInfoErr = String(e); }
return out;

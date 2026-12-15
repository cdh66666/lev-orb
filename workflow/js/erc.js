// Run schematic ERC on the active schematic (all its pages) and return raw violations.
// args: {}
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
if (!pages.length) return { err: 'no pages' };
const tab = await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
const cons = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 30000 }).catch(e => ({ ok: false }));
const v = await eda.sch_Drc.check(true, false, true);
if (!Array.isArray(v)) return { consistent: !!(cons && cons.ok), raw: v };
return {
  consistent: !!(cons && cons.ok),
  count: v.length,
  sampleKeys: v.length ? Object.keys(v[0]) : [],
  violations: v.map(x => JSON.stringify(x).slice(0, 400)),
};

// Open every schematic page (so the read model is consistent) and export the netlist as text.
// args: {}  ->  { len, consistent, opened, text }
const pid = (await eda.dmt_Project.getCurrentProjectInfo()).uuid;
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const opened = [];
for (const p of pages) {
  try {
    const tab = await eda.dmt_EditorControl.openDocument(p.uuid);
    const ok = await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
    opened.push(p.name + ':' + ok);
  } catch (e) { opened.push(p.name + ':ERR ' + String(e)); }
}
const cons = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 30000 }).catch(e => ({ ok: false, err: String(e) }));
const t = await eda.sch_Netlist.getNetlist('JLCEDA');
return { len: t.length, consistent: !!(cons && cons.ok), opened, text: t };

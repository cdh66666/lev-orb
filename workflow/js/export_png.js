// Export schematic pages as a zip of PNG images (whole schematic); return base64 of the zip.
// args: {}
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
if (!pages.length) return { err: 'no pages' };
const tab = await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 20000 }).catch(() => null);
const f = await eda.sch_ManufactureData.getPngFile('lev-orb-base', undefined);
if (!f) return { err: 'no png file returned' };
const b64 = await new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(String(reader.result).split(',')[1] || '');
  reader.onerror = reject;
  reader.readAsDataURL(f);
});
return { name: f.name, size: f.size, b64 };

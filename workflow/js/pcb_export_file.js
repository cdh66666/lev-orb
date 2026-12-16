// Export a manufacturing file as base64 (args: {pcbUuid, kind, fileName, options}).
const A = __CLI__.args || {};
const pcbUuid = A.pcbUuid || '23647d4da74b588c';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(pcbUuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
await eda.dmt_EditorControl.activateDocument(tab);
await sleep(400);
const M = eda.pcb_ManufactureData;
let file = null, kind = A.kind, opts = A.options || {}, name = A.fileName || 'lev-orb';
try {
  if (kind === 'gerber') {
    file = await M.getGerberFile(name, !!opts.colorSilkscreen, undefined, undefined, opts.other, opts.layers, opts.objects);
  } else if (kind === 'bom') {
    file = await M.getBomFile(name, opts.fileType || 'xlsx');
  } else if (kind === 'pnp') {
    file = await M.getPickAndPlaceFile(name, opts.fileType || 'csv');
  } else if (kind === 'dxf') {
    file = await M.getDxfFile(name, opts.layers, opts.objects);
  } else if (kind === 'pdf') {
    file = await M.getPdfFile(name);
  } else if (kind === 'pinfo') {
    file = await M.getPcbInfoFile(name);
  } else if (kind === 'netlist') {
    file = await M.getNetlistFile(name);
  } else if (kind === 'ipc356') {
    file = await M.getIpcD356AFile(name);
  } else if (kind === '3d') {
    file = await M.get3DFile(name, opts.fileType || 'obj');
  } else {
    return { err: 'unknown kind ' + kind };
  }
} catch (e) { return { err: String(e).slice(0, 500), kind }; }
if (!file) return { err: 'export returned no file', kind };
const bytes = new Uint8Array(await file.arrayBuffer());
let bin = '';
const CH = 0x8000;
for (let i = 0; i < bytes.length; i += CH) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + CH));
return { kind, name: file.name || name, size: bytes.length, type: file.type || '', b64: btoa(bin) };

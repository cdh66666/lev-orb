// Render the opened PCB canvas to PNG (base64). args: { pcbUuid, region?: [x0,y0,x1,y1] (mil), board?: bool }
const A = __CLI__.args;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await eda.dmt_EditorControl.openDocument(A.pcbUuid);
if (!tab) return { err: 'cannot open pcb' };
await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000);
try { await eda.dmt_EditorControl.activateDocument(tab); } catch (e) {}
await sleep(300);
let zoomed = null;
if (A.region && A.region.length === 4) {
  // region = [x0, y0, x1, y1] in mil. Note: zoomToRegion() returns true but headless renderer ignores it;
  // zoomTo(cx, cy, scale) does move the viewport. Empirically scale 500 -> ~20 mil across 1080 px,
  // i.e. visible width(mil) ~= 10000 / scale.
  const x0 = A.region[0], y0 = A.region[1], x1 = A.region[2], y1 = A.region[3];
  const widthMil = Math.abs(x1 - x0);
  const scale = A.scale || Math.max(0.3, Math.round(10000 / widthMil * 100) / 100);
  zoomed = await eda.dmt_EditorControl.zoomTo((x0 + x1) / 2, (y0 + y1) / 2, scale, tab);
  A.scale = scale;
  await sleep(1200);
} else if (A.board) {
  let ok = false;
  try { ok = await eda.pcb_Document.zoomToBoardOutline(); } catch (e) {}
  if (!ok) { try { await eda.dmt_EditorControl.zoomToAllPrimitives(tab); } catch (e) {} }
} else {
  try { await eda.dmt_EditorControl.zoomToAllPrimitives(tab); } catch (e) {}
}
await sleep(A.region ? 1800 : 900);
const blob = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(tab);
if (!blob) return { err: 'no rendered image' };
const b64 = await new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(String(reader.result).split(',')[1] || '');
  reader.onerror = reject;
  reader.readAsDataURL(blob);
});
return { size: blob.size, type: blob.type, zoomed, scale: A.scale || null, b64 };

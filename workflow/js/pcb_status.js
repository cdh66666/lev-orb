// Dump PCB state for verification: component placements (mil), pad nets, board furniture counts.
// args: { pcbUuid }
const A = __CLI__.args;
const out = { comps: [], outline: [], holes: [], texts: [] };
const all = await eda.pcb_PrimitiveComponent.getAll();
for (const c of all) {
  const id = c.getState_PrimitiveId();
  const rec = {
    des: c.getState_Designator(), x: c.getState_X(), y: c.getState_Y(), rot: c.getState_Rotation(),
    layer: c.getState_Layer(), fp: c.getState_Footprint(), supplierId: c.getState_SupplierId(),
    pads: [],
  };
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  rec.pads = (pads || []).map(p => ({
    num: p.getState_PadNumber(), x: p.getState_X(), y: p.getState_Y(),
    layer: p.getState_Layer(), net: p.getState_Net() || '',
    pad: p.getState_Pad(), hole: p.getState_Hole(),
  }));
  out.comps.push(rec);
}
for (const pl of (await eda.pcb_PrimitivePolyline.getAll() || [])) {
  if (pl.getState_Layer() === 11) {
    const src = pl.getState_Polygon ? pl.getState_Polygon().getSource() : null;
    out.outline.push({ id: pl.getState_PrimitiveId(), layer: pl.getState_Layer(), width: pl.getState_LineWidth(), n: src ? src.length : 0 });
  }
}
for (const pd of (await eda.pcb_PrimitivePad.getAll() || [])) {
  const pn = pd.getState_PadNumber() || '';
  if (pn.indexOf('MH') === 0) out.holes.push({ num: pn, x: pd.getState_X(), y: pd.getState_Y(), layer: pd.getState_Layer(), pad: pd.getState_Pad(), hole: pd.getState_Hole(), net: pd.getState_Net() || '' });
}
out.regions = [];
try {
  const rgs = await eda.pcb_PrimitiveRegion.getAll();
  if (Array.isArray(rgs)) {
    for (const rg of rgs) {
      let rules = '';
      try { rules = String(rg.getState_RuleType()); } catch (e) {}
      out.regions.push({ id: rg.getState_PrimitiveId(), layer: rg.getState_Layer(), rules });
    }
  }
} catch (e) { out.regionsErr = String(e); }
for (const st of (await eda.pcb_PrimitiveString.getAll() || [])) {
  const ly = st.getState_Layer();
  if (ly === 3 || ly === 4) out.texts.push({ text: st.getState_Text(), x: st.getState_X(), y: st.getState_Y(), layer: ly, size: st.getState_FontSize() });
}
return out;

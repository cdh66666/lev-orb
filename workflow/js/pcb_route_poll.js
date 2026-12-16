// Poll an auto-routing job (args: { jobId }). Completed job commits copper to the document; call pcb_Document.save() afterwards.
const A = __CLI__.args || {};
const out = {};
try { out.status = await eda.pcb_Document.getAutoJobStatus(A.jobId); } catch (e) { out.err = String(e).slice(0, 400); }
return out;

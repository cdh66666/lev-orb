// Read an auto-routing job log (args: { jobId }).
const A = __CLI__.args || {};
const out = {};
try { out.log = await eda.pcb_Document.getAutoJobLog(A.jobId); } catch (e) { out.err = String(e).slice(0, 400); }
return out;

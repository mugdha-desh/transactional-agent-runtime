"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = v => v == null ? "—" : Number(v).toLocaleString();
const labels = {overview:"Overview",workspace:"Agent workspace",history:"Transactions",recovery:"Recovery center"};
const samples = [
  ["Create two files","Create plan_demo.txt with content First step, then create summary_demo.txt with content Second step."],
  ["Test rollback","Create temporary_demo.txt with content Temporary data, then modify missing_demo.txt with content Updated data."],
  ["Review deletion","Delete summary_demo.txt."]
];
const state = {page:"overview",data:null,online:false,instruction:"",preview:null,approvals:new Set(),confirmation:"",result:null,error:"",busy:"",search:"",filter:"ALL"};

async function api(path, options={}) {
  let response;
  try { response=await fetch(path,{...options,headers:{"Content-Type":"application/json",...(options.headers||{})}}); }
  catch { throw Error("Could not connect to the local runtime."); }
  let data;
  try { data=await response.json(); } catch { throw Error("The runtime returned an invalid response."); }
  if (!response.ok) throw Error(typeof data.detail==="string"?data.detail:"The request was rejected.");
  return data;
}
function status(value) {
  const name=String(value || "UNKNOWN").toUpperCase();
  return '<span class="pill '+esc(name.toLowerCase().replace(/[^a-z_]/g,""))+'">'+esc(name.replaceAll("_"," "))+'</span>';
}
function head(title,desc,action=""){return '<div class="heading"><div><h1>'+esc(title)+'</h1><p>'+esc(desc)+'</p></div>'+action+'</div>';}
function panelHead(title,desc="",action=""){return '<div class="panel-head"><div><h2>'+esc(title)+'</h2>'+(desc?'<p>'+esc(desc)+'</p>':"")+'</div>'+action+'</div>';}
function empty(title,desc,icon="◫"){return '<div class="empty"><div class="empty-mark" aria-hidden="true">'+icon+'</div><strong>'+esc(title)+'</strong><span>'+esc(desc)+'</span></div>';}
function stat(label,value,detail,icon,tone=""){return '<div class="stat"><div class="stat-head">'+esc(label)+'<span class="stat-icon '+tone+'" aria-hidden="true">'+icon+'</span></div><div class="stat-value">'+fmt(value)+'</div><div class="stat-sub">'+esc(detail)+'</div></div>';}
function rowTable(rows,full=false){
  if(!rows.length)return empty(state.data?"No matching transactions":"Transaction log unavailable",state.data?"Run a workflow or adjust your filters.":"Connect to the runtime to view records.","≡");
  return '<div class="table-wrap"><table><thead><tr><th>Operation</th><th>Target</th><th>Status</th>'+(full?'<th>Risk</th><th>Operation ID</th><th>Details</th><th>Time</th>':"")+'</tr></thead><tbody>'+rows.map(r=>'<tr><td>'+esc(r.operation_type||"—")+'</td><td class="mono">'+esc(r.target||"—")+'</td><td>'+status(r.status)+'</td>'+(full?'<td>'+esc(r.risk||"—")+'</td><td class="mono">'+esc(r.operation_id||r.id||"—")+'</td><td>'+esc(r.message||"—")+'</td><td>'+esc(r.timestamp||"—")+'</td>':"")+'</tr>').join("")+'</tbody></table></div>';
}
function overview(){
  const d=state.data,c=d?.counts||{}, total=d?.total_transactions, failures=d?((c.FAILED||0)+(c.RECOVERY_FAILED||0)):null;
  const segments=[["Successful",c.SUCCESS,"#4fd6a2"],["Logged rollbacks",c.ROLLED_BACK,"#7ab4ff"],["Failed",failures,"#ff939e"],["Other",d?Math.max(0,total-(c.SUCCESS||0)-(c.ROLLED_BACK||0)-(failures||0)):null,"#8976fa"]];
  return head("Runtime overview","Monitor file operations, approval gates and recovery.",'<button class="button primary" data-goto="workspace">＋ New workflow</button>')+
  '<div class="stats">'+stat("Total transactions",total,"Logged transaction records","◫")+stat("Successful",d?c.SUCCESS:null,"Success records","✓","green")+stat("Logged rollbacks",d?c.ROLLED_BACK:null,"Rollback records","↶","blue")+stat("Failed",failures,"Failure and recovery failure","!","red")+'</div>'+
  '<div class="columns"><section class="panel">'+panelHead("Recent transactions","Latest entries from the local transaction log",'<button class="text-link" data-goto="history">View history →</button>')+rowTable(d?.transactions?.slice(0,7)||[])+'</section><section class="panel">'+panelHead("Transaction outcomes","Distribution of recorded statuses")+
  '<div class="chart" role="img" aria-label="'+esc(segments.map(s=>s[0]+": "+fmt(s[1])).join(", "))+'">'+segments.filter(s=>s[1]>0).map(s=>'<div style="background:'+s[2]+';flex:'+Number(s[1])+'"></div>').join("")+'</div><div class="legend">'+segments.map(s=>'<div><i style="--c:'+s[2]+'"></i>'+s[0]+'<b>'+fmt(s[1])+'</b></div>').join("")+'</div><div class="notice">Counts reflect transaction log entries, not complete workflows. Workflow compensation may not create a separate log entry.</div></section></div>'+
  '<section class="callout"><span class="callout-icon">✦</span><div><h3>Run a controlled AI workflow</h3><p>Describe file operations in plain language. Review every step before execution.</p></div><button class="button" data-goto="workspace">Open workspace →</button></section>';
}
function workspace(){
  const p=state.preview, busy=!!state.busy, composerLocked=busy||!!p;
  const required=p?.operations.filter(o=>o.risk!=="LOW")||[];
  const hasDelete=p?.operations.some(o=>o.operation_type==="delete");
  const ready=p&&required.every(o=>state.approvals.has(o.operation_id))&&(!hasDelete||state.confirmation==="DELETE")&&!busy;
  let html=head("Agent workspace","Generate a plan, review risks and execute through your transaction manager.",'<span class="chip">Groq · GPT-OSS-20B</span>');
  html+='<div class="workspace-grid"><section class="panel">'+panelHead("Instruction composer","Describe up to five ordered file operations.")+
    '<form id="instruction-form"><label for="instruction">Your instruction</label><textarea id="instruction" maxlength="4000" placeholder="Create a file named report.txt with content Project report..." '+(composerLocked?"disabled":"")+'>'+esc(state.instruction)+'</textarea><div class="compose-actions"><span class="small" id="count">'+state.instruction.length+' / 4000 characters</span><button class="button primary" id="generate" '+(composerLocked||!state.instruction.trim()?"disabled":"")+'>'+(state.busy==="planning"?"Generating…":"✦ Generate workflow")+'</button></div></form><div class="sample-list">'+samples.map((s,i)=>'<button class="button ghost" data-sample="'+i+'" '+(composerLocked?"disabled":"")+'>'+esc(s[0])+'</button>').join("")+'</div><div class="notice">Instructions are sent to Groq. Avoid entering passwords, API keys or private information. Generated steps do not execute until you confirm.</div>'+(state.error?'<div class="error" role="alert">'+esc(state.error)+'</div>':"")+'</section>'+
    '<section class="panel">'+panelHead("Execution pipeline","Safety controls remain in your Python runtime.")+'<div class="pipeline">'+[["✦","Interpret","Groq generates structured operations."],["◇","Assess risk","Create, modify and delete receive risk labels."],["✓","Review & approve","Explicit approval for modification and deletion."],["↶","Execute & recover","The runtime manages execution and rollback."]].map(x=>'<div class="pipe"><span class="pipe-icon">'+x[0]+'</span><div><b>'+x[1]+'</b><small>'+x[2]+'</small></div></div>').join("")+'</div></section></div>';
  if(p){
    html+='<section class="panel stack" id="preview">'+panelHead("Generated workflow",p.total_steps+" ordered steps · Preview expires after 15 minutes",'<span class="chip mono">'+esc(p.workflow_id.slice(0,8))+'</span>')+
    p.operations.map(o=>'<div class="op"><span class="op-num">'+String(o.step).padStart(2,"0")+'</span><div><b>'+esc(o.operation_type)+'</b><div class="op-path">'+esc(o.target)+'</div>'+(o.content==null?"":'<pre>'+esc(o.content)+'</pre>')+'</div><div class="op-right">'+status(o.risk)+(o.risk==="LOW"?"":'<label class="approval"><input type="checkbox" data-approve="'+esc(o.operation_id)+'" '+(state.approvals.has(o.operation_id)?"checked ":"")+(busy?"disabled":"")+'> Approve '+esc(o.operation_type)+'</label>')+'</div></div>').join("")+
    (hasDelete?'<div class="confirm-box"><label for="confirmation">To authorize deletion, type DELETE</label><input id="confirmation" autocomplete="off" value="'+esc(state.confirmation)+'" '+(busy?"disabled":"")+'></div>':"")+
    '<div class="preview-actions"><span class="small" id="approval-count">'+state.approvals.size+' of '+required.length+' required approvals</span><button class="button ghost" id="discard" '+(busy?"disabled":"")+'>Discard</button><button class="button primary" id="execute" '+(ready?"":"disabled")+'>'+(state.busy==="execution"?"Executing…":"▶ Execute workflow")+'</button></div></section>';
  }
  if(state.result){
    const r=state.result;
    html+='<section class="panel stack" id="result"><div class="result-head"><div class="result-icon '+(r.status==="SUCCESS"?"":"warn")+'">'+(r.status==="SUCCESS"?"✓":"↶")+'</div><div><h2>'+esc(r.status.replaceAll("_"," "))+'</h2><p>'+esc(r.message)+'</p><p>'+fmt(r.completed_steps)+' step(s) completed before the final outcome.</p></div></div>'+
    (r.step_results||[]).map(s=>'<div class="result-row"><span class="mono">STEP '+esc(s.step)+'</span><b>'+esc(s.target)+'</b>'+status(s.status)+(s.message?'<small>'+esc(s.message)+'</small>':"")+'</div>').join("")+
    ((r.rollback_results||[]).length?'<div class="panel-head" style="margin-top:22px"><div><h2>Rollback results</h2><p>Compensation attempted in reverse order.</p></div></div>'+r.rollback_results.map(s=>'<div class="result-row"><span aria-hidden="true">↶</span><b>'+esc(s.target)+'</b>'+status(s.status)+(s.message?'<small>'+esc(s.message)+'</small>':"")+'</div>').join(""):"")+'</section>';
  }
  return html;
}
function history(){
  const d=state.data, query=state.search.toLowerCase();
  const rows=(d?.transactions||[]).filter(r=>(state.filter==="ALL"||r.status===state.filter)&&[r.target,r.operation_type,r.operation_id,r.message].join(" ").toLowerCase().includes(query));
  return head("Transaction history","Inspect the most recent records in your SQLite audit log.")+'<section class="panel">'+panelHead("Recorded operations",d?rows.length+" matching of "+d.transactions.length+" recent records":"Waiting for runtime data")+
  '<div class="filters"><label class="sr-only" for="search">Search records</label><input id="search" placeholder="Search filename, operation or ID" value="'+esc(state.search)+'"><label for="filter" class="sr-only">Filter by status</label><select id="filter">'+["ALL","SUCCESS","FAILED","ROLLED_BACK","RECOVERY_FAILED","REJECTED","APPROVAL_REQUIRED"].map(s=>'<option value="'+s+'" '+(s===state.filter?"selected":"")+'>'+s.replaceAll("_"," ")+'</option>').join("")+'</select></div><div id="history-rows">'+rowTable(rows,true)+'</div></section>';
}
function recovery(){
  const items=state.data?.recovery||[];
  return head("Recovery center","Inspect the checkpoint recovery reported by this runtime process.")+
  '<section class="panel">'+panelHead("Startup checkpoint recovery","Individual checkpoint recovery events")+(items.length?items.map((r,i)=>'<div class="recovery-item"><div><b>Checkpoint '+esc(r.checkpoint_id||i+1)+'</b><small>'+esc(r.message||"")+'</small></div>'+status(r.status)+'</div>').join(""):empty(state.data?"No startup recovery events":"Recovery information unavailable",state.data?"The active runtime did not report pending checkpoint recovery.":"Connect to the runtime to inspect recovery.","↶"))+'</section><div class="notice">The existing implementation supports individual checkpoint recovery. Persistent recovery of an entire interrupted multi-step workflow is not implemented.</div>';
}
function updateExecute(){
  const required=state.preview?.operations.filter(o=>o.risk!=="LOW")||[];
  const hasDelete=state.preview?.operations.some(o=>o.operation_type==="delete");
  const btn=$("execute");
  if(btn)btn.disabled=!!state.busy||!required.every(o=>state.approvals.has(o.operation_id))||(hasDelete&&state.confirmation!=="DELETE");
  if($("approval-count"))$("approval-count").textContent=state.approvals.size+" of "+required.length+" required approvals";
}
function render(){
  $("crumb").textContent=labels[state.page];
  document.querySelectorAll(".nav").forEach(b=>{b.classList.toggle("active",b.dataset.page===state.page);b.setAttribute("aria-current",b.dataset.page===state.page?"page":"false")});
  $("page").innerHTML=({overview,workspace,history,recovery}[state.page])();
}
function navigate(page){state.page=page; render();window.scrollTo({top:0,behavior:"instant"});}
async function refresh(){
  $("refresh").disabled=true;
  try{
    state.data=await api("/api/dashboard");
    state.online=true;$("alert").classList.add("hidden");
    $("connection-dot").className="dot";$("connection-text").textContent="Runtime connected";
  }catch(err){
    state.online=false;$("connection-dot").className="dot offline";$("connection-text").textContent="Runtime unavailable";
    $("alert").textContent=err.message+(state.data?" Showing last loaded records.":"");$("alert").classList.remove("hidden");
  }finally{ $("refresh").disabled=false;if(state.page!=="workspace")render(); }
}
async function generate(){
  if(state.busy||state.preview||!state.instruction.trim())return;
  const old=state.preview;state.busy="planning";state.preview=null;state.error="";state.result=null;state.approvals.clear();state.confirmation="";render();
  try{
    if(old) await api("/api/workflows/preview/"+encodeURIComponent(old.workflow_id),{method:"DELETE"});
    state.preview=await api("/api/workflows/preview",{method:"POST",body:JSON.stringify({instruction:state.instruction})});
  }catch(e){state.error=e.message;}finally{state.busy="";if(state.page==="workspace"){render();$("preview")?.scrollIntoView({behavior:"smooth",block:"nearest"});}}
}
async function discard(){
  if(state.busy||!state.preview)return;
  const p=state.preview;state.preview=null;state.approvals.clear();state.confirmation="";render();
  try{await api("/api/workflows/preview/"+encodeURIComponent(p.workflow_id),{method:"DELETE"});}catch(e){state.error=e.message;if(state.page==="workspace")render();}
}
async function execute(){
  if(!state.preview||state.busy||$("execute")?.disabled)return;
  const p=state.preview;state.busy="execution";state.error="";render();
  try{
    state.result=await api("/api/workflows/execute",{method:"POST",body:JSON.stringify({workflow_id:p.workflow_id,approved_operation_ids:[...state.approvals],delete_confirmation:state.confirmation})});
  }catch(e){state.error=e.message+" The preview has been cleared. Check the audit log before attempting again.";}
  finally{state.preview=null;state.approvals.clear();state.confirmation="";state.busy="";if(state.page==="workspace"){render();$("result")?.scrollIntoView({behavior:"smooth",block:"nearest"});}refresh();}
}
document.addEventListener("click", e=>{
  const button=e.target.closest("button");if(!button)return;
  if(button.dataset.page)navigate(button.dataset.page);
  else if(button.dataset.goto)navigate(button.dataset.goto);
  else if(button.id==="refresh")refresh();
  else if(button.dataset.sample!==undefined){state.instruction=samples[Number(button.dataset.sample)][1];render();$("instruction")?.focus();}
  else if(button.id==="discard")discard();
  else if(button.id==="execute")execute();
});
document.addEventListener("submit",e=>{if(e.target.id==="instruction-form"){e.preventDefault();generate();}});
document.addEventListener("input",e=>{
  const t=e.target;
  if(t.id==="instruction"){state.instruction=t.value;$("count").textContent=t.value.length+" / 4000 characters";$("generate").disabled=!!state.busy||!!state.preview||!t.value.trim();}
  if(t.id==="confirmation"){state.confirmation=t.value;updateExecute();}
  if(t.id==="search"){state.search=t.value;const temp=document.createElement("div");temp.innerHTML=history();$("history-rows").innerHTML=temp.querySelector("#history-rows").innerHTML;}
});
document.addEventListener("change",e=>{
  const t=e.target;
  if(t.dataset.approve){if(t.checked)state.approvals.add(t.dataset.approve);else state.approvals.delete(t.dataset.approve);updateExecute();}
  if(t.id==="filter"){state.filter=t.value;render();}
});
render();refresh();setInterval(()=>{if(!state.busy)refresh();},30000);

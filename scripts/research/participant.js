const view=document.querySelector("#view"), warning=document.querySelector("#error");
const $=id=>document.getElementById(id);
let pending=false;
async function send(action,data={}){
  if(pending)return;
  pending=true;warning.textContent="";
  try{
    const r=await fetch("/study/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
    const d=await r.json();
    if(!r.ok)throw Error(d.detail);
    return d;
  }catch(e){warning.textContent=e.message;window.scrollTo(0,0)}
  finally{pending=false}
}
$("agree").onchange=e=>$("start").disabled=!e.target.checked;
$("start").onclick=async()=>show(await send("consent",{consent:true}));
$("withdraw").onclick=async()=>{
  if(confirm("Stop this study and discard this session?") && await send("withdraw")){
    view.innerHTML="<article><h1>Session closed</h1>Please inform the facilitator. Close this window.</article>";
    $("withdraw").hidden=true;
  }
};
const rules="The service is in prod. Evaluate the last 10 minutes of 60-second rates at 15-second steps. A breach needs 120 seconds of continuous observations. A proven breach still counts if later evidence disappears. Otherwise require at least 80% of points and a newest reading no older than 60 seconds.";
function show(d){
  if(!d)return;
  if(d.results){
    view.innerHTML='<article><h1>All six tasks are complete</h1><p>You can download the coded response file and give it to the facilitator. No upload occurs. To decline sharing, stop and discard instead.</p><a class="download">Download responses</a></article>';
    const a=view.querySelector("a");a.download="study-"+d.slot+".json";
    a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:"application/json"}));return;
  }
  const assisted=d.arm==="assisted";
  const how=assisted?"Use Guided setup in the embedded app. Select Events per second and the relevant counter. Enter the limit, use the phrase “capacity policy” for the rationale, review, approve and click Check now. Return to the answer form. Use only this task.":"Read the two measured rates in the table. Select the relevant counter and the upper limit in events per second. Determine the verdict yourself.";
  if(!d.running){
    view.innerHTML='<article><small>Task '+(d.index+1)+' of 6</small><h1>'+(assisted?"DriftWatch":"Manual review")+'</h1><p>'+rules+'</p><p>'+how+'</p><p>Example: three successive values over a limit at 15-second intervals span 30 seconds. Every observation is a fresh scrape. A dash means missing data.</p><p>Timing starts when you open the task. You can take a break before opening it.</p><button id="begin">Open task</button></article>';
    $("begin").onclick=async()=>show(await send("begin"));return;
  }
  view.innerHTML='<div class="layout"><section><small>Task '+(d.index+1)+' of 6 · '+d.service+' / prod</small><h2>'+d.text+'</h2><p>'+rules+'</p><p>'+how+'</p><form id="answer">'+
    (assisted?'':'<label>Counter<select id="metric" required><option value="">Select counter</option><option>http_requests_total</option><option>background_jobs_total</option></select></label><label>Maximum rate (events/s)<input id="limit" type="number" step="any" required></label>')+
    '<label>Your verdict<select id="verdict" required><option value="">Choose an answer</option><option value="SUPPORTED">Still true</option><option value="CONTRADICTED">Broken</option><option value="UNCERTAIN">Can’t tell</option></select></label><label>Confidence<select required id="confidence"><option value="">Select confidence</option><option value="1">1 · Very low</option><option>2</option><option>3</option><option>4</option><option value="5">5 · Very high</option></select></label><button>Submit task</button></form></section><div id="source"></div></div>';
  if(assisted)$("source").innerHTML='<iframe title="DriftWatch" src="/#/assumptions/'+d.aid+'"></iframe>';
  else $("source").innerHTML='<section><h2>Observed events per second</h2><p>Time 0 is now. Each row is one 15-second step.</p><div class="trace"><table><thead><tr><th>Seconds</th><th>http_requests_total</th><th>background_jobs_total</th></tr></thead><tbody>'+
    Array.from({length:41},(_,i)=>'<tr><td>'+((i-40)*15)+'</td><td>'+(d.samples[i]?.[1]??"—")+'</td><td>'+(d.samples[i]?.[2]??"—")+'</td></tr>').join("")+'</tbody></table></div></section>';
  $("answer").onsubmit=async e=>{
    e.preventDefault();
    const r=await send("answer",{index:d.index,metric:$("metric")?.value,limit:Number($("limit")?.value),answer:$("verdict").value,confidence:Number($("confidence").value)});
    if(r?.accepted){show(await send("next"));window.scrollTo(0,0)}
  };
}

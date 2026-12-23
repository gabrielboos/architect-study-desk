// Network path builder. Rounds come from path_builder/rounds.json; progress stays in this browser.
{
const R=JSON.parse(document.getElementById("rounds").textContent);
const KEY="netpaths-v1";
const by=Object.fromEntries(R.map(r=>[r.id,r]));
let S={cur:R[0].id,st:{}};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const $=q=>document.querySelector(q);
function shuffled(n,seed){let h=2166136261;for(const c of seed)h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;
  const a=[...Array(n).keys()];for(let i=n-1;i>0;i--){h=(Math.imul(h,1664525)+1013904223)>>>0;const j=Math.floor(h/4294967296*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
const fresh=n=>({try:n,a:{},open:null,seen:[],checked:false});
const st=id=>S.st[id]||(S.st[id]=fresh(0));
const slotIds=r=>r.lanes.flat().filter(x=>typeof x=="object").map(x=>x.s);
function parts(r){ // every decision in a round
  if(r.type=="path")return slotIds(r);
  if(r.type=="sort")return r.cards.map((_,i)=>i);
  if(r.type=="order")return r.steps.map((_,i)=>i);
  return["broken","fix"]}
function isRight(r,p,a){
  if(r.type=="path")return a[p]===0;
  if(r.type=="sort")return a[p]===r.cards[p][1];
  if(r.type=="order")return a[p]===p;
  return p=="broken"?a.broken===r.broken:a.fix===0}
const ready=(r,a)=>parts(r).every(p=>a[p]!==undefined);
const score=(r,a)=>parts(r).filter(p=>isRight(r,p,a)).length;
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
function status(id){const s=S.st[id];return !s||s.last===undefined?null:s.last}

function drawList(){
  let g="",h="";
  for(const r of R){if(r.group!=g){g=r.group;h+=`<h2>${esc(g)}</h2>`}
    const v=status(r.id);
    h+=`<button data-go="${r.id}" ${r.id==S.cur?'aria-current="true"':""}><span>${esc(r.title)}</span>${v===null?"":v?'<span class="m g">Right</span>':'<span class="m b">Retry</span>'}</button>`}
  $("#list").innerHTML=h;
  const done=R.filter(r=>status(r.id)!==null).length,ok=R.filter(r=>status(r.id)).length,first=R.filter(r=>S.st[r.id]?.first).length;
  $("#tally").textContent=`${ok} of ${R.length} rounds right, ${done-ok} to retry, ${first} right first time`}

function whyList(opts,pick){
  return`<ul class="why">${opts.map((o,i)=>[o,i]).sort((x,y)=>(y[1]==0)-(x[1]==0)||(y[1]==pick)-(x[1]==pick)).map(([o,i])=>`<li class="${i==0?"g":i==pick?"b":""}"><b>${esc(o[0])}</b><span class="tag">${i==0?(pick==0?"Right, your pick. ":"Right. "):i==pick?"Your pick. ":""}</span>${esc(o[1])}</li>`).join("")}</ul>`}
function chooser(r,s,p,label,opts){
  const v=s.a[p],open=s.open===p;
  if(s.checked)return`<div class="slot"><div class="head"><span class="lbl">${esc(label)}</span></div>${whyList(opts,v)}</div>`;
  return`<div class="slot ${v!==undefined?"set":""}"><button id="s-${p}" data-open="${p}" aria-expanded="${open}"><span class="lbl">${esc(label)}</span><span class="val">${v===undefined?"Choose a block":esc(opts[v][0])}</span></button>${open?`<div class="opts" role="group" aria-label="${esc(label)}">${shuffled(opts.length,r.id+p+s.try).map(i=>`<button class="block" data-pick="${p}" data-v="${i}" aria-pressed="${v===i}">${esc(opts[i][0])}</button>`).join("")}</div>`:""}</div>`}

const draw={
path(r,s){return`<div class="lanes">${r.lanes.map(l=>{let broken=false;return`<ol class="lane">${l.map((n,i)=>{
  if(typeof n=="string"){const c=s.checked?(broken?"":"flow"):"live";
    const next=l[i+1],cut=s.checked&&!broken&&next&&typeof next=="object"&&s.a[next.s]!==0;
    return`<li class="stop ${c} ${cut?"cut":""}"><div class="fixed">${esc(n)}</div></li>`}
  const ok=s.a[n.s]===0;let c="";
  if(s.checked){if(!ok)broken=true;c=ok?(broken?"ok":"ok flow"):"no";const nx=l[i+1];if(ok&&!broken&&nx&&typeof nx=="object"&&s.a[nx.s]!==0)c+=" cut"}
  else if(s.a[n.s]!==undefined)c="live";
  const q=r.slots[n.s];return`<li class="stop ${c}">${chooser(r,s,n.s,q.label,q.options)}</li>`}).join("")}</ol>`}).join("")}</div>`},
table(r){return r.table?`<div class="tbl"><table><thead><tr>${r.table.cols.map(c=>`<th scope="col">${esc(c)}</th>`).join("")}</tr></thead><tbody>${r.table.rows.map(w=>`<tr>${w.map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`:""},
sort(r,s){
  const ord=shuffled(r.cards.length,r.id+s.try),left=ord.filter(i=>s.a[i]===undefined),put=ord.filter(i=>s.a[i]!==undefined);let h=draw.table(r);
  if(!s.checked&&left.length)h+=`<div class="deal"><p class="hint">Card ${put.length+1} of ${ord.length}</p><p class="q" id="card" tabindex="-1">${esc(r.cards[left[0]][0])}</p><div class="bins">${r.buckets.map((b,j)=>`<button class="block" data-pick="${left[0]}" data-v="${j}">${esc(b)}</button>`).join("")}</div></div>`;
  return h+(put.length?`<ul class="done">${put.map(i=>{const c=r.cards[i],ok=s.a[i]===c[1];
    return s.checked?`<li class="${ok?"ok":"no"}"><b>${esc(c[0])}</b><p><span class="tag ${ok?"g":"b"}">${ok?"Right: ":"You said "+esc(r.buckets[s.a[i]])+". Right answer: "}${esc(r.buckets[c[1]])}.</span> ${esc(c[2])}</p></li>`
    :`<li><div class="r"><span>${esc(c[0])}<span class="lbl">${esc(r.buckets[s.a[i]])}</span></span><button type="button" class="link" data-undo="${i}" aria-label="Move this card again: ${esc(c[0])}">Move</button></div></li>`}).join("")}</ul>`:"")},
order(r,s){
  const n=r.steps.length;
  if(s.checked)return`<ol class="done">${r.steps.map((x,i)=>{const ok=s.a[i]===i,at=parts(r).find(p=>s.a[p]===i);return`<li class="${ok?"ok":"no"}"><b>${i+1}. ${esc(x[0])}</b><p><span class="tag ${ok?"g":"b"}">${ok?"Right.":"You put this at number "+(at+1)+"."}</span> ${esc(x[1])}</p></li>`}).join("")}</ol>`;
  const k=parts(r).filter(p=>s.a[p]!==undefined),used=k.map(p=>s.a[p]);
  const left=shuffled(n,r.id+s.try).filter(i=>!used.includes(i));
  return(left.length?`<div class="deal"><p class="q" id="card" tabindex="-1">What is step ${k.length+1}?</p><div class="opts" style="padding:0">${left.map(i=>`<button class="block" data-pick="${k.length}" data-v="${i}">${esc(r.steps[i][0])}</button>`).join("")}</div></div>`:"")+
   (k.length?`<ol class="done">${k.map(p=>`<li><div class="r"><span><b>${p+1}.</b> ${esc(r.steps[s.a[p]][0])}</span>${p==k.length-1?`<button type="button" class="link" data-undo="${p}">Take back</button>`:""}</div></li>`).join("")}</ol>`:"")},
fault(r,s){
  let h=`<ol class="lane" style="max-width:640px">${r.nodes.map((n,i)=>{
    const mine=s.a.broken===i,bad=r.broken===i;
    if(s.checked)return`<li class="stop ${bad?"no":"ok"}"><div class="slot"><div class="head"><span class="val">${esc(n[0])}</span><span>${esc(n[1])}</span></div><ul class="why"><li><span class="tag ${bad?"b":"g"}">${bad?(mine?"This is the fault, and you found it. ":"This is the fault. "):(mine?"You marked this, but it is fine. ":"Fine. ")}</span>${esc(n[2])}</li></ul></div></li>`;
    const open=s.seen.includes(i);
    return`<li class="stop ${mine?"no":"live"}"><div class="slot ${open?"set":""}"><button id="n-${i}" data-see="${i}" aria-expanded="${open}"><span class="val">${esc(n[0])}</span>${open?`<span>${esc(n[1])}</span>`:'<span class="lbl">Open to see its settings</span>'}</button>${open?`<div class="opts"><button class="block" data-pick="broken" data-v="${i}" aria-pressed="${mine}">${mine?"Marked as the fault":"Mark as the fault"}</button></div>`:""}</div></li>`}).join("")}</ol>`;
  if(s.checked||s.a.broken!==undefined)h+=`<ol class="lane" style="max-width:640px"><li class="stop ${s.checked?(s.a.fix===0?"ok":"no"):s.a.fix!==undefined?"live":""}">${chooser(r,s,"fix","How do you fix it?",r.fix)}</li></ol>`;
  return h}};

const HINT={path:"Fill every dashed block, then press Check.",sort:"Place every card, then press Check.",order:"Pick the steps in order, then press Check.",fault:"Open the parts, mark the faulty one, choose a fix, then press Check."};
function nextId(from){const i=R.findIndex(r=>r.id==from),ring=[...R.slice(i+1),...R.slice(0,i)];
  return(ring.find(r=>status(r.id)===null)||ring.find(r=>!status(r.id))||null)?.id}
function drawMain(){
  const r=by[S.cur],s=st(S.cur);
  if(!s.checked&&r.type=="path"&&s.open===null&&!Object.keys(s.a).length)s.open=slotIds(r)[0];
  const n=parts(r).length,k=s.checked?score(r,s.a):0,all=k==n,nx=nextId(r.id);
  $("#round").innerHTML=`<p class="meta">${esc(r.group)}${r.case?", "+esc(r.case):""}</p><h2 id="title" tabindex="-1">${esc(r.title)}</h2>
<p class="story">${esc(r.scenario)}</p>${r.added?`<p class="added">Compared with Google's case study: ${esc(r.added)}</p>`:""}
${s.checked?`<section class="res ${all?"all":""}"><h3 id="res" tabindex="-1">${all?"All right":`${k} of ${n} right`}</h3><p><b>Remember:</b> ${esc(r.takeaway)}</p></section>`:""}
<div class="work">${draw[r.type](r,s)}</div>
<div class="acts">${s.checked?`${nx?`<button class="primary" data-go="${nx}">${status(nx)===null?"Next round":"Next round to retry"}</button>`:"<b>Every round is right.</b>"}<button data-again>Try this round again</button>`
 :`<button class="primary" id="check" data-check ${ready(r,s.a)?"":"disabled"}>Check</button><span class="hint">${HINT[r.type]}</span>`}</div>
${s.checked?`<section style="margin-top:28px;max-width:760px"><h3>Google's documentation</h3><ul>${r.sources.map(u=>`<li><a href="${esc(u)}" target="_blank" rel="noopener" style="overflow-wrap:anywhere">${esc(u.replace("https://docs.cloud.google.com/",""))}</a></li>`).join("")}</ul></section>`:""}`}
function draw_all(focus){drawList();drawMain();save();if(focus){const e=$(focus);if(e){e.focus({preventScroll:focus[1]=="s"||focus[1]=="n"});if(focus=="#res"||focus=="#title")scrollTo(0,0)}}}

document.addEventListener("click",ev=>{
  const b=ev.target.closest("button");if(!b)return;const d=b.dataset,r=by[S.cur],s=st(S.cur);
  if(d.go){S.cur=d.go;$("#rounds-menu").open=wide.matches;return draw_all("#title")}
  if("again"in d){const keep={first:s.first,last:s.last};S.st[r.id]={...fresh(s.try+1),...keep};return draw_all("#title")}
  if("check"in d){if(!ready(r,s.a))return;s.checked=true;s.open=null;const ok=score(r,s.a)==parts(r).length;if(s.last===undefined)s.first=ok;s.last=ok;return draw_all("#res")}
  if(d.open!==undefined){s.open=s.open===d.open?null:d.open;return draw_all("#s-"+d.open)}
  if(d.see!==undefined){const i=+d.see;s.seen=s.seen.includes(i)?s.seen.filter(x=>x!=i):[...s.seen,i];return draw_all("#n-"+i)}
  if(d.undo!==undefined){delete s.a[d.undo];return draw_all("#card")}
  if(d.pick!==undefined){const p=d.pick;s.a[p]=+d.v;
    if(r.type=="path"){const e=slotIds(r).find(x=>s.a[x]===undefined);s.open=e??null;return draw_all(e?"#s-"+e:"#check")}
    if(r.type=="fault"){if(p=="broken"){if(s.a.fix===undefined)s.open="fix";return draw_all("#n-"+d.v)}s.open=null;return draw_all("#check")}
    return draw_all(ready(r,s.a)?"#check":"#card")}
});
const wide=matchMedia("(min-width:821px)");
const fit=()=>{$("#rounds-menu").open=wide.matches};wide.addEventListener("change",fit);
function start(){
  let old=null;try{old=JSON.parse(localStorage.getItem(KEY))}catch(e){}
  if(old&&old.st){S=old;if(!by[S.cur])S.cur=R[0].id;
    for(const id in S.st){const r=by[id],s=S.st[id];if(!r){delete S.st[id];continue}
      if(s.checked&&!ready(r,s.a))S.st[id]={...fresh(s.try+1),first:s.first,last:s.last}}}
  fit();draw_all()}
start();
}

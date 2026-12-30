"use strict";
const el = id => document.getElementById(id);
let reg, last, pending, serial=0;
function text(x){return typeof x==="string"?x:JSON.stringify(x,null,2)}
function status(x,bad=false){el("status").className=bad?"error":"";el("status").textContent=x}
function button(title,fn){
 const item=document.createElement("button");item.className="sub";item.textContent=title;
 item.onclick=()=>guard(fn);return item;
}
async function call(route,body){
 const req=body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}:{};
 const response=await fetch("/studio/"+route,req);
 const data=await response.json();if(!response.ok)throw Error(data.code||"Błąd dokumentu");return data;
}
function reset(){
 serial++;last=null;pending=null;el("save").disabled=el("download").disabled=true;
 el("tabs").replaceChildren();el("output").textContent="Utwórz podgląd dla wybranych danych.";status("");
}
async function guard(fn){try{await fn()}catch(err){reset();status("Odrzucono dokument · "+err.message,true)}}
function selected(){return reg.flows.find(f=>f.id===el("flow").value)}
function brief(){return {schema:"lab.brief/v1",case_id:el("case").value,project:"wellmanifest/registry",conversation_id:"review-42",intent:el("intent").value,title:el("title").value,summary:el("summary").value,locale:"pl-PL"}}
function graph(nodes){
 el("nodes").replaceChildren();for(const n of nodes){
 const chip=document.createElement("div");chip.className="chip";chip.textContent=n.id;
 const sub=document.createElement("span");sub.textContent="← "+((n.needs||n.depends_on).join(", ")||"Registry");chip.append(sub);el("nodes").append(chip)}
}
function draw(bundle,req){
 last=bundle;pending=req;el("save").disabled=!req;el("download").disabled=false;
 graph(bundle.graph.nodes);el("tabs").replaceChildren();
 const tabs=Object.entries(bundle.artifacts).map(([k,a])=>[k+"."+a.format,a.content]);
 tabs.push(["Autorzy",bundle.requests],["Głos",bundle.speech],["Manifest",bundle]);
 const open=(i)=>{el("output").textContent=text(tabs[i][1]);[...el("tabs").children].forEach((b,j)=>b.className=j===i?"":"sub")};
 tabs.forEach(([name],i)=>el("tabs").append(button(name,()=>open(i))));open(0);
 status(req?"Podgląd lokalny · brak potwierdzenia odbioru":bundle.urn);
}
async function preview(){
 reset();const token=serial;
 const req={schema:"lab.preview/v1",flow:selected().id,registry_revision:reg.revision,brief:brief(),drafts:JSON.parse(el("drafts").value)};
 const result=await call("preview",req);if(token===serial)draw(result,req)
}
function historyButtons(urns){
 el("recent").replaceChildren();
 for(const urn of urns)el("recent").append(button("URN · "+urn.split(":").at(-2).slice(0,14),async()=>{
 reset();const token=serial;const result=await call("archive/"+encodeURIComponent(urn));if(token===serial)draw(result,null)}));
}
el("preview").onclick=()=>guard(preview);
el("flow").onchange=()=>{reset();graph(selected().nodes)};
for(const id of ["case","title","summary","intent","drafts"])el(id).oninput=reset;
el("packet").onclick=()=>guard(async()=>{reset();const token=serial;const p=await call("decision",brief());if(token===serial)el("output").textContent=text(p)});
el("compare").onclick=()=>guard(async()=>{reset();const token=serial;const p=await call("compare",{brief:brief(),answer:JSON.parse(el("answer").value)});if(token===serial)el("output").textContent=text(p)});
el("save").onclick=()=>guard(async()=>{const req=pending;if(!req)return;const token=serial;el("save").disabled=true;const data=await call("archive",req);if(token===serial)draw(data,null);historyButtons((await call("index")).history)});
el("download").onclick=()=>{if(!last)return;const a=document.createElement("a");a.download="portfolio.json";a.href=URL.createObjectURL(new Blob([text(last)],{type:"application/json"}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
guard(async()=>{reg=await call("index");el("rev").textContent="Registry · "+reg.revision.slice(0,14);
 for(const f of reg.flows)el("flow").add(new Option(f.label,f.id));if(reg.flows.some(f=>f.id==="portal"))el("flow").value="portal";historyButtons(reg.history);await preview()});

"use strict";
const $=s=>document.querySelector(s);
const escape=value=>String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const paths={
 grid:'<rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/>',
 chat:'<path d="M21 11.5a8.5 8.5 0 0 1-8.8 8.5H5l-3 2 1-6a8.6 8.6 0 1 1 18-4.5Z"/><path d="M8 10h8m-8 4h5"/>',
 bank:'<path d="m2 9 10-6 10 6H2Zm1 12h18M5 17v-5m5 5v-5m4 5v-5m5 5v-5M3 19h18"/>',
 book:'<path d="M12 6c-3-2-6-2-10-1v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1Zm0 0v14"/>',
 layers:'<path d="m12 3 10 5-10 5L2 8l10-5Zm-10 9 10 5 10-5M2 16l10 5 10-5"/>',
 time:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>', corner:'<path d="M6 18 18 6M7 6h11v11"/>',
 chevron:'<path d="m9 5 7 7-7 7"/>', down:'<path d="m6 9 6 6 6-6"/>',
 spark:'<path d="m12 3 2.3 6.7L21 12l-6.7 2.3L12 21l-2.3-6.7L3 12l6.7-2.3L12 3Z"/>',
 history:'<path d="M3 10a9 9 0 1 1 1 7M3 4v6h6m3-3v5l3 2"/>',
 id:'<rect x="2" y="5" width="20" height="14" rx="3"/><circle cx="8" cy="10" r="2"/><path d="M5 16c0-3 6-3 6 0m3-6h4m-4 4h3"/>',
 transfer:'<path d="M3 7h16m-4-4 4 4-4 4M21 17H5m4-4-4 4 4 4"/>',
 wallet:'<path d="M20 8H5a2 2 0 0 1 0-4h12l2 4m1 0v12H5a2 2 0 0 1-2-2V6"/><path d="M20 12h-5v4h5"/>',
 card:'<rect x="2" y="4" width="20" height="16" rx="3"/><path d="M2 9h20M6 15h4"/>',
 coins:'<ellipse cx="10" cy="6" rx="7" ry="3"/><path d="M3 6v5c0 4 14 4 14 0V6M3 11v5c0 4 14 4 14 0v-5"/>',
 globe:'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
 case:'<rect x="2" y="7" width="20" height="14" rx="3"/><path d="M8 7V4h8v3M2 12c6 4 14 4 20 0"/>',
 shield:'<path d="m12 2 8 4v6c0 5-4 8-8 10-4-2-8-5-8-10V6l8-4Z"/><path d="m8 12 3 3 5-6"/>',
 search:'<circle cx="10" cy="10" r="6.7"/><path d="m15.3 15.3 5 5"/>',menu:'<path d="M3 6h18M3 12h18M3 18h18"/>',
 panel:'<rect x="2.5" y="4" width="19" height="16" rx="3"/><path d="M9 4v16"/>',plus:'<path d="M12 5v14M5 12h14"/>',
 send:'<path d="m12 19 0-14m-6 6 6-6 6 6"/>',download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
 back:'<path d="M20 12H4m6-6-6 6 6 6"/>',file:'<path d="M5 2h9l5 5v15H5zM14 2v6h5M8 13h8m-8 4h6"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v5m10-5v5M3 11h18"/>'
};
const icon=(n,size=19)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[n]||paths.file}</svg>`;
document.querySelectorAll("i[data-icon]").forEach(el=>el.outerHTML=icon(el.dataset.icon));
const pages={dashboard:["Dashboard","grid"],chat:["AI assistant","spark"],banks:["Bank directory","bank"],guides:["Process library","book"],history:["Chat history","history"]};
const topics={
 "Accounts & KYC":["id","mint","Opening accounts, identity checks and verification."],
 "Payments & transfers":["transfer","blue","UPI, NEFT, RTGS and payment issues."],
 "Loans & credit":["wallet","lavender","Applications, eligibility and repayments."],
 "Cards & digital banking":["card","amber","Cards, online access and account controls."],
 "Deposits & savings":["coins","mint","Deposits, maturity and savings schemes."],
 "Service & disputes":["shield","blue","Complaints, fraud reporting and claims."],
 "NRI & forex":["globe","lavender","Non-resident accounts and remittances."],
 "Business banking":["case","amber","Trade finance and business services."]};
const favs=["State Bank of India","HDFC Bank","ICICI Bank","Axis Bank"];
const badges={"State Bank of India":["sbi","SBI"],"HDFC Bank":["hdfc","H"],"ICICI Bank":["icici","i"],"Axis Bank":["axis","A"]};
const badge=b=>{const [cl,txt]=badges[b.name]||["other",b.alias.slice(0,2).toUpperCase()];return `<span class="bank-badge ${cl}" aria-hidden="true">${escape(txt)}</span>`};
let cat,chats=[],chat=null,route="",param="",version=0,drawer=false;
const drafts=new Map(JSON.parse(sessionStorage.getItem("finpathDrafts")||"[]")),pending=new Map(),retries=new Map();
function storeDrafts(){try{sessionStorage.setItem("finpathDrafts",JSON.stringify([...drafts].slice(-20)))}catch{/* A full browser store still permits in-memory drafts. */}}
let searchText="",filter="",timer;
const url=(page,p="")=>"#"+page+(p?"/"+encodeURIComponent(p):"");
const link=(title,href)=>`<a class="textlink" href="${href}">${title} ${icon("arrow",15)}</a>`;
const external=(title,href)=>`<a class="source" href="${escape(href)}" target="_blank" rel="noopener noreferrer">${escape(title)} ${icon("corner",13)}</a>`;
const guideUrl=g=>url("guide",String(g.id));
const countWord=(n,word)=>`${n} ${word}${n===1?"":"s"}`;
async function api(path,opts){const r=await fetch(path,opts);const json=await r.json();if(!r.ok){const e=new Error(json.error||"Could not load this page.");e.status=r.status;throw e}return json}
function notice(s){$("#notice").textContent=s;$("#notice").classList.add("show");clearTimeout(timer);timer=setTimeout(()=>$("#notice").classList.remove("show"),4000)}
function activeChats(){return chats.filter(c=>!c.archived)}
function side(){
 const parent={bank:"banks",guide:"guides"}[route]||route;
 $("#nav").innerHTML=Object.entries(pages).map(([id,[label,i]])=>`<a href="${url(id)}" ${parent===id?'aria-current="page"':''}>${icon(i)}${label}</a>`).join("");
 $("#recent").innerHTML=activeChats().length?activeChats().slice(0,4).map(c=>`<a class="recent-item" href="${url("chat",c.id)}">${icon("chat",15)}<span>${escape(c.title)}</span></a>`).join(""):'<p class="rail-empty">Your conversations will appear here.</p>';
 $("#kb-status").textContent=`${cat.banks.length} banks indexed`;
 $("#crumb").textContent=pages[parent]?.[0]||"Workspace";
}
function toggleDrawer(on){drawer=on;document.body.classList.toggle("drawer",on);$("#menu").setAttribute("aria-expanded",String(on))}
function bankRow(b){return `<a class="bankrow" href="${url("bank",b.name)}">${badge(b)}<span><strong>${escape(b.name)}</strong><small>${b.group} ${b.group==="Private"||b.group==="Public"?"sector ":""}bank</small></span>${icon("chevron",15)}</a>`}
function topicTile([name,[i,color,description]]){return `<a class="topic" href="${url("guides",name)}"><span class="tile-top"><span class="tile-icon ${color}">${icon(i,21)}</span>${icon("corner",16)}</span><strong>${escape(name)}</strong><small>${escape(description)}</small></a>`}
function stat(value,label,i,color,href){return `<a class="stat" href="${href}"><span class="stat-ico ${color}">${icon(i,21)}</span><div><strong>${value}</strong><small>${label}</small></div>${icon("corner",14)}</a>`}
function conversation(c){
 const date=new Date(c.updated).toLocaleDateString("en-IN",{day:"numeric",month:"short"});
 return `<a class="listrow" href="${url("chat",c.id)}"><span class="tile-icon mint">${icon("chat")}</span><div><strong>${escape(c.title)}</strong><small>${escape(c.bank||"Indian banking")} Â· ${countWord(c.revision,"question")} Â· ${escape(date)}</small></div>${icon("chevron",17)}</a>`;
}
function home(){
 const date=new Intl.DateTimeFormat("en-IN",{weekday:"short",day:"numeric",month:"short",year:"numeric",timeZone:"Asia/Kolkata"}).format(new Date());
 return `<div class="page-title"><h1>Workspace overview</h1><span class="date">${icon("calendar",15)}${escape(date)}</span></div>
 <section class="hero"><div class="hero-art"></div><div class="hero-copy"><div class="hero-kicker">${icon("spark",15)} FINPATH ASSISTANT</div><h2>Your banking<br><em>copilot.</em></h2><p>Get answers to Indian banking questions,<br class="wide"> grounded in official sources.</p><button class="primary" data-new>Ask FinPath ${icon("arrow",17)}</button></div></section>
 <div class="stats">${stat(cat.banks.length,"Banks covered","bank","mint","#banks")}${stat(cat.guides.length,"Banking guides","book","lavender","#guides")}${stat(chats.length,"Saved chats","chat","blue","#history")}</div>
 <div class="dashboard-grid"><section><div class="section-head"><h2>Explore topics</h2>${link("View library","#guides")}</div><div class="topic-grid">${Object.entries(topics).slice(0,4).map(topicTile).join("")}</div></section>
 <section><div class="section-head"><h2>Bank directory</h2>${link("View all","#banks")}</div><div class="banklist">${favs.map(n=>bankRow(cat.banks.find(b=>b.name===n))).join("")}</div></section></div>
 ${activeChats().length?`<section class="recent-section"><div class="section-head"><h2>Continue a conversation</h2>${link("Chat history","#history")}</div>${activeChats().slice(0,2).map(conversation).join("")}</section>`:""}`;
}
function back(label,href){return `<a class="back" href="${href}">${icon("back",15)} ${label}</a>`}
function title(h,p){return `<div class="page-heading"><h1>${escape(h)}</h1><p>${escape(p)}</p></div>`}
function searchBox(placeholder){return `<label class="filter-search">${icon("search",18)}<input id="list-search" aria-label="${escape(placeholder)}" placeholder="${escape(placeholder)}" value="${escape(searchText)}"></label>`}
function filterSelect(items,label){return `<select id="list-filter" aria-label="${label}"><option value="">${label}</option>${items.map(i=>`<option ${filter===i?"selected":""}>${escape(i)}</option>`).join("")}</select>`}
function guideRow(g){return `<a class="listrow" href="${guideUrl(g)}"><span class="tile-icon ${topics[g.category][1]}">${icon(topics[g.category][0])}</span><div><strong>${escape(g.title)}</strong><small>${escape(g.bank||g.publisher)} Â· ${escape(g.category)}</small></div>${icon("chevron",16)}</a>`}
function listing(){
 if(route==="history")return title("Chat history","Reopen a conversation with its questions, answers and sources.")+(`<div class="filters">${searchBox("Search your chats")}${filterSelect(["Active","Archived"],"All chats")}</div>`)+`<div id="items"></div>`;
 const isBanks=route==="banks";
 return title(isBanks?"Bank directory":"Process library",isBanks?"Choose a bank to explore its guides and ask a bank-specific question.":"Browse the steps, documents and official sources for a banking process.")+`<div class="filters">${searchBox(isBanks?"Search by bank name or abbreviation":"Search guides, products or banks")}${filterSelect(isBanks?["Public","Private","Small finance","Foreign"]:Object.keys(topics),isBanks?"All bank types":"All topics")}</div><div id="items"></div>`;
}
function updateItems(){
 const q=searchText.toLowerCase().trim();
 let items;
 if(route==="banks")items=cat.banks.filter(b=>(!filter||b.group===filter)&&(b.name+" "+b.alias).toLowerCase().includes(q)).map(bankRow);
 else if(route==="guides")items=cat.guides.filter(g=>(!filter||g.category===filter)&&(g.title+" "+g.terms+" "+g.bank+" "+g.category).toLowerCase().includes(q)).map(guideRow);
 else items=chats.filter(c=>(!filter||(filter==="Archived")===!!c.archived)&&(c.title+" "+c.bank).toLowerCase().includes(q)).map(conversation);
 const empty=route==="history"&&!chats.length;
 $("#items").innerHTML=items.length?`<p class="count">${countWord(items.length,route==="banks"?"bank":route==="guides"?"guide":"conversation")}</p><div class="${route==="banks"?"directory-grid":"rows"}">${items.join("")}</div>`:`<div class="empty">${icon(empty?"chat":"search",30)}<h2>${empty?"Your first chat starts here":"No matches"}</h2><p>${empty?"Ask a banking question and return to this conversation anytime in this browser.":"Try another search or change the filter."}</p>${empty?'<button class="primary" data-new>Start a chat</button>':""}</div>`;
}
function bankPage(){
 const b=cat.banks.find(x=>x.name===param);
 if(!b)return notFound();
 const guides=cat.guides.filter(g=>g.bank===b.name);
 return back("Bank directory","#banks")+`<div class="detail-head">${badge(b)}<div><small>${escape(b.group)} bank</small><h1>${escape(b.name)}</h1></div></div><div class="detail-actions"><button class="primary" data-bank="${escape(b.name)}">${icon("chat",17)} Ask about this bank</button>${external("Official website","https://"+b.domain)}${b.rates?external("Deposit rates",b.rates):""}</div><div class="section-head"><h2>Bank guides</h2></div><div class="rows">${guides.map(guideRow).join("")}</div>`;
}
function guidePage(){
 const g=cat.guides.find(x=>String(x.id)===param);
 if(!g)return notFound();
 return back("Process library",url("guides",g.category))+`<article class="article"><span class="tile-icon ${topics[g.category][1]}">${icon(topics[g.category][0],23)}</span><small>${escape(g.category)} Â· ${escape(g.publisher)}</small><h1>${escape(g.title)}</h1>${g.body.split("\n\n").map(s=>`<p>${escape(s)}</p>`).join("")}<div class="article-source"><small>Official source · Reviewed ${escape(new Date(cat.reviewed+"T12:00:00").toLocaleDateString("en-IN",{day:"numeric",month:"short",year:"numeric"}))}</small>${external(g.publisher,g.url)}</div><button class="primary" data-guide="${g.id}">${icon("spark",17)} Discuss this guide</button></article>`;
}
function notFound(){return title("Page unavailable","Choose a page from the workspace navigation.")}
function opts(active){return '<option value="">All banks</option>'+cat.banks.map(b=>`<option ${b.name===active?"selected":""}>${escape(b.name)}</option>`).join("")}
function renderChat(){
 const c=chat,d=drafts.get(c.id)||{},busy=pending.get(c.id),bank=d.bank??c.bank;
 const msgs=c.turns.map(t=>`<article class="message user"><small>You</small><div>${escape(t.question)}</div></article><article class="message assistant"><small>${icon("spark",15)} FinPath <span>${t.mode==="ai"?"AI answer":"Library answer"}</span></small><div>${escape(t.answer)}</div>${t.sources.length?`<div class="sources">${t.sources.map((s,i)=>external(`[${i+1}] ${s.publisher} Â· ${s.title}`,s.url)).join("")}</div>`:""}</article>`).join("");
 const questions=["How do I open a savings account?","How do I trace a failed UPI payment?","What documents do I need for a home loan?"];
 return `<div class="chat-head"><div><span class="eyebrow">AI ASSISTANT</span><h1>${escape(c.title||"New conversation")}</h1></div>${c.turns.length?`<button class="secondary chat-settings-button" data-settings aria-label="Conversation settings" title="Conversation settings">${icon("panel",16)} Settings</button><button class="secondary" data-export aria-label="Export conversation">${icon("download",16)} Export</button>`:""}</div>
 <div class="chat-body" id="thread">${msgs||(!busy?`<div class="chat-intro"><span class="assistant-orb">${icon("spark",30)}</span><h2>What would you like to know?</h2><p>Ask about an Indian bank, a product or a process.</p><div class="starters">${questions.map(q=>`<button data-prompt="${escape(q)}">${escape(q)} ${icon("corner",14)}</button>`).join("")}</div></div>`:"")}${busy?`<article class="message user"><small>You</small><div>${escape(busy.question)}</div></article><p class="thinking" role="status">Checking banking sources<span>â€¦</span></p>`:""}</div>
 <div class="compose-wrap"><form id="compose"><textarea maxlength="3000" rows="2" aria-label="Banking question" placeholder="Ask a banking questionâ€¦" ${busy?"disabled":""}>${escape(d.text||"")}</textarea><div class="compose-tools"><label>${icon("bank",15)}<select id="scope" aria-label="Bank for this question" ${busy?"disabled":""}>${opts(bank)}</select></label><button class="send" aria-label="Send question" ${busy?"disabled":""}>${icon("send",20)}</button></div></form><small>Keep account numbers, PINs and OTPs private.</small></div>`;
}
function blank(id,bank=""){return {id,title:"",bank,turns:[],revision:0}}
function newChat(bank="",question="",replace=false){
 const id=crypto.randomUUID();drafts.set(id,{bank,text:question});storeDrafts();
 history[replace?"replaceState":"pushState"](null,"",url("chat",id));chat=blank(id,bank);drawRoute(true);
}
function saveDraft(){
 if(!chat||!$("#compose"))return;
 drafts.set(chat.id,{text:$("#compose textarea").value,bank:$("#scope").value});
 storeDrafts();
}
function paintChat(scroll=false){
 $("#main").innerHTML=renderChat();
 if(scroll)requestAnimationFrame(()=>$("#compose")?.scrollIntoView({block:"nearest"}));
}
async function submit(){
 if(!chat||pending.has(chat.id))return;
 saveDraft();const c=chat,d=drafts.get(c.id),q=d.text.trim();
 if(!q){$("#compose textarea").focus();return}
 const old=retries.get(c.id);
 const req=old&&old.question===q&&old.bank===d.bank&&old.revision===c.revision?old:{id:c.id,request:crypto.randomUUID(),revision:c.revision,bank:d.bank,question:q};
 pending.set(c.id,req);retries.set(c.id,req);drafts.set(c.id,{bank:d.bank,text:""});paintChat(true);
 try{
 const saved=await api("/api/turn",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(req)});
 pending.delete(c.id);retries.delete(c.id);drafts.delete(c.id);storeDrafts();
 chats=[saved,...chats.filter(x=>x.id!==c.id)].sort((a,b)=>b.updated.localeCompare(a.updated));side();
 if(route==="chat"&&param===c.id){chat=saved;paintChat(true);$("#compose textarea").focus({preventScroll:true})}
 else if(route==="history"||route==="dashboard")await drawRoute();
 }catch(e){
 pending.delete(c.id);drafts.set(c.id,d);
 if(e.status===409){retries.delete(c.id);chats=await api("/api/chats");if(route==="chat"&&param===c.id)chat=await api("/api/chats/"+c.id)}
 if(route==="chat"&&param===c.id)paintChat(true);notice(e.message);
 }
}
async function drawRoute(prepared=false){
 const seq=++version;toggleDrawer(false);
 let [page,arg=""]=location.hash.slice(1).split("/");
 if(!page)page="dashboard";
 try{arg=decodeURIComponent(arg)}catch{arg=""}
 if(page==="chat"&&!arg){
 const last=sessionStorage.getItem("finpathLastChat");
 if(last&&(chats.some(c=>c.id===last&&!c.archived)||drafts.has(last))){history.replaceState(null,"",url("chat",last));await drawRoute();return}
 newChat("","",true);return
 }
 const changed=route!==page||param!==arg;
 route=page;param=arg;if(changed){searchText="";filter=page==="guides"&&topics[arg]?arg:""}
 side();
 try{
 if(page==="chat"){
 if(!prepared){
 const known=chats.some(c=>c.id===arg);
 const saved=known||(!drafts.has(arg)&&!pending.has(arg))?await api("/api/chats/"+encodeURIComponent(arg)):blank(arg);
 if(seq!==version)return;chat=saved;
 }
 sessionStorage.setItem("finpathLastChat",chat.id);paintChat(chat.turns.length>0);
 }else{
 chat=null;
 $("#main").innerHTML=page==="dashboard"?home():["banks","guides","history"].includes(page)?listing():page==="bank"?bankPage():page==="guide"?guidePage():notFound();
 if($("#items"))updateItems();
 }
 if(changed){document.title=($("#main h1")?.textContent||"Workspace")+" Â· FinPath AI";window.scrollTo(0,0)}
 }catch(e){if(seq===version)$("#main").innerHTML=back("Dashboard","#dashboard")+title("Couldnâ€™t open this page",e.message)}
}
function searchResults(){
 const q=$("#find-input").value.toLowerCase().trim(),rows=[];
 const add=(name,sub,href,i)=>rows.push(`<a class="listrow" href="${href}">${icon(i)}<div><strong>${escape(name)}</strong><small>${escape(sub)}</small></div>${icon("chevron",14)}</a>`);
 if(!q)Object.entries(pages).forEach(([k,[label,i]])=>add(label,"Workspace",url(k),i));
 else{
 cat.banks.filter(b=>(b.name+" "+b.alias).toLowerCase().includes(q)).slice(0,6).forEach(b=>add(b.name,"Bank directory",url("bank",b.name),"bank"));
 chats.filter(c=>c.title.toLowerCase().includes(q)).slice(0,4).forEach(c=>add(c.title,"Chat history",url("chat",c.id),"chat"));
 cat.guides.filter(g=>(g.title+" "+g.terms+" "+g.bank).toLowerCase().includes(q)).slice(0,10).forEach(g=>add(g.title,g.bank||g.category,guideUrl(g),"book"));
 }
 $("#find-results").innerHTML=rows.join("")||'<p class="muted">No matches. Try a bank or product name.</p>';
}
function finder(){$("#find-input").value="";searchResults();$("#finder").showModal();$("#find-input").focus()}
document.addEventListener("click",e=>{
 const b=e.target.closest("a,button");if(!b)return;
 if(b.closest("#find-results"))$("#finder").close();
 if(b.matches("[data-new]"))newChat();
 if(b.matches("[data-bank]"))newChat(b.dataset.bank);
 if(b.matches("[data-guide]")){const g=cat.guides.find(item=>String(item.id)===b.dataset.guide);newChat(g.bank,"Explain "+g.title.toLowerCase()+(g.bank?" at "+g.bank:"")+".")}
 if(b.classList.contains("skip")){e.preventDefault();$("#main").focus()}
 if(b.matches("[data-prompt]")){$("#compose textarea").value=b.dataset.prompt;submit()}
 if(b.matches("[data-settings]")&&chat){$("#chat-title").value=chat.title;$("#archive-chat").checked=!!chat.archived;$("#chat-settings").showModal()}
 if(b.id==="cancel-settings")$("#chat-settings").close();
 if(b.matches("[data-export]")&&chat){
 const a=document.createElement("a"),object=URL.createObjectURL(new Blob([JSON.stringify(chat,null,2)],{type:"application/json"}));a.href=object;a.download=`finpath-${chat.id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(object),1000)
 }
 if(b.matches("[data-search]"))finder();
 if(b.id==="menu"||b.id==="scrim")toggleDrawer(!drawer);
 if(b.id==="close-find")$("#finder").close();
});
document.addEventListener("input",e=>{
 if(e.target.id==="list-search"){searchText=e.target.value;updateItems()}
 if(e.target.id==="find-input")searchResults();
 if(e.target.matches("#compose textarea"))saveDraft();
});
document.addEventListener("change",e=>{if(e.target.id==="list-filter"){filter=e.target.value;updateItems()}if(e.target.id==="scope")saveDraft()});
$("#settings-form").addEventListener("submit",async e=>{
 e.preventDefault();const c=chat;if(!c)return;
 try{
 const saved=await api("/api/chat-settings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id:c.id,title:$("#chat-title").value,archived:$("#archive-chat").checked})});
 chats=chats.map(item=>item.id===saved.id?saved:item);chat=saved;$("#chat-settings").close();side();
 if(saved.archived){location.hash="history"}else{paintChat();document.title=saved.title+" · FinPath AI"}notice("Conversation updated");
 }catch(error){notice(error.message)}
});
document.addEventListener("submit",e=>{if(e.target.id==="compose"){e.preventDefault();submit()}});
document.addEventListener("keydown",e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"&&cat){e.preventDefault();if($("#finder").open)$("#finder").close();else finder()}
 if(e.key==="Escape"&&drawer)toggleDrawer(false);
 if(e.target.matches("#compose textarea")&&e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit()}
});
window.addEventListener("hashchange",()=>{if(cat)drawRoute()});
async function init(){
 try{[cat,chats]=await Promise.all([api("/api/catalog"),api("/api/chats")]);await drawRoute()}
 catch(e){$("#main").innerHTML=title("Workspace unavailable",e.message)+`<a class="secondary" href="/">Reload workspace</a>`}
}
init();

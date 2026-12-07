"use strict";
const $ = id => document.getElementById(id);
const create = (tag, text, css) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (css) el.className = css;
  return el;
};
const action = (label, handler, css = "text-btn") => {
  const button = create("button", label, css);
  button.type = "button";
  button.addEventListener("click", handler);
  return button;
};
let entries = [];
try { entries = JSON.parse(sessionStorage.getItem("dsh-readme-session") || "[]"); } catch {}
let busy = false;
let ready = false;
const form = $("composer"), question = $("question"), result = $("result");
function save() {
  $("count").textContent = entries.length;
  try { sessionStorage.setItem("dsh-readme-session", JSON.stringify(entries)); }
  catch { $("notice").hidden = false; $("notice").textContent = "Session storage is full. Export your notes before closing this page."; }
}
function syncAsk() { $("ask").disabled = busy || !ready || !question.value.trim(); }
async function health() {
  try {
    const r = await fetch("/api/status", {cache:"no-store"});
    const {state} = await r.json();
    ready = state === "ready";
    $("health").textContent = ready ? "Ready" : state === "warming" ? "Warming up" : "Host unavailable";
  } catch { ready = false; $("health").textContent = "Reconnecting"; }
  form.classList.toggle("ready", ready); syncAsk();
}
async function loadExamples() {
  try {
    const r = await fetch("/api/examples");
    if (!r.ok) throw new Error();
    (await r.json()).forEach(item => {
      const b = action("", () => {
        question.value = item.question; question.focus(); resizeInput(); syncAsk();
      }, "example");
      b.append(create("strong", item.title), create("small", item.kind), create("span", "+", "pick"));
      b.title = item.question;
      $("examples").append(b);
    });
  } catch { $("examples").textContent = "Examples could not load. Refresh to try again."; }
}
function resizeInput() {
  question.style.height = "auto";
  question.style.height = Math.min(280, question.scrollHeight) + "px";
}
function home(clear = true) {
  if (busy) return;
  $("session").close(); $("landing").hidden = false; result.hidden = true;
  $("desk").classList.remove("with-source");
  if (clear) { question.value = ""; $("notice").hidden = true; }
  question.focus(); resizeInput(); syncAsk(); window.scrollTo(0, 0);
}
function citeNumbers(raw) {
  return raw.slice(1,-1).split(/[,，、]/).flatMap(piece => {
    const [a,b] = piece.trim().split(/\s*[-–]\s*/).map(Number);
    return b >= a && b - a <= 20 ? Array.from({length:b-a+1}, (_,i)=>a+i) : [a];
  });
}
function safeLink(value) {
  try { const u = new URL(value); return u.protocol === "https:" && u.hostname === "github.com" ? u.href : null; }
  catch { return null; }
}
function showSource(entry, n, trigger) {
  const source = entry.sources.find(item => item.cite === n);
  if (!source) return;
  document.querySelectorAll(".cite").forEach(b=>b.classList.toggle("selected", b.dataset.cite === String(n)));
  $("desk").classList.add("with-source");
  const panel = $("evidence"); panel.hidden = false; panel.replaceChildren();
  const head = create("div", undefined, "evidence-head");
  const close = action("Close", () => {
    panel.hidden = true; $("desk").classList.remove("with-source");
    document.querySelectorAll(".cite.selected").forEach(b=>b.classList.remove("selected"));
    trigger.focus();
  });
  head.append(create("span", "README excerpt ["+n+"]", "eyebrow"), close);
  panel.append(head, create("h3", source.repo), create("p", source.heading_path || "README"),
    create("pre", source.quote, "quote"));
  const link = safeLink(source.url);
  if (link) {
    const a = create("a", "Open on GitHub"); a.href = link; a.target = "_blank"; a.rel = "noopener noreferrer";
    panel.append(a, create("div", source.commit_sha ? "Commit " + source.commit_sha.slice(0,10) : "Current HEAD · excerpt from frozen snapshot", "meta"));
  }
  panel.focus({preventScroll:true});
  if (window.matchMedia("(max-width:800px)").matches) panel.scrollIntoView({block:"start"});
}
function citation(entry, n) {
  const b = action("["+n+"]", () => showSource(entry, n, b), "cite");
  b.dataset.cite = n; b.setAttribute("aria-label","Read source "+n);
  return b;
}
function inline(parent, line, entry) {
  const tokens = /(`[^`\n]+`|\*\*[^*\n]+\*\*|[\[【]\s*\d+(?:\s*[-–,，、]\s*\d+)*\s*[\]】])/g;
  let start = 0;
  for (const match of line.matchAll(tokens)) {
    parent.append(line.slice(start,match.index));
    const part = match[0];
    if (part.startsWith("`")) parent.append(create("code",part.slice(1,-1)));
    else if (part.startsWith("**")) {
      const strong = create("strong"); inline(strong,part.slice(2,-2),entry); parent.append(strong);
    } else {
      for (const n of citeNumbers(part)) {
        parent.append(entry.sources.some(s=>s.cite===n) ? citation(entry,n) : create("span","["+n+" · source unavailable]"));
      }
    }
    start = match.index + part.length;
  }
  parent.append(line.slice(start));
}
function renderAnswer(body, entry) {
  let list = null, code = null;
  for (const line of (entry.answer || "No answer was generated from the retrieved evidence.").split(/\r?\n/)) {
    if (/^\s*```/.test(line)) {
      if (code) { code = null; } else { code = create("pre"); body.append(code); }
      list = null; continue;
    }
    if (code) { code.append(line+"\n"); continue; }
    if (!line.trim()) { list = null; continue; }
    const bullet = line.match(/^\s*([-*]|\d+[.)])\s+(.*)/);
    if (bullet) {
      const type = /^\d/.test(bullet[1]) ? "ol" : "ul";
      if (list?.localName !== type) { list = create(type); body.append(list); }
      const li = create("li"); inline(li,bullet[2],entry); list.append(li);
    } else {
      list = null;
      const heading = /^#{1,6}\s+/.test(line);
      const el = create(heading ? "h3" : "p"); inline(el,line.replace(/^#{1,6}\s+/,""),entry); body.append(el);
    }
  }
}
function showResult(entry) {
  $("session").close(); $("landing").hidden = true; result.hidden = false; result.replaceChildren();
  $("desk").classList.remove("with-source");
  const head = create("div",undefined,"result-head");
  head.append(create("div","Your question","eyebrow"),action("New question",()=>home()));
  result.append(head,create("h2",entry.question,"asked"));
  const layout = create("div",undefined,"layout"), main = create("article",undefined,"response");
  const body = create("div",undefined,"answer-body"); renderAnswer(body,entry);
  main.append(create("h3","Answer","eyebrow"), body);
  if (entry.finish === "length") main.append(create("p","Output limit reached. This answer may be incomplete.","feedback"));
  const sources = create("div",undefined,"source-list");
  sources.append(create("strong",entry.sources.length ? "Sources" : "No sources cited"));
  for (const s of entry.sources) sources.append(citation(entry,s.cite));
  main.append(sources,create("div",(entry.elapsed/1000).toFixed(1)+" s round trip · "+entry.model,"meta"));
  const evidence = create("aside",undefined,"evidence"); evidence.id = "evidence"; evidence.tabIndex = -1;
  evidence.hidden = true; evidence.setAttribute("aria-label","Source excerpt");
  layout.append(main,evidence); result.append(layout); window.scrollTo(0,0);
}
form.addEventListener("submit",async event=>{
  event.preventDefault(); const q = question.value.trim();
  if (busy || !q || !ready) return;
  busy = true; syncAsk(); question.readOnly = true; $("open-session").disabled = true;
  const start = performance.now(), notice = $("notice"); notice.hidden = false;
  const update = ()=>{notice.textContent = "Answering on the GPU · "+Math.floor((performance.now()-start)/1000)+" s";};
  update(); const timer = setInterval(update,1000);
  try {
    const res = await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q})});
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "The request failed. Please retry.");
    const entry = {...data, elapsed:performance.now()-start, at:new Date().toISOString(), note:""};
    entries.push(entry); save(); showResult(entry);
  } catch (error) { notice.textContent = error instanceof SyntaxError || error instanceof TypeError ? "The host connection was interrupted. Please retry." : error.message; }
  finally { clearInterval(timer); busy = false; question.readOnly = false; $("open-session").disabled = false; syncAsk(); }
});
function openSession() {
  const history = $("history"); history.replaceChildren();
  if (!entries.length) history.append(create("p","Your questions and answers will appear here."));
  entries.forEach((entry,i)=>{
    const row = action((i+1)+". "+entry.question,()=>showResult(entry),"history-row");
    const label = create("label","Observation","history-note"); label.style.display = "block";
    const input = create("textarea"); input.rows = 2; input.value = entry.note || ""; input.placeholder = "Optional notes";
    input.oninput = ()=>{entry.note = input.value; save();}; label.append(input); history.append(row,label);
  });
  $("export").disabled = !entries.length; $("session").showModal();
}
$("export").onclick = ()=>{
  const report = entries.map((e,i)=>[
    "## "+(i+1)+". "+e.question,e.answer,"### Sources",
    ...e.sources.map(s=>"["+s.cite+"] "+s.repo+" — "+s.heading_path+"\n"+(s.url || "")+"\n\n"+s.quote),
    "Round trip "+(e.elapsed/1000).toFixed(1)+" s · "+e.at,
    e.model+" @ "+e.revision+" · "+e.config+" · finish "+e.finish,"Observation: "+(e.note || "—")
  ].join("\n\n")).join("\n\n---\n\n");
  const url = URL.createObjectURL(new Blob(["# DSH README session\n\n",report],{type:"text/markdown;charset=utf-8"}));
  const a = create("a"); a.download = "dsh-readme-session.md"; a.href = url; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$("home").onclick = ()=>home(); $("open-session").onclick = openSession;
$("close-session").onclick = ()=>$("session").close();
question.oninput = ()=>{resizeInput(); syncAsk();};
question.onkeydown = e=>{if(e.key === "Enter" && !e.shiftKey && !e.isComposing){e.preventDefault();form.requestSubmit();}};
save(); loadExamples(); health(); setInterval(health,6000);

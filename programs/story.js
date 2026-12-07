// Shared by the end-result pages: numbers, stage bars, timelines.
const $=s=>document.querySelector(s), f=n=>Math.round(n).toLocaleString(), x=n=>(n<10?n.toFixed(1):Math.round(n))+"×",
  pct=n=>(n*100<10?(n*100).toFixed(1):Math.round(n*100))+"%", sum=o=>Object.values(o).reduce((a,b)=>a+b,0);
const STAGE={F:"Fetch",D:"Decode",R:"Request operands",W:"Wait for memory",Q:"Queued for the ALUs",X:"Execute",U:"Update",I:"Idle",".":"Done, waiting for a block"};
const ORDER="FDRWQXUI.";
const col=k=>getComputedStyle(document.documentElement).getPropertyValue("--"+(k=="."?"dot":k)).trim();
// merge the launches of one record (e.g. hidden + scores) into one set of totals
function merge(rec){const o={clocks:0,alu:0,stages:{}};for(const r of Object.values(rec)){if(!r||!r.stages)continue;o.clocks+=r.clocks;o.alu+=r.alu;
 for(const[k,v]of Object.entries(r.stages))o.stages[k]=(o.stages[k]||0)+v}return o}
function bar(st,big,scale=1){const t=sum(st.stages);
 return`<div class="bar${big?" big":""}" style="width:${scale*100}%">${ORDER.split("").filter(k=>st.stages[k]).map(k=>
  `<span title="${STAGE[k]}: ${pct(st.stages[k]/t)}" style="width:${st.stages[k]/t*100}%;background:${col(k)}"></span>`).join("")}</div>`+
  (big?`<div class="legend">${ORDER.split("").filter(k=>st.stages[k]/t>.01).map(k=>`<span><i style="background:${col(k)}"></i>${STAGE[k]} ${pct(st.stages[k]/t)}</span>`).join("")}</div>`:"")}
function legend(){return ORDER.split("").map(k=>`<span><i style="background:${col(k)}"></i>${STAGE[k]}</span>`).join("")}
function timeline(name,r){const n=r.alu_window.length,g=`grid-template-columns:repeat(${n},1fr)`,
  done=r.window.reduce((a,w)=>a+[...w].filter(c=>c=="U").length,0),math=[...r.alu_window].filter(c=>c=="1").length;
 return`<div class="tl"><div class="h"><b>${name}</b><span class="mute">clocks ${f(r.start)}–${f(r.start+n-1)}: ${done} instructions finished, ALUs did arithmetic on ${math} of ${n}</span></div>
 ${r.window.map((w,i)=>`<div class="row"><span class="lab">${r.window.length>1?"warp "+i:"core 0"}</span><div class="cells" style="${g}">${[...w].map(k=>`<span style="background:${col(k)}"></span>`).join("")}</div></div>`).join("")}
 <div class="row"><span class="lab">ALUs</span><div class="cells alu" style="${g}">${[...r.alu_window].map(k=>`<span style="background:${k=="1"?col("X"):"#f1f1f3"}"></span>`).join("")}</div></div></div>`}
// a box-and-arrow helper for the architecture pictures
function box(x0,y0,w,h,t,sub,fill="#fff",stroke="#c9c9ce"){return`<rect x="${x0}" y="${y0}" width="${w}" height="${h}" rx="6" fill="${fill}" stroke="${stroke}"/>
 <text x="${x0+w/2}" y="${y0+(sub?h/2-3:h/2+5)}" text-anchor="middle" font-size="13.5" font-weight="600">${t}</text>${sub?`<text x="${x0+w/2}" y="${y0+h/2+14}" text-anchor="middle" font-size="11.5" fill="#6e6e73">${sub}</text>`:""}`}
function arrow(x1,y1,x2,y2,t){return`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#8a8a90" stroke-width="1.4" marker-end="url(#ah)"/>`+
 (t?`<text x="${(x1+x2)/2}" y="${(y1+y2)/2-6}" text-anchor="middle" font-size="11.5" fill="#6e6e73">${t}</text>`:"")}
const DEFS=`<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#8a8a90"/></marker></defs>`;
// ---- modules: every module opens with its end state, where it sits, new words, what you need,
// then worked examples and common mistakes.
function mapStrip(groups,on,done){return`<div class="map">${groups.map(([g,items])=>`<span class="grp">${g}</span>`+items.map(i=>
 `<span class="chip ${on.includes(i)?"on":done.includes(i)?"done":""}">${i}</span>`).join('<span class="sep">→</span>')).join('<span class="sep" style="margin:0 6px">|</span>')}</div>`}
function module(m,groups){const done=m.done||[];
 return`<section class="mod" id="m${m.n}"><h2><span class="n">${m.n}</span>${m.title}${m.ver?`<span class="ver">${m.ver}</span>`:""}</h2>
 ${mapStrip(groups,m.map,done)}
 <div class="end"><div class="lbl">End state of this module</div><div class="big">${m.end}</div>${m.endfig||""}</div>
 ${m.why?`<p>${m.why}</p>`:""}
 ${m.ctx?`<div class="ctx"><div class="lbl">Context</div>${m.ctx.map(([k,v])=>`<div class="k">${k}</div><div>${v}</div>`).join("")}</div>`:""}
 <div class="two"><div class="box"><div class="lbl">New words</div><dl>${m.words.map(([w,d])=>`<dt>${w}</dt><dd>${d}</dd>`).join("")}</dl></div>
 <div class="box"><div class="lbl">What you need at this step</div><ul>${m.need.map(s=>`<li>${s}</li>`).join("")}</ul></div></div>
 ${m.examples.map((e,i)=>`<div class="ex"><div class="lbl">Worked example ${i+1}: ${e[0]}</div>${e[1]}</div>`).join("")}
 <div class="mis"><div class="lbl">Common mistakes</div><ul>${m.mistakes.map(([a,b])=>`<li><b>${a}</b> ${b}</li>`).join("")}</ul></div>
 </section>`}
// one instruction's life: the clocks from one Update to the next, on warp 0
function oneInstr(w){const s=w.indexOf("U"),e=w.indexOf("U",s+1);return w.slice(s+1,e+1)}
function instrStrip(s){return`<span class="instr">${[...s].map(k=>`<span style="background:${col(k)}">${k}</span>`).join("")}</span>`}
// teaching modules: problem first, then the idea in full sentences
function warpCPI(s){return(sum(s.stages)-(s.stages.I||0)-(s.stages["."]||0))/(s.stages.U||1)}
function aluWait(s){return(s.stages.Q||0)/(s.stages.U||1)-1}
function lesson(m,groups){const done=m.done||[];
 return`<section class="mod" id="m${m.n}"><h2><span class="n">${m.n}</span>${m.title}${m.ver?`<span class="ver">${m.ver}</span>`:""}</h2>
 ${mapStrip(groups,m.map,done)}
 <div class="end"><div class="lbl">By the end of this module</div><div class="big">${m.end}</div>${m.endfig||""}</div>
 <h4>The problem</h4><p>${m.problem}</p>
 <h4>The idea</h4>${m.idea.map(p=>`<p>${p}</p>`).join("")}
 ${m.try?`<div class="try"><div class="lbl">Your turn</div><ol>${m.try.steps.map(s=>`<li>${s}</li>`).join("")}</ol><div class="lbl">Passing looks like this</div><pre>${m.try.pass}</pre></div>`:""}
 ${(m.examples||[]).map((e,i)=>`<div class="ex"><div class="lbl">Worked example ${i+1}: ${e[0]}</div>${e[1]}</div>`).join("")}
 ${m.try?"":`<div class="two"><div class="box"><div class="lbl">New words</div><p style="margin:0">${m.words.join(" · ")}</p></div>
 <div class="box"><div class="lbl">What you need at this step</div><ul>${m.need.map(s=>`<li>${s}</li>`).join("")}</ul></div></div>`}
 ${m.mistakes?`<div class="mis"><div class="lbl">If it goes wrong</div><ul>${m.mistakes.map(([a,b])=>`<li><b>${a}</b> ${b}</li>`).join("")}</ul></div>`:""}
 </section>`}

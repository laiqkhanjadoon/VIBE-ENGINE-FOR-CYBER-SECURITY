// VibeEngine CyberPath Arena: themes, 3D scene and workspace logic in one file.
(()=>{
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=(u,b)=>fetch(u,{method:b?'POST':'GET',headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined}).then(r=>r.json()).catch(()=>({ok:false,error:'Cannot reach the server.'}));
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const pct=x=>(x*100).toFixed(1)+'%';
let SC=null;

// ---- themes (remembered in localStorage) ----
const TH=['noir','cobalt','matrix','crimson','porcelain','sand'];
function setTheme(t){document.documentElement.dataset.theme=t;localStorage.setItem('ve-theme',t);SC&&SC.recolor()}
const ts=$('#theme');
if(ts){TH.forEach(t=>ts.add(new Option(t[0].toUpperCase()+t.slice(1),t)));ts.value=document.documentElement.dataset.theme;ts.onchange=()=>setTheme(ts.value)}

// ---- 3D scene: nodes as shapes coloured by risk, edges as lines ----
const ZY={internet:7,dmz:2.5,internal:-2,secure:-6.5};
const GEO={internet:new THREE.SphereGeometry(.9,16,16),firewall:new THREE.OctahedronGeometry(1),router:new THREE.IcosahedronGeometry(.85),
 switch:new THREE.IcosahedronGeometry(.7),server:new THREE.BoxGeometry(1.2,1.2,1.2),database:new THREE.CylinderGeometry(.7,.7,1.3,16),
 workstation:new THREE.BoxGeometry(1.1,.7,1.1),iot:new THREE.TetrahedronGeometry(.95)};
const rc=r=>new THREE.Color().setHSL((1-r/10)*.33,.8,.5);
const MARK={visit:['--accent',1.2],back:['--accent2',1.2],path:['#22c55e',1.5],shield:['#38bdf8',1.5],start:['#ffffff',1.6],goal:['#ff3b6b',1.6]};
function label(t){const c=document.createElement('canvas');c.width=256;c.height=48;const x=c.getContext('2d');x.font='bold 24px sans-serif';x.textAlign='center';x.fillStyle=css('--ink');x.fillText(t,128,32);
 const s=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(c),transparent:true,depthWrite:false}));s.scale.set(5,.94,1);return s}

class Scene{
 constructor(el,o={}){this.o=o;this.r=new THREE.WebGLRenderer({antialias:true,alpha:true});this.r.setPixelRatio(Math.min(devicePixelRatio,2));el.appendChild(this.r.domElement);
  this.s=new THREE.Scene();this.c=new THREE.PerspectiveCamera(55,1,.1,300);this.g=new THREE.Group();this.s.add(this.g);
  this.s.add(new THREE.AmbientLight(0xffffff,.8));const L=new THREE.PointLight(0xffffff,.9);L.position.set(12,20,18);this.s.add(L);
  this.ry=0;this.rx=.25;this.d=o.d||28;this.nodes={};this.bm=[];this.mx=0;this.my=0;this.drag=null;this.el=el;
  const cv=this.r.domElement,ray=new THREE.Raycaster(),m=new THREE.Vector2();
  cv.addEventListener('pointerdown',e=>{this.drag={x:e.clientX,y:e.clientY,moved:false};cv.setPointerCapture(e.pointerId)});
  cv.addEventListener('pointermove',e=>{const d=this.drag;if(!d)return;const dx=e.clientX-d.x,dy=e.clientY-d.y;if(Math.abs(dx)+Math.abs(dy)>3)d.moved=true;
   this.ry+=dx*.008;this.rx=Math.max(-1.2,Math.min(1.2,this.rx+dy*.006));d.x=e.clientX;d.y=e.clientY});
  cv.addEventListener('pointerup',e=>{const d=this.drag;this.drag=null;if(d&&!d.moved&&o.pick){const b=cv.getBoundingClientRect();
   m.set((e.clientX-b.left)/b.width*2-1,-(e.clientY-b.top)/b.height*2+1);ray.setFromCamera(m,this.c);
   const h=ray.intersectObjects(Object.values(this.nodes).map(n=>n.mesh))[0];if(h)o.pick(h.object.userData.id)}});
  cv.addEventListener('wheel',e=>{e.preventDefault();this.d=Math.max(10,Math.min(60,this.d+e.deltaY*.02))},{passive:false});
  if(o.parallax)addEventListener('pointermove',e=>{this.mx=e.clientX/innerWidth-.5;this.my=e.clientY/innerHeight-.5});
  new ResizeObserver(()=>this.resize()).observe(el);this.resize();this.loop();}
 resize(){const w=this.el.clientWidth||300,h=this.el.clientHeight||300;this.r.setSize(w,h);this.c.aspect=w/h;this.c.updateProjectionMatrix()}
 loop=()=>{requestAnimationFrame(this.loop);if(!this.drag&&!matchMedia('(prefers-reduced-motion:reduce)').matches)this.ry+=this.o.spin??.002;
  this.g.rotation.set(this.rx+this.my*.3,this.ry+this.mx*.4,0);this.c.position.z=this.d;
  for(const n of Object.values(this.nodes)){const k=n.mesh.scale.x+(n.ts-n.mesh.scale.x)*.15;n.mesh.scale.setScalar(k)}this.r.render(this.s,this.c)};
 clear(){while(this.g.children.length)this.g.remove(this.g.children[0]);this.nodes={};this.bm=[]}
 build(nodes,edges){this.last=[nodes,edges];this.clear();const by={};nodes.forEach(n=>(by[n.zone]=by[n.zone]||[]).push(n));
  Object.entries(by).forEach(([z,a])=>{const R=Math.max(3,a.length*1.15);a.forEach((n,i)=>{const t=i/a.length*Math.PI*2+z.length;n.p=new THREE.Vector3(Math.cos(t)*R,ZY[z]??0,Math.sin(t)*R)})});
  nodes.forEach(n=>{const col=rc(n.risk),mat=new THREE.MeshStandardMaterial({color:col,emissive:col,emissiveIntensity:.35,roughness:.4}),mesh=new THREE.Mesh(GEO[n.type]||GEO.server,mat);
   mesh.position.copy(n.p);mesh.userData.id=n.id;this.g.add(mesh);const sp=label(n.label);sp.position.copy(n.p).add(new THREE.Vector3(0,1.3,0));this.g.add(sp);
   this.nodes[n.id]={mesh,mat,n,ts:1,base:col}});
  const pts=[];edges.forEach(e=>pts.push(this.nodes[e.source].n.p,this.nodes[e.target].n.p));
  this.g.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:css('--mute'),transparent:true,opacity:.55})))}
 recolor(){this.last&&this.build(...this.last)}
 mark(id,k){const n=this.nodes[id];if(!n)return;const[c,s]=MARK[k];n.mat.emissive.set(c[0]=='-'?css(c):c);n.mat.emissiveIntensity=.9;n.ts=s}
 reset(){this.stop();this.bm.forEach(b=>this.g.remove(b));this.bm=[];Object.values(this.nodes).forEach(n=>{n.mat.emissive.copy(n.base);n.mat.emissiveIntensity=.35;n.ts=1})}
 stop(){clearInterval(this.tid)}
 beam(a,b){const d=new THREE.Vector3().subVectors(b,a),m=new THREE.Mesh(new THREE.CylinderGeometry(.1,.1,d.length(),6),new THREE.MeshBasicMaterial({color:0x22c55e}));
  m.position.copy(a).addScaledVector(d,.5);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());this.g.add(m);this.bm.push(m)}
 // replay the visit order node by node, then light up the final path
 replay(order,sides,path,ms,keep=[]){this.reset();keep.forEach(([i,k])=>this.mark(i,k));let i=0;
  this.tid=setInterval(()=>{if(i<order.length){this.mark(order[i],sides&&sides[i]==='b'?'back':'visit');i++;return}
   this.stop();path.forEach(id=>this.mark(id,'path'));for(let k=0;k<path.length-1;k++)this.beam(this.nodes[path[k]].n.p,this.nodes[path[k+1]].n.p)},ms)}
}

// if WebGL is off the 3D view is replaced by a message and every other feature still works
function makeScene(el,o){try{return new Scene(el,o)}catch(e){el.innerHTML='<p class="mute" style="padding:20px;position:relative">3D view unavailable: WebGL is turned off in this browser. Everything else still works.</p>';return new Proxy({},{get:()=>()=>{}})}}

// ---- front page ----
if($('#hero')){SC=makeScene($('#hero'),{parallax:1,spin:.003,d:30});
 api('/api/presets/campus').then(r=>api('/api/analyze',{network:r.network})).then(a=>a.ok&&SC.build(a.nodes,a.edges))}

// ---- workspace ----
if($('#view')){
let net,A,SCN=[],tab='attack',blue=new Set(),aiPick=[];
const out=h=>$('#out').innerHTML=h,sel=(id,items,v)=>{const e=$(id);e.innerHTML='';items.forEach(([val,t])=>e.add(new Option(t,val)));if(v)e.value=v};
const base=()=>({network:net,start:$('#start').value,goal:$('#goal').value});
SC=makeScene($('#view'),{pick:id=>tab==='rvb'?toggle(id):inspect(id)});

async function refresh(keep){const a=await api('/api/analyze',{network:net});if(!a.ok){out(`<p class="bad">${esc(a.error)}</p>`);return false}
 const ps=$('#start').value,pg=$('#goal').value;A=a;
 SC.build(A.nodes,A.edges);const ids=A.nodes.map(n=>[n.id,n.label]),has=i=>ids.some(x=>x[0]===i);
 sel('#start',ids,keep&&has(ps)?ps:A.start);sel('#goal',ids,keep&&has(pg)?pg:A.goal);blue.clear();['#la','#lb','#del'].forEach(i=>sel(i,ids));
 const s=await api('/api/scenarios',{network:net});SCN=s.scenarios||[];sel('#scn',SCN.map(x=>[x.key,x.name]));
 const c=A.summary.risk_counts;out(`<h3>Network scan</h3><p>${A.summary.total_findings} flaws found. <span class="bad">${c.critical} critical</span>, ${c.high} high, ${c.medium} medium, ${c.low} low.</p>
 ${A.network_findings.map(f=>`<div class="f"><b>${esc(f.title)}</b><br>${esc(f.fix)}</div>`).join('')}
 <h3>Choke points</h3><p class="mute">Removing these hurts an attacker most.</p>${A.chokepoints.map(k=>`<p>${esc(k.label)}: ${k.cut?'<span class="bad">cuts the path</span>':'+'+k.extra_cost+' cost'}</p>`).join('')||'<p class="mute">None.</p>'}`);return true}
function inspect(id){const n=A.nodes.find(x=>x.id===id);$('#insp').innerHTML=`<h3>${esc(n.label)}</h3><p class="mute">${esc(n.type)} in ${esc(n.zone)}, ${esc(n.os)}. Risk <b>${n.risk}</b> (${n.risk_label}).</p>`+
 (n.findings.map(f=>`<div class="f"><b>${esc(f.title)}</b> <span class="tag">${f.severity}</span><br><span class="mute">${esc(f.tactic)}</span><br>Fix: ${esc(f.fix)}</div>`).join('')||'<p class="ok">No known flaws.</p>')}
function toggle(id){const n=A.nodes.find(x=>x.id===id),max=+$('#bud').value;
 if(id===$('#start').value||id===$('#goal').value||n.type==='internet')return;
 if(blue.has(id)){blue.delete(id);SC.reset();blue.forEach(b=>SC.mark(b,'shield'))}else if(blue.size<max){blue.add(id);SC.mark(id,'shield')}
 $('#insp').innerHTML=`<p>Shielded: ${[...blue].map(i=>esc(A.nodes.find(x=>x.id===i).label)).join(', ')||'none yet'} (${blue.size} of ${max})</p>`}
const ends=()=>[[$('#start').value,'start'],[$('#goal').value,'goal']];
function show(x,ms=130){SC.replay(x.visited_order,x.visited_sides,x.path,ms,ends())}

$('#scn').onchange=()=>{const s=SCN.find(x=>x.key===$('#scn').value);if(s){$('#start').value=s.start;$('#goal').value=s.goal}};
$('#run').onclick=async()=>{const r=await api('/api/search',{...base(),algorithm:$('#alg').value,weight:+$('#w').value,depth_limit:+$('#dl').value});
 if(!r.ok)return out(`<p class="bad">${esc(r.error)}</p>`);const x=r.result;show(x);
 out(`<h3>${esc(x.label)}</h3>`+(x.found?`<p>Attack path: ${x.path.map(i=>esc(A.nodes.find(n=>n.id===i).label)).join(' then ')}</p><p>Cost <b>${x.cost}</b>, ${x.hops} hops, ${x.nodes_expanded} machines explored, ${x.time_ms} ms.</p>`:`<p class="bad">No path found${x.cutoff?'. The depth limit cut the search short, so try a higher limit.':'.'}</p>`)+
 (x.meeting_node?`<p>The two searches met at ${esc(A.nodes.find(n=>n.id===x.meeting_node).label)}.</p>`:'')+
 (r.admissibility?`<p class="${r.admissibility.admissible?'ok':'bad'}">Heuristic is ${r.admissibility.admissible?'admissible: it never overestimates the true cost.':'not admissible with this weight, so A star may miss the cheapest path.'}</p>`:''))};
$('#story').onclick=async()=>{const r=await api('/api/attack',base());if(!r.ok)return out(`<p class="bad">${esc(r.error)}</p>`);
 SC.replay(r.path,null,r.path,700,[]);
 out(`<h3>Attack story</h3><p>Chance of getting through unseen: <b>${pct(r.win_chance)}</b>. Out of ${r.runs} tries: ${pct(r.outcomes.success)} succeed, ${pct(r.outcomes.caught)} are caught, ${pct(r.outcomes.failed)} fail.</p>
 <ol class="st">${r.steps.map(s=>`<li>${esc(s.text)}<br><span class="mute">${esc(s.tactic)}. Success ${pct(s.success_chance)}, detected ${pct(s.detect_chance)}.</span><br>Fix: ${esc(s.fix)}</li>`).join('')}</ol>
 <p>Example run: <b>${r.example.result==='success'?'attacker succeeded':r.example.result==='caught'?'attacker was caught':'attack failed'}</b>.</p>`)};
$('#race').onclick=async()=>{const r=await api('/api/race',{...base(),weight:+$('#w').value,depth_limit:+$('#dl').value});if(!r.ok)return out(`<p class="bad">${esc(r.error)}</p>`);window.RACE=r.results;
 const b=r.badges,tag=a=>Object.entries(b).filter(([,v])=>v===a).map(([k])=>`<span class="tag">${k.replace('_',' ')}</span>`).join(' ');
 out(`<h3>Algorithm race</h3><p class="mute">Cheapest possible cost: ${r.optimal_cost}. Click a row to replay.</p><table><tr><th>Algorithm</th><th>Cost</th><th>Hops</th><th>Seen</th></tr>
 ${r.results.map((x,i)=>`<tr data-i="${i}"><td>${esc(x.label)}<br>${tag(x.algorithm)}</td><td class="${x.optimal?'ok':'bad'}">${x.found?x.cost:'none'}</td><td>${x.hops??'-'}</td><td>${x.nodes_expanded}</td></tr>`).join('')}</table>`);
 $$('tr[data-i]').forEach(t=>t.onclick=()=>show(RACE[+t.dataset.i]))};
$('#rvb').onclick=async()=>{const r=await api('/api/redblue',{...base(),shield:[...blue],budget:+$('#bud').value});if(!r.ok)return out(`<p class="bad">${esc(r.error)}</p>`);
 aiPick=r.ai.shielded;$('#ai').disabled=false;const v={blue:'Blue holds the line',red:'Red breaks through',draw:'Too close to call'}[r.verdict],nm=i=>esc(A.nodes.find(n=>n.id===i).label);
 SC.replay(r.after.path,null,r.after.path,500,[...blue].map(i=>[i,'shield']));
 out(`<h3>${v}</h3><p>Attacker success without defence: <b>${pct(r.before.win_chance)}</b><br>With your shields: <b>${pct(r.after.win_chance)}</b></p>
 <p>Your score against the hill climbing AI: <b>${r.score_vs_ai===null?'n/a':r.score_vs_ai+'%'}</b></p><p class="mute">AI would shield: ${r.ai.shielded.map(nm).join(', ')} (attacker chance ${pct(r.ai.after.win_chance)}).</p>`)};
$('#ai').onclick=()=>{blue=new Set(aiPick);SC.reset();blue.forEach(b=>SC.mark(b,'shield'))};

// ---- builder: add machines and links, remove machines, Nmap import, JSON save and load ----
const slug=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_|_$/g,'')||'machine';
const parseSvc=t=>t.split('\n').map(l=>l.trim().split(/\s+/)).filter(p=>/^\d+$/.test(p[0])).map(p=>{const v=p.length>3&&/^\d/.test(p[p.length-1])?p[p.length-1]:'';return{port:+p[0],name:p[1]||'',product:p.slice(2,v?-1:undefined).join(' '),version:v}});
const readFile=f=>new Promise(r=>{const x=new FileReader();x.onload=()=>r(x.result);x.readAsText(f)});
const dl=(name,text,type)=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
async function edit(fn){const snap=JSON.stringify(net);fn();if(!await refresh(true))net=JSON.parse(snap)} // bad edits are undone
$('#addn').onclick=()=>{const label=$('#nl').value.trim();if(!label)return out('<p class="bad">Give the machine a name first.</p>');
 let id=slug(label),k=2;while(net.nodes.some(n=>n.id===id))id=slug(label)+'_'+k++;
 edit(()=>net.nodes.push({id,label,type:$('#nt').value,zone:$('#nz').value,os:'',value:+$('#nv').value||5,patch_days:+$('#np').value||0,default_creds:$('#nc').checked,services:parseSvc($('#ns').value)}));$('#nl').value=''};
$('#addl').onclick=()=>{const a=$('#la').value,b=$('#lb').value;if(a===b)return out('<p class="bad">Pick two different machines.</p>');edit(()=>net.edges.push({source:a,target:b,extra:+$('#lx').value||0}))};
$('#rm').onclick=()=>{const id=$('#del').value;edit(()=>{net.nodes=net.nodes.filter(n=>n.id!==id);net.edges=net.edges.filter(e=>e.source!==id&&e.target!==id)})};
$('#nm').onchange=async e=>{const f=e.target.files[0];if(!f)return;const r=await api('/api/import/nmap',{xml:await readFile(f),zone:$('#nmz').value});e.target.value='';
 if(!r.ok)return out(`<p class="bad">${esc(r.error)}</p>`);
 await edit(()=>{r.nodes.forEach(n=>{if(!net.nodes.some(x=>x.id===n.id))net.nodes.push(n)});r.edges.forEach(x=>net.edges.push(x))});
 $('#insp').innerHTML=`<p>${r.hosts} machines imported. ${esc(r.note)}</p>`};
$('#ex').onclick=()=>dl('network.json',JSON.stringify(net,null,2),'application/json');
$('#im').onclick=()=>$('#imf').click();
$('#imf').onchange=async e=>{const f=e.target.files[0];if(!f)return;e.target.value='';try{const o=JSON.parse(await readFile(f));edit(()=>{net={nodes:o.nodes,edges:o.edges||[]}})}catch{out('<p class="bad">That file is not valid JSON.</p>')}};

// ---- report: on screen, CSV and JSON download ----
const rows=()=>A.nodes.flatMap(n=>n.findings.length?n.findings.map(f=>[n.label,n.zone,n.risk,f.id,f.title,f.severity,f.tactic,f.source,f.fix]):[[n.label,n.zone,n.risk,'','No known flaws','','','','']]);
$('#rep').onclick=()=>{const ns=[...A.nodes].sort((a,b)=>b.risk-a.risk);
 out(`<h3>Findings report</h3><p>${A.summary.total_findings} findings on ${A.nodes.length} machines.</p>`+A.network_findings.map(f=>`<div class="f"><b>${esc(f.title)}</b><br>${esc(f.fix)}</div>`).join('')+
 `<table><tr><th>Machine</th><th>Risk</th><th>Flaws</th></tr>${ns.map(n=>`<tr><td>${esc(n.label)}<br><span class="mute">${esc(n.zone)}</span></td><td class="${n.risk>=7?'bad':''}">${n.risk}</td><td>${n.findings.length}</td></tr>`).join('')}</table>`)};
$('#csv').onclick=()=>{const q=v=>{v=String(v);if(/^[=+\-@]/.test(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'}; // the quote prefix stops spreadsheet formula tricks
 dl('findings.csv',[['Machine','Zone','Risk','Finding ID','Finding','Severity','Tactic','Type','Fix'],...rows()].map(r=>r.map(q).join(',')).join('\n'),'text/csv')};
$('#js').onclick=()=>dl('report.json',JSON.stringify({summary:A.summary,network_findings:A.network_findings,machines:A.nodes.map(({id,label,zone,risk,risk_label,findings})=>({id,label,zone,risk,risk_label,findings}))},null,2),'application/json');

$$('.tabs button').forEach(b=>b.onclick=()=>{tab=b.dataset.t;$$('.tabs button').forEach(x=>x.classList.toggle('on',x===b));$$('[data-p]').forEach(s=>s.hidden=s.dataset.p!==tab);SC.reset();blue.clear()});
(async()=>{const p=await api('/api/presets');sel('#preset',p.presets.map(x=>[x.key,x.name]));$('#preset').onchange=async()=>{net=(await api('/api/presets/'+$('#preset').value)).network;refresh()};$('#preset').onchange()})();
}
})();

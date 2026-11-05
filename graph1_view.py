"""Write index/graph1_view.html: local, Obsidian-style view of index/graph1.jsonl, index/graph_r.jsonl and index/graph_r2.jsonl (open in a browser).
Each row's 12th field is its source tag (Graph-1 / Graph-R / Graph-R2); a missing file is skipped and reported."""
import json, os
from collections import Counter

SRC = [('index/graph1.jsonl', 'Graph-1'), ('index/graph_r.jsonl', 'Graph-R'), ('index/graph_r2.jsonl', 'Graph-R2')]
E = []
for path, tag in SRC:
    if os.path.exists(path):
        E += [(tag, json.loads(l)) for l in open(path, encoding='utf-8')]
    else:
        print('skip (missing):', path)
rows = [[(e['src'].get('product') or e['dst'].get('product') or '?').lower(), e['src']['kind'], e['src']['key'], e['rel'], e['dst']['kind'].split(':')[0], e['dst']['key'],
         e['text'], e['doc_id'], e['page'], e['quote'], ' '.join(e.get('aliases', [])), tag] for tag, e in E]
html = r'''<!doctype html><meta charset="utf-8"><title>知識圖：Graph-1／R／R2</title>
<script src="https://unpkg.com/force-graph@1.43.5/dist/force-graph.min.js"></script>
<style>
:root{--bg:#1e1e1e;--panel:#252526;--fg:#dcddde;--dim:#8a8a8a;--line:#3a3a3a}
body{margin:0;background:var(--bg);color:var(--fg);font:13px/1.5 -apple-system,"Noto Sans TC",sans-serif;overflow:hidden}
#g{position:absolute;inset:0}
#bar{position:absolute;top:12px;left:12px;display:flex;gap:8px;align-items:center;background:rgba(37,37,38,.85);padding:8px 10px;border-radius:8px;backdrop-filter:blur(6px)}
select,input{background:#2d2d2d;color:var(--fg);border:1px solid var(--line);border-radius:5px;padding:4px 7px;outline:none}
#n{color:var(--dim)}
#legend{position:absolute;bottom:12px;left:12px;color:var(--dim);font-size:12px}
#legend span{display:inline-block;width:8px;height:8px;border-radius:50%;margin:0 4px 0 10px}
#side{position:absolute;top:0;right:0;bottom:0;width:380px;background:var(--panel);border-left:1px solid var(--line);padding:14px 16px;overflow:auto;transform:translateX(100%);transition:transform .2s}
#side.open{transform:none}
#side h3{margin:0 0 8px;font-size:15px}
.e{border-top:1px solid var(--line);padding:8px 0}.e b{color:#c9a7ff}.src{color:var(--dim);font-size:12px}
pre{white-space:pre-wrap;background:#1b1b1b;padding:6px 8px;border-radius:5px;font-size:12px;color:#b5b5b5}
#x{float:right;cursor:pointer;color:var(--dim)}
</style>
<div id="g"></div>
<div id="bar">來源 <select id="s"><option>全部</option><option selected>Graph-1</option><option>Graph-R</option><option>Graph-R2</option></select> 產品 <select id="p"></select><input id="q" placeholder="搜尋：blink:5、EBRAKE、過電流" size="26"><span id="n"></span></div>
<div id="legend"></div>
<div id="side"><span id="x">✕</span><div id="info"></div></div>
<script>
const R=DATA;
const C={alarm:'#e5534b',blink:'#e0a64b',signal:'#58a6ff',protection:'#b083f0',protocol:'#3fb950',param:'#8b949e',symptom:'#f778ba',family:'#d29922',model:'#d29922',other:'#6e7681'};
const col=k=>C[k]||C.other;
legend.innerHTML=Object.entries({alarm:'警報',blink:'閃燈',signal:'I/O 訊號',protection:'保護',protocol:'協定',param:'參數',symptom:'症狀',family:'系列／型號',other:'原因／處理／說明'}).map(([k,v])=>`<span style="background:${C[k]}"></span>${v}`).join('');
const prods=['全部',...new Set(R.map(r=>r[0]))];
p.innerHTML=prods.map(x=>`<option${x==='ev'?' selected':''}>${x}</option>`).join('');
let hover=null, near=new Set(), data, rowsOf=new Map();
const G=ForceGraph()(g).backgroundColor('#1e1e1e').nodeId('id')
 .linkColor(l=>!hover?'rgba(255,255,255,.12)':(l.source===hover||l.target===hover)?'rgba(201,167,255,.8)':'rgba(255,255,255,.03)')
 .linkWidth(l=>hover&&(l.source===hover||l.target===hover)?1.4:.6)
 .linkDirectionalParticles(l=>hover&&(l.source===hover||l.target===hover)?2:0).linkDirectionalParticleWidth(2)
 .nodeCanvasObject((n,ctx,s)=>{
   const on=!hover||near.has(n), r=Math.sqrt(n.deg)*1.6+1.5;
   ctx.globalAlpha=on?1:.12;
   if(n===hover){ctx.shadowColor=col(n.kind);ctx.shadowBlur=14}
   ctx.beginPath();ctx.arc(n.x,n.y,r,0,2*Math.PI);ctx.fillStyle=n.hit?'#fff':col(n.kind);ctx.fill();ctx.shadowBlur=0;
   if(on&&(s>2.2||n===hover||near.has(n)&&hover||n.hit||n.deg>8&&s>1.1)){
     ctx.font=`${11/s}px sans-serif`;ctx.textAlign='center';ctx.fillStyle=n===hover?'#fff':'#bdbdbd';ctx.fillText(n.label,n.x,n.y+r+11/s)}
   ctx.globalAlpha=1})
 .nodePointerAreaPaint((n,c,ctx)=>{ctx.fillStyle=c;ctx.beginPath();ctx.arc(n.x,n.y,Math.sqrt(n.deg)*1.6+4,0,2*Math.PI);ctx.fill()})
 .onNodeHover(n=>{hover=n||null;near=new Set();if(n){near.add(n);data.links.forEach(l=>{if(l.source===n)near.add(l.target);if(l.target===n)near.add(l.source)})}g.style.cursor=n?'pointer':null})
 .onNodeClick(n=>{G.centerAt(n.x,n.y,600);G.zoom(4,600);show(n)})
 .onBackgroundClick(()=>side.classList.remove('open'))
 .cooldownTicks(200).d3VelocityDecay(.3);
G.d3Force('charge').strength(-25);G.d3Force('link').distance(28);
const esc=s=>String(s).replace(/[&<]/g,c=>c==='&'?'&amp;':'&lt;');
function show(n){const rs=rowsOf.get(n.id)||[];
 info.innerHTML=`<h3 style="color:${col(n.kind)}">${esc(n.id.split('|')[1])}</h3><div class="src">${n.id.split('|')[0]} · ${rs.length} 條關係</div>`+
  rs.slice(0,60).map(r=>`<div class="e"><b>${esc(r[2])}</b> —${r[3]}→ <b>${esc(r[5])}</b> <span class="src">[${r[11]}]</span><br>${esc(r[6])}<div class="src">${r[7]} 第 ${r[8]} 頁</div><pre>${esc(r[9])}</pre>${r[10]?'<div class="src">別名：'+esc(r[10])+'</div>':''}</div>`).join('');
 side.classList.add('open')}
function build(){
 const P=p.value, qs=q.value.trim().toLowerCase(), N=new Map(), L=[]; rowsOf=new Map();
 const node=(k,kind,hit)=>{let n=N.get(k);if(!n)N.set(k,n={id:k,kind,label:k.split('|')[1].replace(/^[a-z]+:/,'').slice(0,24),deg:0});n.deg++;if(hit)n.hit=true;if(!rowsOf.has(k))rowsOf.set(k,[]);return n};
 for(const r of R){if(s.value!=='全部'&&r[11]!==s.value)continue;if(P!=='全部'&&r[0]!==P)continue;
  const has=t=>qs&&t.toLowerCase().includes(qs);
  const a=node(r[0]+'|'+r[2],r[1],has(r[2]+' '+r[10])), b=node(r[0]+'|'+r[5],r[4],has(r[5]));
  rowsOf.get(a.id).push(r);rowsOf.get(b.id).push(r);L.push({source:a.id,target:b.id})}
 data={nodes:[...N.values()],links:L};hover=null;G.graphData(data);
 const hits=data.nodes.filter(n=>n.hit);n.textContent=`${N.size} 節點 · ${L.length} 關係`+(qs?` · 符合 ${hits.length}`:'');
 if(hits.length)setTimeout(()=>G.zoomToFit(600,80,n=>n.hit||hits.some(h=>(rowsOf.get(h.id)||[]).some(r=>n.id===r[0]+'|'+r[5]))),900);
 else setTimeout(()=>G.zoomToFit(600,40),1500)}
p.onchange=build;s.onchange=build;q.oninput=()=>{clearTimeout(q.t);q.t=setTimeout(build,300)};x.onclick=()=>side.classList.remove('open');
addEventListener('resize',()=>G.width(innerWidth).height(innerHeight));
build();
</script>'''.replace('DATA', json.dumps(rows, ensure_ascii=False).replace('</', '<\\/'))
open('index/graph1_view.html', 'w', encoding='utf-8').write(html)
print('index/graph1_view.html', len(rows), 'edges', dict(Counter(tag for tag, _ in E)))

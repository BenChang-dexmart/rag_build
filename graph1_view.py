"""Write index/graph1_view.html: local, interactive view of index/graph1.jsonl (open in a browser)."""
import json

E = [json.loads(l) for l in open('index/graph1.jsonl', encoding='utf-8')]
rows = [[e['src']['product'], e['src']['kind'], e['src']['key'], e['rel'], e['dst']['kind'].split(':')[0], e['dst']['key'],
         e['text'], e['doc_id'], e['page'], e['quote'], ' '.join(e.get('aliases', []))] for e in E]
html = '''<!doctype html><meta charset="utf-8"><title>Graph-1 關係圖</title>
<script src="https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"></script>
<style>body{margin:0;font:14px sans-serif;display:flex;height:100vh}#g{flex:1}#side{width:360px;padding:10px;overflow:auto;border-left:1px solid #ccc}
#side pre{white-space:pre-wrap;background:#f4f4f4;padding:6px}</style>
<div id="g"></div><div id="side">產品 <select id="p"></select><br>搜尋 <input id="q" placeholder="例：blink:5、EBRAKE、過電流" size="28"><br>
<small>預設只顯示一個產品；點邊或節點看引文與頁碼。</small><div id="info"></div><div id="n"></div></div>
<script>
const R=DATA, C={alarm:'#e74c3c',blink:'#f39c12',signal:'#3498db',protection:'#9b59b6',protocol:'#16a085',param:'#7f8c8d',cause:'#c0392b'};
const prods=[...new Set(R.map(r=>r[0]))]; p.innerHTML=prods.map(x=>`<option>${x}</option>`).join('');
let net, shown=[];
function draw(){const qs=q.value.trim().toLowerCase();
 shown=R.filter(r=>r[0]===p.value&&(!qs||r.join(' ').toLowerCase().includes(qs)));
 const N=new Map(), id=(k,kind)=>{if(!N.has(k))N.set(k,{id:k,label:k.replace(/^[a-z]+:/,'').slice(0,28),title:k,color:C[kind]||'#95a5a6',shape:'dot',size:kind in C?12:7});return k};
 const edges=shown.map((r,i)=>({id:i,from:id(r[0]+'|'+r[2],r[1]),to:id(r[0]+'|'+r[5],r[4]),label:r[3],arrows:'to',font:{size:9},color:'#bbb'}));
 n.textContent=`${N.size} 節點、${edges.length} 條關係`;
 net=new vis.Network(g,{nodes:[...N.values()],edges},{physics:{stabilization:{iterations:150}},interaction:{hover:true}});
 net.on('click',e=>{const es=e.edges.length&&!e.nodes.length?e.edges:net.getConnectedEdges(e.nodes[0]||'');
  info.innerHTML=es.slice(0,30).map(i=>{const r=shown[i];return `<p><b>${r[2]} —${r[3]}→ ${r[5]}</b><br>${r[6]}<br><i>${r[7]} 第 ${r[8]} 頁</i><pre>${r[9].replace(/</g,'&lt;')}</pre>${r[10]?'別名：'+r[10]:''}</p>`}).join('')});}
p.onchange=draw; q.onchange=draw; draw();
</script>'''.replace('DATA', json.dumps(rows, ensure_ascii=False))
open('index/graph1_view.html', 'w', encoding='utf-8').write(html)
print('index/graph1_view.html', len(rows), 'edges')

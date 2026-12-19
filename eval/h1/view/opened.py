"""PM audit: which page images of its pack each viewer really opened (from the agent transcripts)."""
import json,re,sys
from pathlib import Path
H=Path('/data/tmp/dx/h1/eval/h1/view')
D=Path('/data/tmp/claude-1000/-data-Dexmart-rag/dc4a2a76-a838-4740-bd8b-9bc978e1f7ef/tasks')
A=dict(p01='ac51f36638bcf4505',p02='aabe00371b07e845e',p03='a98a32b5bbb4412a6',p04='af28ae76a1fd96874',p05='aab84b7752bdc82d8',p06='af1378826e0ce3476',p07='ab8a27252a6c437d5',p08='a629d1ee579300c5b',p09='aaab51312308dbe06',p10='a2fcba7024203842d',p11='a63d2a23b74294d83',p12='a0769b82bd76fd9a5',p13='a61635ff4571249ce',p14='a55764f7b23ac3684',p15='af6578ebef6c3d44a',p16='a2afb6769d5b79a65',
       q01='ab56d734863e454ec',q02='af0e1aa6e3a4756c3',q03='a66f8458d9eea9694',q04='aaf637d2424fa3dc5')
def uses(o):
    if isinstance(o,dict):
        if o.get('type')=='tool_use': yield o
        for v in o.values(): yield from uses(v)
    elif isinstance(o,list):
        for v in o: yield from uses(v)
for n,a in A.items():
    L=list(map(json.loads,(H/('packs' if n[0]=='p' else 'packs2')/f'{n}.jsonl').read_text().splitlines()))
    need={x['image'] for x in L}|{p for x in L for t in x['tables'] for p in t.get('more_images',{}).values()}
    seen=set();other=set();cmds=[]
    for l in (D/f'{a}.output').read_text().splitlines():
        try:o=json.loads(l)
        except ValueError:continue
        for u in uses(o):
            i=u['input'];f=i.get('file_path','')
            if u['name']=='Read':
                (seen if f.endswith('.png') else other).add(f)
            elif u['name']=='Bash': cmds.append(i.get('command','')[:160])
    print(n,'done' if (H/('v1' if n[0]=='p' else 'v2')/f'{n}.jsonl').exists() else '-',f'{len(need&seen)}/{len(need)}','unopened',[Path(p).stem for p in sorted(need-seen)],'extra',[Path(p).stem for p in sorted(seen-need)],'files',[Path(p).name for p in other],'bash',len(cmds))
    for c in cmds: print('     $',c.replace('\n',' ; '))

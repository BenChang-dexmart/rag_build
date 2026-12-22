"""usage: prompts.py ENGINE OUT : rebuild each stored request (e2e-int4, 180 questions)"""
import os,sys,json
os.environ.update({"DEXRAG_MVP":"3","DEXRAG_TWIN":"0","DEXRAG_ROUTE":"rule","HF_HUB_OFFLINE":"1","DEXRAG_EVCTX":"1","DEXRAG_HR":"1","DEXRAG_EVQUOTE":"1"})
eng,out=sys.argv[1:3]
sys.path[:0]=[eng]; os.chdir(eng)
import mvp4,infer_scope,series_check,scope,flow,retrieve
try: import asked
except ImportError: asked=None
by={c['chunk_id']:c for c in retrieve.load_chunks()}
Q={}
for s in('e2e','preflight'):
    for l in open(f'eval/g5/{s}.jsonl'): q=json.loads(l);Q[q['id']]=q['question']
with open(out,'w') as f:
  for s in('e2e','preflight'):
    for r in map(json.loads,open(f'/data/Dexmart/rag/gpu_job/e2e-int4/out/{s}/matrix.jsonl')):
        q=Q[r['id']];fa=r['fact'];t=fa.get('trace') or {}
        o={'id':r['id'],'set':s,'q':q,'timings':r['reply']['timings'],'fact_t':fa['timings'],'raw':t.get('llm_raw'),'gate':t.get('gate'),'s1':'s1' in t,'flow':r['reply'].get('flow'),'calls':r['llm_calls'],'fact':None}
        if t.get('llm_raw') is not None:
            ps=[mvp4.passage(i,by) for i in t['chunk_ids']]
            if t.get('gate') and not scope.named(asked.names(q) if asked else q,t['route']):
                v=series_check.verdict(q)
                if v: ps=series_check.mark_same(ps,v)
            o['fact']=infer_scope.s1_messages(q,ps) if o['s1'] else mvp4.messages(q,ps)
            o['ids']=t['chunk_ids']
            o['blocks']=[mvp4.block(i,p) for i,p in enumerate(ps,1)]
            o['texts']=[p['text'] for p in ps]
        if r['reply'].get('flow'): o['ctl']=flow.messages(q,fa,flow.PROMPT_V2)
        f.write(json.dumps(o,ensure_ascii=False)+'\n')

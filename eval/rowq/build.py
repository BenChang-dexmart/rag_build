"""Build dev_rowq.jsonl and dev_list.jsonl from items_rowq.py / items_list.py. Page sample seed: 20261215 (sample_pages.py)."""
import json
SEED=20261215
import items_rowq, items_list
for name,items,pref,sample in [('dev_rowq',items_rowq.I,'rq','sample_rowq.json'),('dev_list',items_list.I,'ls','sample_list.json')]:
    sp={(p['doc'],p['page']) for p in json.load(open(sample))['pages']}
    with open(f'{name}.jsonl','w',encoding='utf-8') as f:
        n_in=0
        for k,it in enumerate(items,1):
            ins=any((g['doc_id'],g['page']) in sp for g in it['gold'])
            n_in+=ins
            rec=dict(id=f'{pref}-{k:03d}',question=it['question'],lang=it['lang'],type=it['kind'],products=it['products'],
                     expected=it['expected'],gold=it['gold'],notes=it['notes'],seed=SEED,gold_page_in_seeded_sample=ins)
            f.write(json.dumps(rec,ensure_ascii=False)+'\n')
        print(name,len(items),'items; gold on a seeded-sample page:',n_in)

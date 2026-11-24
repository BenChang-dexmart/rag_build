QF = ["eval/proto/dev_proto.jsonl","eval/proto/dev_neg.jsonl","eval/overlap/dev_overlap.jsonl","eval/table/dev_table.jsonl","eval/sel/dev_sel.jsonl","eval/mvp3_dev.jsonl","eval/reason1/ai_dev.jsonl","eval/graph1/dev_g3.jsonl","eval/graph1/dev_g4.jsonl","eval/graph1/dev_g5.jsonl"]
Q = {}
for f in QF:
    for l in open('/data/Dexmart/rag/'+f):
        q = json.loads(l); Q[q['id']] = q['question']

import sys,re
sys.path.insert(0,'.')
d,p=sys.argv[1],int(sys.argv[2]); mx=int(sys.argv[3]) if len(sys.argv)>3 else 2500
t=open(f'/data/Dexmart/rag/corpus_v3/src/{d}.md',encoding='utf-8').read()
parts=re.split(r'<!-- page (\d+) -->',t)
for i in range(1,len(parts),2):
    if int(parts[i])==p: print(f'=== {d} p{p}'); print(parts[i+1][:mx])

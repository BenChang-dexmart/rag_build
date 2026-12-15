import sys,re
d,p,rx=sys.argv[1],int(sys.argv[2]),sys.argv[3]; ctx=int(sys.argv[4]) if len(sys.argv)>4 else 0
t=open(f'/data/Dexmart/rag/corpus_v3/src/{d}.md',encoding='utf-8').read()
parts=re.split(r'<!-- page (\d+) -->',t)
for i in range(1,len(parts),2):
    if int(parts[i])==p:
        L=parts[i+1].split('\n')
        for j,l in enumerate(L):
            if re.search(rx,l):
                print(f'--{d} p{p}')
                for k in range(max(0,j-ctx),min(len(L),j+ctx+1)): print(L[k][:230])

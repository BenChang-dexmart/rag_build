import re,json
R='/data/Dexmart/rag/'
def pages(doc):
    t=open(R+'corpus_v3/src/%s.md'%doc,encoding='utf-8').read()
    parts=re.split(r'<!-- page (\d+) -->',t)
    d={}
    for i in range(1,len(parts),2):
        d[int(parts[i])]=d.get(int(parts[i]),'')+parts[i+1]
    return d
def norm(s):
    s=s.replace('<br>',' ').replace('|',' ')
    s=re.sub(r'^#+\s*','',s,flags=re.M)
    return re.sub(r'\s+',' ',s).strip()
def nospace(s): return re.sub(r'\s+','',norm(s))

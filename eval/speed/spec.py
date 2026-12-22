"""prompt-lookup simulation on stored outputs: vLLM ngram (match the last n in [min,max] tokens in prompt+output, propose k)"""
import json,statistics as st
from tok import *
P=[json.loads(l) for l in open('p_eng3156.jsonl')]
def steps(pr,out,k,nmax,nmin):
    s=pr[:];i=0;c=0;prop=acc=0
    # index of ngram -> last position
    idx={m:{} for m in range(nmin,nmax+1)}
    for m in idx:
        for j in range(len(s)-m): idx[m][tuple(s[j:j+m])]=j+m
    while i<len(out):
        d=[]
        for m in range(nmax,nmin-1,-1):
            j=idx[m].get(tuple(s[-m:]))
            if j is not None and j<len(s): d=s[j:j+k];break
        a=0
        while a<len(d) and i+a<len(out) and out[i+a]==d[a]: a+=1
        prop+=len(d);acc+=a
        adv=min(a+1,len(out)-i)
        for t in out[i:i+adv]:
            s.append(t)
            for m in idx:
                if len(s)>m: idx[m][tuple(s[-m-1:-1])]=len(s)-1
        i+=adv;c+=1
    return c,prop,acc
A=[p for p in P if p['raw']]
enc=[(ids(chat(p['fact'])),ids(p['raw']),p) for p in A]
import re
for nmax,nmin in((4,2),(3,3),(5,3)):
  for k in(3,5,8,12):
    r=[(steps(a,b,k,nmax,nmin),len(b),p) for a,b,p in enc]
    T=sum(x[1] for x in r);S=sum(x[0][0] for x in r)
    s1=[(x[0][0],x[1]) for x in r if x[2]['s1']]
    print(f"n {nmin}-{nmax} k{k}: tokens {T} steps {S} ratio {T/S:.2f} accept {sum(x[0][2] for x in r)/max(1,sum(x[0][1] for x in r)):.2f} S1 ratio {sum(b for a,b in s1)/sum(a for a,b in s1):.2f} worst {min(x[1]/x[0][0] for x in r):.2f}")

import json,re,collections,statistics as st
from tok import *
import os
P=[json.loads(l) for l in open('p_speed.jsonl')]
A=[p for p in P if p['fact']]
def split(p):
    u=p['fact'][1]['content'];tot=n(chat(p['fact']));sysm=n(p['fact'][0]['content'])
    c=collections.Counter();seen=set()
    for b in p['blocks']:
        ls=b.split('\n');c['段落標頭（標題、頁碼、適用）']+=n(ls[0]+'\n')
        body=ls[1:]
        lk=len(body)>1 and body[0].startswith('[適用')
        for i,x in enumerate(body):
            k=n(x+'\n');s=x.strip()
            if lk and i==0: c['查表列附加行（適用、欄名=值）']+=k;continue
            if lk and i==len(body)-1 and '=' in x and not x.startswith('|'): c['查表列附加行（適用、欄名=值）']+=k;continue
            if s and len(s)>=8 and s in seen and not re.match(r'^\|[\s:\-|]+\|$',s): c['重複行（同一題內完全相同）']+=k;continue
            if s: seen.add(s)
            if re.match(r'^\|[\s:\-|]+\|$',s): c['表格分隔線 |---|']+=k
            elif s.startswith('|') and (i==0 or not body[i-1].strip().startswith('|')): c['表頭列']+=k
            elif s.startswith('|'): c['表格資料列']+=k
            else: c['一般文字']+=k
    ev=sum(c.values());c['系統提示']=sysm;c['問題、範本、對話標記']=tot-sysm-ev
    return tot,c
for name,S in(('全部',A),('有寫型號或協定',[p for p in A if not p['s1']]),('沒寫型號 S1',[p for p in A if p['s1']])):
    r=[split(p) for p in S];T=sum(x[0] for x in r);C=sum((x[1] for x in r),collections.Counter())
    print(name,len(S),'mean',T/len(S));[print('  ',k,round(v/len(S)),f'{100*v/T:.1f}%') for k,v in C.most_common()]
print('段數',st.mean(len(p['blocks']) for p in A),'whitespace runs')
# table padding whitespace
def squeeze(s): return re.sub(r'[ \t]{2,}',' ',s)
print('squeezed ws tokens',sum(n(p['fact'][1]['content'])-n(squeeze(p['fact'][1]['content'])) for p in A)/len(A))
C=[p for p in P if p.get('ctl') and p['timings'].get('controller_s')]
print('ctl n',len(C),'mean',st.mean(n(chat(p['ctl'])) for p in C),'sys',n(C[0]['ctl'][0]['content']),'user',st.mean(n(p['ctl'][1]['content']) for p in C))
# prefix sharing between questions
def lcp(a,b):
    i=0
    for x,y in zip(a,b):
        if x!=y: break
        i+=1
    return i
F=[ids(chat(p['fact'])) for p in A]
L=[max(lcp(F[i],F[j]) for j in range(i)) for i in range(1,len(F))]
print('fact LCP with best earlier: median',st.median(L),'max',max(L),'>=784',sum(x>=784 for x in L))
X=[ids(chat(p['ctl'])) for p in C];L2=[max(lcp(X[i],X[j]) for j in range(i)) for i in range(1,len(X))]
print('ctl LCP median',st.median(L2),min(L2),max(L2)); print('fact vs ctl LCP',lcp(F[0],X[0]))
print('share same prefix',(sum(L)+sum(L2))/(sum(map(len,F))+sum(map(len,X))))
# passages-first ordering
def pf(p): 
    sysm=p['fact'][0]['content'];return ids(sysm+'\n\n'.join(p['blocks']))
F2=[pf(p) for p in A];L3=[max(lcp(F2[i],F2[j]) for j in range(i)) for i in range(1,len(F2))]
print('evidence before question: median',st.median(L3),'saved blocks',sum(x//784*784 for x in L3)/sum(map(len,F2)))

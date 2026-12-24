import collections,json,re,sys
C=collections.defaultdict(collections.Counter); bad=[]; S=[]
for l in open(sys.argv[1],encoding="utf-8"):
    r=json.loads(l); S.append(r["s"]); q=r["question"]
    try: words=[(w["typed"].strip(),w["means"].strip()) for w in json.loads(r["said"])["words"]]
    except Exception: C[r["set"]]["bad json"]+=1; continue
    fixed=q
    for a,b in words:
        if a and a in q: fixed=fixed.replace(a,b)
    k=r["set"]
    if r.get("right"): C[k]["right" if fixed==r["right"] else "right word named" if any(r["right_word"] in b for _,b in words) else "nothing" if fixed==q else "WRONG"]+=1
    else: C[k]["left alone" if fixed==q else "CHANGED"]+=1
    if (not r.get("right") and fixed!=q) or (r.get("right") and C and fixed not in(q,r["right"]) and not any(r["right_word"] in b for _,b in words)): bad.append((k,q,words))
for k in sorted(C): print(k,dict(C[k]))
S.sort(); print("seconds p50",S[len(S)//2],"p95",S[int(len(S)*.95)]); [print(*b) for b in bad]

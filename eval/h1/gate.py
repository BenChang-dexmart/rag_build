"""DEXRAG_MVP=3 python -m eval.h1.gate label QUESTIONS OUT
DEXRAG_MVP=3 python -m eval.h1.gate replay QUESTIONS MATRIX OUTDIR

label adds hr_class to every question: the classes of the registry tables its gold quotes bind to (h1-spec 2.4).
replay sends a stored run (raw model outputs) through h1-freeze on the CPU: the checker with DEXRAG_EVCTX and
DEXRAG_EVQUOTE on, then the DEXRAG_HR exit. OUTDIR/matrix.jsonl holds the replies, OUTDIR/changed.jsonl the changed ones
with the stored reply beside them.
Standard output holds counts and question ids only, so it may be shown outside a sealed folder."""
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from eval.h1.measure import gold
import flow
import hr
import infer_scope


def read(path):
    return [json.loads(infer_scope.as_now(l)) for l in Path(path).read_text().splitlines() if l.strip()]


def write(path,rows):
    with Path(path).open('x') as f:
        f.writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)


def label(rows):
    keys = [r.get('gold') or r.get('evidence') or r.get('gold_quotes') or [] for r in rows]  # the sets name it differently
    out = [r|dict(hr_class=sorted({k for g in gold(dict(gold=ks)) for k in g['rules']})) for r,ks in zip(rows,keys)]
    quoted = sum(any(g.get('quote') or g.get('text') for g in ks) for ks in keys)
    if not quoted:
        raise SystemExit('no question has a gold quote: the key field is unknown, nothing can be labelled')
    print(json.dumps(dict(n=len(out),with_gold_quote=quoted,hr=sum(bool(r['hr_class']) for r in out),
                          classes=Counter(k for r in out for k in r['hr_class']),
                          hr_ids=[r['id'] for r in out if r['hr_class']])))
    return out


def replay(questions,stored,out):
    out.mkdir(parents=True)
    qs = {q['id']:q for q in label(read(questions))}
    old = {r['id']:r for r in read(stored)}
    with tempfile.TemporaryDirectory(dir=out) as work:
        new = Path(work,'k1')
        done = subprocess.run([sys.executable,'-m','eval.replay.replay','--matrix',str(stored),'--questions',str(questions),
                               '--think','off','--dry-check','--index-root','.','--out',str(new)],capture_output=True,
                              env=os.environ|dict(DEXRAG_MVP='3',DEXRAG_EVCTX='1',DEXRAG_EVQUOTE='1',DEXRAG_HR='0'))
        if done.returncode:
            raise SystemExit(f'replay failed, exit {done.returncode}')  # its messages can hold question text
        rows = read(new/'matrix.jsonl')
    if [r['id'] for r in rows]!=list(old):
        raise SystemExit('rows lost in the replay')
    os.environ['DEXRAG_HR'] = '1'
    for r in rows:
        q = qs[r['id']]
        r['reply'] = flow.ask(SimpleNamespace(replay=True),q['question'],fact=r['reply'])
        r['hr_class'] = q['hr_class']
    changed = [dict(id=r['id'],before=old[r['id']]['reply'],after=r['reply'])
               for r in rows if r['reply']['reply']!=old[r['id']]['reply']['reply']]
    hand = [r['id'] for r in rows if 'handoff' in r['reply']]
    write(out/'questions.jsonl',qs.values())
    write(out/'matrix.jsonl',rows)
    write(out/'changed.jsonl',changed)
    print(json.dumps(dict(rows=len(rows),list_sha256=hr.load()['list_sha256'],handoffs=hand,
                          changed_not_handed=[c['id'] for c in changed if c['id'] not in hand])))


if __name__=='__main__':
    if sys.argv[1]=='label':
        write(sys.argv[3],label(read(sys.argv[2])))
    else:
        replay(*(Path(a).resolve() for a in sys.argv[2:5]))

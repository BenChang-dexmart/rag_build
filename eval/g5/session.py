"""The --e2e / --g5 session (flow1s2_launch.sh, gpu_flow1.sh FLOW1_E2E): its dev questions and its checks. Standard library only.

  python3 eval/g5/session.py draw                    write preflight.jsonl (67 questions) and e2e.jsonl from the version 4 account
  python3 eval/g5/session.py parity [--env-only]     this environment is the one the T48 service sets, else exit 1
  python3 eval/g5/session.py preflight --out DIR     the three lines over DIR/matrix.jsonl, DIR/verdict.json, else exit 1
  python3 eval/g5/session.py latency --out DIR       p50 / p95 and controller choices over DIR/*/matrix.jsonl, DIR/latency.json"""
import argparse
import json
import math
import os
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SEED = 20261219
TOTAL = 180  # dev questions of --e2e, the preflight's included
K1 = ('dc-004', 'dn-024', 'dsc-004', 'dt-028', 'g3d-021', 'g4d-023', 'mvp3-231')
SIZE = {'A': 30, 'B': 30, 'C': len(K1)}
# docs/briefs/2026-12-19/fable-next-h1.md section 3: hand-offs of A, hand-offs of B, answers of C (a hand-off or a question back is not one)
LINES = {'A': ('handoff', '>=', 27), 'B': ('handoff', '<=', 1), 'C': ('answered', '>=', 4)}


def jsonl(path):
    return [json.loads(x) for x in Path(path).read_text('utf-8').splitlines() if x.strip()]


def draw():
    """{file name: rows}. C's questions are left out of A's and B's pools, so the 67 are different questions."""
    account = json.loads((ROOT/'eval/h1/result.json').read_text('utf-8'))['combined']
    rows, hand = account['rows'], set(account['handoffs'])
    pool = {'A': [i for i in sorted(hand) if rows[i]['status'] == 'answer' and i not in K1],
            'B': [i for i in sorted(rows) if i not in hand and not rows[i]['gold'] and rows[i]['status'] == 'answer' and i not in K1]}
    rng = random.Random(SEED)
    group = {i: g for g in 'AB' for i in rng.sample(pool[g], SIZE[g])} | dict.fromkeys(K1, 'C')
    rest = rng.sample([i for i in sorted(rows) if i not in group], TOTAL-len(group))
    text = {x['id']: x['question'] for p in [*sorted((ROOT/'eval').glob('*/dev_*.jsonl')), ROOT/'eval/mvp3_dev.jsonl']
            if p.name != 'dev_input.jsonl' for x in jsonl(p) if x.get('id') in rows}
    return {'preflight.jsonl': [dict(id=i, question=text[i], type=group[i]) for i in sorted(group)],
            'e2e.jsonl': [dict(id=i, question=text[i], type='sample') for i in sorted(rest)]}


def parity(env, env_only=False):
    """Differences between env and what deploy/ serves: every DEXRAG_ variable (one the service does not pin must be
    absent), and the answer model."""
    sys.path.insert(0, str(ROOT))
    import llm1_host
    from deploy.config import SERVICE_MODEL, T48
    want = {k: v for k, v in T48['env'].items() if k.startswith('DEXRAG_') and v is not None}
    have = {k: v for k, v in env.items() if k.startswith('DEXRAG_')}
    if not env_only:
        want |= {'DEMO_MODEL_NAME': SERVICE_MODEL, 'DEMO_LLM_MODEL': llm1_host.MODELS[SERVICE_MODEL]['repo']}
        have |= {k: env[k] for k in ('DEMO_MODEL_NAME', 'DEMO_LLM_MODEL') if k in env}
    return [f'{k}: the session has {have.get(k)!r}, the service {want.get(k)!r}'
            for k in sorted(want.keys() | have.keys()) if want.get(k) != have.get(k)]


def verdict(questions, rows):
    """A question without a reply (error, not run) fails its line whatever the other replies say."""
    replies = {r['id']: r['reply'] for r in rows if r.get('step') == 'flow' and 'error' not in r and not r.get('llm_unreachable')}
    out = {}
    for g, (what, sign, line) in LINES.items():
        ids = [q['id'] for q in questions if q['type'] == g]
        got = [replies[i] for i in ids if i in replies]
        if what == 'handoff':
            hit = sum(bool(r.get('handoff')) for r in got)
        else:
            hit = sum(r.get('status') == 'answer' and not r.get('handoff') for r in got)
        missing = len(ids)-len(got)
        ok = len(ids) == SIZE[g] and not missing and (hit >= line if sign == '>=' else hit <= line)
        out[g] = dict(what=what, count=hit, of=len(ids), line=f'{sign}{line}', missing=missing, ok=ok)
    return dict(lines=out, passed=all(x['ok'] for x in out.values()))


def latency(rows):
    def stats(values):
        values = sorted(values)
        return {p: round(values[math.ceil(len(values)*q)-1], 2) for p, q in (('p50', .5), ('p95', .95), ('max', 1))} if values else None
    rows = [r for r in rows if r.get('step') == 'flow' and 'error' not in r]
    timings = [r['reply'].get('timings') or {} for r in rows]
    return dict(questions=len(rows), wall_s=stats([r['wall_s'] for r in rows]),
                **{k: stats([t[k] for t in timings if t.get(k) is not None]) for k in ('retrieval_s', 'llm_s', 'controller_s')},
                choices=dict(Counter((r['reply'].get('flow') or {}).get('next') for r in rows)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('draw', 'parity', 'preflight', 'latency'))
    ap.add_argument('--out', type=Path)
    ap.add_argument('--env-only', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'draw':
        for name, rows in draw().items():
            (HERE/name).write_text(''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in rows), 'utf-8')
    elif a.cmd == 'parity':
        if bad := parity(os.environ, a.env_only):
            sys.exit('REFUSED: the session is not the T48 service:\n  '+'\n  '.join(bad))
        print('the session runs as the T48 service'+(' (environment)' if a.env_only else ''))
    elif a.cmd == 'preflight':
        matrix = a.out/'matrix.jsonl'
        result = verdict(jsonl(HERE/'preflight.jsonl'), jsonl(matrix) if matrix.exists() else [])
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out/'verdict.json').write_text(json.dumps(result, indent=1)+'\n')
        print(json.dumps(result))
        sys.exit(0 if result['passed'] else 1)
    else:
        result = latency([r for p in sorted(a.out.glob('*/matrix.jsonl')) for r in jsonl(p)])
        (a.out/'latency.json').write_text(json.dumps(result, indent=1)+'\n')
        print(json.dumps(result))


if __name__ == '__main__':
    main()

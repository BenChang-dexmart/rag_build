#!/usr/bin/env python3
"""Offline Fact-3 audit. Sealed reports contain counts and IDs only."""
import argparse
import collections
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import types

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
os.environ['DEXRAG_MVP'] = '3'
sys.path.insert(0, str(ROOT))
import mvp4 as M


def module(path):
    mod = types.ModuleType('_fact3_audit_' + path.stem)
    mod.__file__ = str(path)
    exec(compile(path.read_text(), str(path), 'exec'), mod.__dict__)
    return mod


def variants():
    baseline = module(ROOT / 'gpu_job/fact3/baseline_mvp4.py')
    out = {'baseline': baseline}
    for name in ('item1', 'item2a', 'item3'):
        mod = module(ROOT / 'mvp4.py')
        if name == 'item1':
            for attr in ('NUM_RX', 'NUM_UNIT_RX', 'NUM_UNIT_I'):
                setattr(mod, attr, getattr(baseline, attr))
            mod.num_tokens = baseline.num_tokens
        if name != 'item3':
            mod.same_table_borrow = lambda *args: False
        out[name] = mod
    return out


def raw_claims(row):
    return [{k: v for k, v in cl.items() if k not in ('cite', 'reason', 'quote_extra', 'revision_notices')}
            for cl in row['claims'] + row['dropped']]


def keys(row):
    return collections.Counter((cl['text'], cl['passage']) for cl in row['claims'])


def difference(old, new):
    gained, lost, changed, answer_gained, answer_lost = [], [], [], [], []
    gc = lc = 0
    for a, b in zip(old, new):
        assert a['id'] == b['id']
        g, l = keys(b) - keys(a), keys(a) - keys(b)
        gc += sum(g.values()); lc += sum(l.values())
        if g: gained.append(a['id'])
        if l: lost.append(a['id'])
        if a['reply'] != b['reply']: changed.append(a['id'])
        if a['status'] != 'answer' and b['status'] == 'answer': answer_gained.append(a['id'])
        if a['status'] == 'answer' and b['status'] != 'answer': answer_lost.append(a['id'])
    return {'changed_reply_count': len(changed), 'changed_ids': changed,
            'gained_claim_count': gc, 'gained_ids': gained, 'lost_claim_count': lc, 'lost_ids': lost,
            'answered_count': sum(r['status'] == 'answer' for r in new),
            'answers_gained_ids': answer_gained, 'answers_lost_ids': answer_lost}


def step1(rows, qs, by, baseline, review):
    twins, classes, numeric_candidates = [], [], set()
    numbers = module(ROOT / 'eval/fact2/count_errors.py').numbers
    for row in rows:
        docs = {c['cite'][0] for c in row['claims']}
        if any(d.endswith('-zh') and d[:-3] + '-en' in docs for d in docs):
            twins.append(row['id'])
            pairs = [(a, b) for a in row['claims'] for b in row['claims']
                     if a['cite'][0].endswith('-zh') and a['cite'][0][:-3] + '-en' == b['cite'][0]]
            if any(numbers(a['text']) and numbers(b['text']) and numbers(a['text']) != numbers(b['text']) for a, b in pairs):
                numeric_candidates.add(row['id'])
        if row['id'] not in {'mvp3-138', 'q3h2-039', 'q6h3-030', 'q6h4-002'}: continue
        chunks = [M.passage(c, by) for c in (row.get('chunk_ids') or [])]
        for cl in raw_claims(row)[:len(row['claims'])]:
            cite = baseline.check(cl, chunks, qs[row['id']]['question'])
            if isinstance(cite, str) or 'quote_extra' not in cl: continue
            c = chunks[cl['passage'] - 1]
            qrows = M.quoted_rows(c, M.mvp_index.ws(cl['quote']), cl['text'])
            erows = [r for r in M.table_rows(cite[0]) if cite[1] <= r[1] <= cite[2] and r[4] == cl['quote_extra']]
            assert qrows and erows, 'Could not locate audited rows'
            same = bool({r[2] for r in qrows} & {r[2] for r in erows})
            classes.append({'id': row['id'], 'same_table': same})
    numeric = sorted(set(review['number_disagreement_ids']) & set(twins))
    assert set(numeric) <= numeric_candidates, 'Reviewed disagreement lacks a same-kind numeric candidate'
    return {'reply_count': len(rows), 'twin_reply_count': len(twins), 'twin_ids': twins,
            'numeric_disagreement_count': len(numeric), 'numeric_disagreement_ids': numeric,
            'table_classification': classes}


def analyse(name, answers, qfile, reviewfile, outdir, sealed):
    mods = variants(); baseline = mods['baseline']
    rows = M.questions(answers); qs = {q['id']: q for q in M.questions(qfile)}
    by = {c['chunk_id']: c for c in M.retrieve.load_chunks()}
    outdir.mkdir(parents=True, exist_ok=True)
    first = step1(rows, qs, by, baseline, json.loads(reviewfile.read_text()))
    result = {'step1': first, 'stored_answered_count': sum(r['status'] == 'answer' for r in rows), 'stages': {}}
    previous = rows
    computed = {}
    for stage, mod in mods.items():
        checked = []
        for row in rows:
            chunks = [M.passage(c, by) for c in (row.get('chunk_ids') or [])]
            new = mod.answer(qs[row['id']], {'text': json.dumps({'status': 'answer', 'claims': raw_claims(row), 'answer_type': row.get('answer_type')})},
                             None if row['status'] == 'clarify' and not chunks else chunks)
            if row.get('parse_failed') and not raw_claims(row): new['parse_failed'] = True
            checked.append({k: v for k, v in row.items() if k not in ('layout', 'parse_failed')} | new)
        result['stages'][stage] = difference(previous, checked)
        computed[stage] = checked
        (outdir / f'{name}_{stage}_answers.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in checked))
        if not sealed:
            details = [{'id': a['id'], 'before': a, 'after': b} for a, b in zip(previous, checked) if keys(a) != keys(b) or a['reply'] != b['reply']]
            (outdir / f'{name}_{stage}_diff.json').write_text(json.dumps(details, ensure_ascii=False, indent=2) + '\n')
        previous = checked
    result['total'] = difference(rows, previous)
    unchanged = [a['id'] for a, b in zip(rows, previous) if a['id'] == 'q3h1-010' and a['reply'] == b['reply']]
    result['operator_regression_check'] = {'unchanged_reply_count': len(unchanged), 'unchanged_ids': unchanged}
    # Isolate item 3 as well: item 2(a) may remove the spurious numeric token
    # before the borrowing restriction has any additional effect.
    only3 = module(ROOT / 'mvp4.py')
    for attr in ('NUM_RX', 'NUM_UNIT_RX', 'NUM_UNIT_I', 'num_tokens', 'notes'):
        setattr(only3, attr, getattr(baseline, attr))
    only3.filter_revisions = lambda kept, lg: (kept, [])
    old_notes = only3.notes
    only3.notes = lambda lg, cl, pair_keys=None: old_notes(lg, cl)
    checked3 = []
    for row in rows:
        chunks = [M.passage(c, by) for c in (row.get('chunk_ids') or [])]
        new = only3.answer(qs[row['id']], {'text': json.dumps({'status': 'answer', 'claims': raw_claims(row)})},
                           None if row['status'] == 'clarify' and not chunks else chunks)
        checked3.append(row | new)
    result['item3_standalone'] = difference(computed['baseline'], checked3)
    violations, survivors, removed_count, checked_survivors = [], [], 0, set()
    for before, at_item1, after in zip(computed['baseline'], computed['item1'], computed['item3']):
        lost = keys(before) - keys(at_item1)
        if not lost: continue
        bad = False
        for old in before['claims']:
            if (old['text'], old['passage']) not in lost: continue
            removed_count += 1
            pairs = mods['item1'].revision_pairs(old)
            matches = [(pair, cl) for pair in pairs for cl in after['claims']
                       if cl['cite'][0] == pair['doc'] and mods['item1'].related(pair['new'], cl['text'])]
            if not matches: bad = True
            for _, cl in matches:
                checked_survivors.add((before['id'], cl['text'], cl['passage']))
                if (cl['text'], cl['passage']) not in keys(before): bad = True
            # Every still-related claim of the affected pair must be on the winner.
            for pair in pairs:
                for cl in after['claims']:
                    if (re.sub(r'-(zh|en)$', '', cl['cite'][0]) == pair['doc'][:-3]
                            and mods['item1'].related(pair['new'], cl['text']) and cl['cite'][0] != pair['doc']): bad = True
        survivors.append(before['id'])
        if bad: violations.append(before['id'])
    result['item1_survivor_checks'] = {'removed_claim_count': removed_count, 'checked_survivor_claim_count': len(checked_survivors),
                                       'checked_reply_count': len(survivors), 'checked_ids': survivors,
                                       'non_winner_count': len(violations), 'non_winner_ids': violations}
    result['provenance'] = {'sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in
                             (answers, qfile, ROOT / 'mvp4.py', ROOT / 'gpu_job/fact3/baseline_mvp4.py', Path(__file__))}}
    (outdir / f'{name}_summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(name, json.dumps({k: v for k, v in result.items() if k != 'provenance'}))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--set', choices=('dev_run12', 'dev_hw1_int4', 'sealed'), required=True)
    ap.add_argument('--prefix', default='', help='Artifact filename prefix, e.g. fixround_')
    args = ap.parse_args()
    sealed = args.set == 'sealed'
    if sealed:
        paths = (Path('/data/hw1-sealed/run1/fact2_recheck/int4_answers.jsonl'), Path('/data/hw1-sealed/hw1_holdout.jsonl'),
                 Path('/data/hw1-sealed/run1/fact2_recheck/int4_error_review.json'), Path('/data/hw1-sealed/run1/fact3'))
    else:
        paths = (ROOT / ('eval/results/MVP4_dev_run12_answers.jsonl' if args.set == 'dev_run12' else 'gpu_job/fact2_recheck/dev_hw1_int4_answers.jsonl'),
                 ROOT / 'eval/mvp3_dev.jsonl', ROOT / f'gpu_job/fact2_recheck/{args.set}_error_review.json', ROOT / 'gpu_job/fact3')
    try:
        analyse(args.prefix + args.set, *paths, sealed)
    except Exception as exc:
        if sealed: raise SystemExit('Sealed audit failed; no input content emitted (' + type(exc).__name__ + ')') from None
        raise


if __name__ == '__main__': main()

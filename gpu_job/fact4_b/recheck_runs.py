#!/usr/bin/env python3
"""Replay Fact-4 B offline; sealed content never leaves the two authorized folders."""
import collections
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'gpu_job/fact4_b'
SEALED = (Path('/data/hw1-sealed/fact2_c1/twin0/hw1'),
          Path('/data/mvp8-sealed/fact2_c1/twin0/f2'))


def rows(path):
    return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]


def write(path, data):
    with path.open('x') as stream:
        stream.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def difference(before, after):
    counts = {'replies_changed': 0, 'claims_gained': 0, 'claims_lost': 0}
    ids = {'changed_ids': [], 'gained_ids': [], 'lost_ids': []}
    for a, b in zip(before, after, strict=True):
        assert (a['id'], a['model'], a['k']) == (b['id'], b['model'], b['k'])
        key = lambda r: collections.Counter((c['text'], c['passage']) for c in r['claims'])
        gain, loss = key(b) - key(a), key(a) - key(b)
        if a['reply'] != b['reply']:
            counts['replies_changed'] += 1
            ids['changed_ids'].append(a['id'])
        for delta, count, name in ((gain, 'claims_gained', 'gained_ids'), (loss, 'claims_lost', 'lost_ids')):
            counts[count] += sum(delta.values())
            if delta: ids[name].append(a['id'])
    return counts | ids | {'answer_status_before': sum(r['status'] == 'answer' for r in before),
                           'answer_status_after': sum(r['status'] == 'answer' for r in after)}


def request_questions(base, dest):
    """Recover supplied questions from request prompts, without reading a holdout file.

    Rows without requests must be claimless CLARIFY rows. Their stored reply is
    used solely to preserve its language; no claim check sees that placeholder.
    """
    template = (ROOT / 'mvp4_prompts/claims_user.txt').read_text()
    prefix, rest = template.split('{{QUESTION}}')
    separator, suffix = rest.split('{{PASSAGES}}')
    qs = {}
    for req in rows(base / 'requests.jsonl'):
        qid = req['key'].split('|')[1]
        prompt = next(m['content'] for m in req['messages'] if m['role'] == 'user')
        assert prompt.startswith(prefix)
        question, marker, _ = prompt[len(prefix):].partition(separator)
        assert marker
        assert qid not in qs or qs[qid] == question
        qs[qid] = question
    placeholders = []
    for row in rows(base / 'answers.jsonl'):
        if row['id'] not in qs:
            assert row['status'] == 'clarify' and not row['claims'] and not row['dropped']
            qs[row['id']] = row['reply']
            placeholders.append(row['id'])
    with dest.open('x') as stream:
        for qid, question in qs.items():
            stream.write(json.dumps({'id': qid, 'question': question}, ensure_ascii=False) + '\n')
    return placeholders


def replay(script, src, qfile, out, heading, identifier):
    env = os.environ | {'DEXRAG_MVP': '3', 'PYTHONDONTWRITEBYTECODE': '1',
                        'PYTHONPATH': str(ROOT), 'HF_HUB_OFFLINE': '1',
                        'DEXRAG_FACT4_HEADING': str(heading), 'DEXRAG_FACT4_IDENTIFIER': str(identifier)}
    command = [sys.executable, str(script), 'recheck', '--full', '--src', str(src),
               '--questions', str(qfile), '--out', str(out)]
    result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    out.with_suffix('.stdout.log').write_text(result.stdout)
    out.with_suffix('.stderr.log').write_text(result.stderr)
    if result.returncode:
        raise RuntimeError('offline replay failed; inspect logs in its output folder')
    return rows(out)


def run(name, src, outdir, qfile=None, *, suffix=''):
    outdir.mkdir(parents=True, exist_ok=True)
    placeholders = []
    if qfile is None:
        qfile = outdir / ('questions_from_requests' + suffix + '.jsonl')
        placeholders = request_questions(src.parent, qfile)
    original = rows(src)
    checked = {}
    for stage, h, i in (('baseline', 0, 0), ('rule_i', 1, 0), ('rule_ii', 0, 1), ('both', 1, 1)):
        script = OUT / 'baseline_mvp4.py' if stage == 'baseline' else ROOT / 'mvp4.py'
        checked[stage] = replay(script, src, qfile, outdir / (stage + '_answers' + suffix + '.jsonl'), h, i)
    # Independently confirm that the two disabled switches reproduce the saved code.
    disabled = replay(ROOT / 'mvp4.py', src, qfile, outdir / ('disabled_answers' + suffix + '.jsonl'), 0, 0)
    assert disabled == checked['baseline']
    confirmed = replay(ROOT / 'mvp4.py', src, qfile, outdir / ('confirmed_answers' + suffix + '.jsonl'), 1, 1)
    assert confirmed == checked['both']
    summary = {'run': name, 'reply_count': len(original),
               'baseline_refresh': difference(original, checked['baseline']),
               'rules': {stage: difference(checked['baseline'], checked[stage])
                         for stage in ('rule_i', 'rule_ii', 'both')},
               'rule_ii_after_i': difference(checked['rule_i'], checked['both']),
               'stored_to_both': difference(original, checked['both']),
               'claimless_clarify_placeholder_ids': placeholders,
               'disabled_matches_saved_baseline': True, 'confirmed_replay_equal': True,
               'sha256': {str(p): sha(p) for p in (src, qfile, ROOT / 'mvp4.py',
                                                  OUT / 'baseline_mvp4.py', Path(__file__))}}
    for stage in ('rule_i', 'rule_ii', 'both'):
        assert summary['rules'][stage]['claims_lost'] == 0, 'Fact-4 rule lost claims'
    if suffix and (previous := outdir / 'both_answers.jsonl').exists():
        summary['previous_to_both'] = difference(rows(previous), checked['both'])
    write(outdir / ('summary' + suffix + '.json'), summary)
    print(json.dumps({'run': name, 'reply_count': len(original), 'rules': summary['rules']}), flush=True)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suffix', default='', help='suffix for new artifacts, e.g. _fix1')
    args = parser.parse_args()
    if args.suffix and not re.fullmatch(r'_[A-Za-z0-9_]+', args.suffix):
        parser.error('suffix must be an underscore followed by letters, digits or underscores')
    runs = [
        ('dev_run12', ROOT / 'eval/results/MVP4_dev_run12_answers.jsonl', OUT / 'dev_run12', ROOT / 'eval/mvp3_dev.jsonl'),
        ('dev_hw1_int4', ROOT / 'gpu_job/fact2_recheck/dev_hw1_int4_answers.jsonl', OUT / 'dev_hw1_int4', ROOT / 'eval/mvp3_dev.jsonl'),
        ('dev_c1_twin0', ROOT / 'gpu_job/fact2_c1/twin0/dev/answers.jsonl', OUT / 'dev_c1_twin0', ROOT / 'eval/mvp3_dev.jsonl'),
        ('hw1_c1_twin0', SEALED[0] / 'answers.jsonl', SEALED[0] / 'fact4_b', None),
        ('f2_c1_twin0', SEALED[1] / 'answers.jsonl', SEALED[1] / 'fact4_b', None),
    ]
    summaries = [run(*run_args, suffix=args.suffix) for run_args in runs]
    # These summaries contain only counts, IDs, file paths and hashes.
    write(OUT / ('summary' + args.suffix + '.json'), summaries)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # No traceback: input strings might otherwise escape the sealed output tree.
        raise SystemExit('Offline audit failed (' + type(exc).__name__ + '); inspect run-local logs') from None

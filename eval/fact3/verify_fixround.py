#!/usr/bin/env python3
"""Verify offline fix-round artifacts; stdout and summaries contain counts and IDs only."""
import argparse
import json
from pathlib import Path

from audit import M, ROOT, difference, keys


def verify(name, restore_ids, notice_ids):
    sealed = name == 'sealed'
    root = Path('/data/hw1-sealed/run1/fact3') if sealed else ROOT / 'gpu_job/fact3'
    stem = 'fixround_' + name
    baseline_path = (Path('/data/hw1-sealed/run1/fact2_recheck/int4_answers.jsonl') if sealed else
                     ROOT / ('eval/results/MVP4_dev_run12_answers.jsonl' if name == 'dev_run12' else
                             'gpu_job/fact2_recheck/dev_hw1_int4_answers.jsonl'))
    rows = M.questions(root / (stem + '_answers.jsonl'))
    audit_rows = M.questions(root / (stem + '_item3_answers.jsonl'))
    confirmed = M.questions(root / (stem + '_confirmed_answers.jsonl'))
    baseline = M.questions(baseline_path)
    previous = M.questions(root / (name + '_fact3_answers.jsonl'))
    assert rows == audit_rows == confirmed, 'Full recheck / audit mismatch'
    result = {'replies_checked_count': len(rows), 'full_audit_match_count': len(rows),
              'confirmed_replay_match_count': len(rows),
              'baseline_diff': difference(baseline, rows), 'previous_fact3_diff': difference(previous, rows)}
    before, after = ({r['id']: r for r in rs} for rs in (baseline, rows))
    result['baseline_restoration'] = []
    for ident in restore_ids:
        a, b = before[ident], after[ident]
        assert a['status'] == b['status'] == 'answer' and keys(a) == keys(b), 'Baseline claims not restored'
        result['baseline_restoration'].append({
            'id': ident, 'baseline_claim_count': len(a['claims']), 'final_claim_count': len(b['claims']),
            'baseline_claims_match_count': 1, 'baseline_reply_match_count': int(a['reply'] == b['reply']),
            'changed_claim_citation_count': sum(x.get('cite') != y.get('cite') for x, y in zip(a['claims'], b['claims'])),
            'changed_claim_extra_count': sum(x.get('quote_extra') != y.get('quote_extra') for x, y in zip(a['claims'], b['claims']))})
    result['notice_checks'] = []
    for ident in notice_ids:
        row = after[ident]
        count = sum('older (' in line or '較舊（' in line for line in row['reply'].splitlines())
        assert count == 1, 'Duplicate or missing older-value notice'
        result['notice_checks'].append({'id': ident, 'notice_count': count})
    if sealed:
        prior = {r['id']: r for r in previous}
        result['completed_prior_judges'] = []
        for judge in ('judge_A', 'judge_B'):
            judgments = M.questions(root / (judge + '.jsonl'))
            assert all('error' in r or 'factual_error' in r for r in judgments), 'Missing factual-error flag'
            errors = [r['id'] for r in judgments if r.get('error') is True or r.get('factual_error') is True]
            matches = [r['id'] for r in judgments if prior[r['id']]['reply'] == after[r['id']]['reply']]
            result['completed_prior_judges'].append({'judge_count': 1, 'judged_id_count': len(judgments),
                'judged_ids': [r['id'] for r in judgments], 'factual_error_count': len(errors), 'factual_error_ids': errors,
                'final_reply_match_count': len(matches), 'final_reply_match_ids': matches})
    (root / (stem + '_verification.json')).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--set', choices=('dev_run12', 'dev_hw1_int4', 'sealed'), required=True)
    ap.add_argument('--restore-id', action='append', default=[])
    ap.add_argument('--notice-id', action='append', default=[])
    args = ap.parse_args()
    try:
        verify(args.set, args.restore_id, args.notice_id)
    except Exception as exc:
        if args.set == 'sealed':
            raise SystemExit('Sealed verification failed; no input content emitted (' + type(exc).__name__ + ')') from None
        raise


if __name__ == '__main__':
    main()

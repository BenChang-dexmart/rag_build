"""Probe the pinned check/render path with explicit, non-generated DEMO-shaped claims."""
import copy
import json
from pathlib import Path
import re
import sys

from trace import HERE, ROOT, RUNTIME, inventory, mvp4, retrieve, write


def run_case(name, question, passages, claims):
    raw = {'status': 'answer', 'answer_type': 'detailed', 'claims': claims}
    ans = mvp4.answer({'id': name, 'question': question},
                      {'text': json.dumps(raw, ensure_ascii=False)}, passages)
    return {'name': name, 'synthetic': True, 'question': question,
            'input_claims': claims, 'passages': [c['chunk_id'] for c in passages],
            'output': ans,
            'revision_pairs': [mvp4.revision_pairs(c) for c in ans['claims']]}


def main():
    targets = inventory(retrieve.load_chunks())
    qs = json.loads((HERE / 'queries.json').read_text())
    cases = []
    for target in targets:
        if target['group'] != 'Q1' or target['evidence'] != 'bits 0–6':
            continue
        c = target['chunk']
        bit_claims = []
        for bit in range(7):
            line = next(ln for ln in c['text'].splitlines() if f'(bit {bit})' in ln)
            bit_claims.append({'text': line.lstrip('- '), 'passage': 1, 'quote': line})
        cases.append(run_case(c['doc_id'] + '_bits4to6', qs[0]['question'], [c], bit_claims[4:]))
        cases.append(run_case(c['doc_id'] + '_all7_checker_only', qs[0]['question'], [c], bit_claims))
        cases.append(run_case(c['doc_id'] + '_first4_only', qs[0]['question'], [c], bit_claims[:4]))
        # Can one claim carry bits 4-6 with a multi-line quote (prompt rule 1 says one line)?
        cases.append(run_case(c['doc_id'] + '_bits4to6_one_multiline_claim', qs[0]['question'], [c],
                              [{'text': '; '.join(b['text'] for b in bit_claims[4:]), 'passage': 1,
                                'quote': '\n'.join(b['quote'] for b in bit_claims[4:])}]))
    en = next(t['chunk'] for t in targets if t['evidence'] == 'en p13 VR row')
    zh = next(t['chunk'] for t in targets if t['evidence'] == 'zh p9 A1')
    foot = next(t['chunk'] for t in targets if t['evidence'] == 'zh p2 firmware footnote')
    en_claim = {'text': '英文手冊的轉速命令來源預設是內部電位器 VR。',
                'passage': 1, 'quote': 'Internal Potentiometer VR (Default)'}
    zh_quote = next(ln.split('[中英版不一致')[0] for ln in zh['text'].splitlines()
                    if ln.startswith('預設轉速調整方式'))
    zh_claim = {'text': '中文手冊預設轉速調整方式為使用外部類比 A1(電壓)調速。',
                'passage': 2, 'quote': zh_quote}
    foot_claim = {'text': 'C.02 以前出廠預設轉速設定方法為內部類比設定 VR。',
                  'passage': 3, 'quote': next(ln for ln in foot['text'].splitlines()
                                             if ln.startswith('*1. 產品版本 C.02'))}
    for name, claims in [('en_only', [en_claim]), ('zh_only', [zh_claim]),
                         ('en_zh', [en_claim, zh_claim]),
                         ('en_zh_footnote', [en_claim, zh_claim, foot_claim])]:
        cases.append(run_case(name, qs[3]['question'], [en, zh, foot], copy.deepcopy(claims)))
    pair = mvp4.PAIR_RX.match(next(m[2] for m in mvp4.TAG_RX.finditer(zh['text'])
                                  if m[1] == '中英版不一致'))
    assert pair
    sides = {pair[1]: pair[3], pair[4]: pair[6]}
    # Positive control: the winner text exactly matches related()'s annotation value.
    matched = zh_claim | {'text': sides['zh']}
    cases.append(run_case('annotation_matching_winner_control', qs[3]['question'],
                          [en, zh, foot], copy.deepcopy([en_claim, matched])))
    en_normal = en_claim | {'text': '英文版預設是內部電位器 VR。',
                            'quote': 'Internal Potentiometer VR (Default)'}
    cases.append(run_case('short_quotes_both_languages', qs[3]['question'], [en, zh, foot],
                          copy.deepcopy([en_normal, zh_claim])))
    # Schema check is separate: mvp4.answer() does not enforce JSON schema itself.
    import jsonschema
    raw = {'status': 'answer', 'answer_type': 'detailed',
           'claims': cases[1]['input_claims']}
    try:
        jsonschema.validate(raw, mvp4.SCHEMA)
        schema_result = 'accepted'
    except jsonschema.ValidationError as error:
        schema_result = error.message
    rehearsal = [json.loads(ln) for ln in (ROOT / 'gpu_job/demo_2997be4/answers.jsonl')
                 .read_text().splitlines()]
    write('claim_checks.json', {'synthetic_cases': cases, 'schema_all7': schema_result,
          'schema_max_claims': mvp4.SCHEMA['properties']['claims']['maxItems'],
          'stored_rehearsal_rows': len(rehearsal),
          'stored_6041h_questions': [r['question'] for r in rehearsal if '6041' in r['question']],
          'stored_EV_default_speed_questions': [r['question'] for r in rehearsal
              if 'EV' in r['question'] and re.search('預設|default', r['question'], re.I)],
          'stored_claim_shape': sorted(rehearsal[0]['claims'][0])})
    for case in cases:
        print(case['name'], 'input', len(case['input_claims']),
              'kept', len(case['output']['claims']), 'dropped', case['output']['dropped'])
    print('schema seven claims:', schema_result)


if __name__ == '__main__':
    main()

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import build_hr
import flow
import hr

MATRIX = Path('/data/Dexmart/rag/gpu_job/e1/e1/replay/matrix.jsonl')
saved = {x['id']: x['reply'] for x in map(json.loads, MATRIX.open())}


def test_disabled(monkeypatch):
    monkeypatch.delenv('DEXRAG_HR', raising=False)
    assert len(saved) == 728
    for reply in saved.values():
        before = json.dumps(reply)
        assert json.dumps(flow.ask(SimpleNamespace(replay=True), '', fact=reply)) == before


def test_trigger(monkeypatch):
    monkeypatch.setenv('DEXRAG_HR', '1')
    def run(key):
        return flow.ask(object(), '', fact=saved[key])
    result = run('ds2-001')
    assert result['flow']['next'] == 'handoff'
    assert {'s015','s016'} <= {t['section'] for t in result['handoff']['tables'] if '|---' in t['text']}
    assert saved['dc-004']['status'] == 'abstain'
    assert run('dc-004')['route'] == 'hr_handoff'
    assert hr.apply(saved['dp-006'], 'zh') is saved['dp-006']
    for r in saved.values():
        if r['status'] == 'clarify':
            assert hr.apply(r, 'en') is r


def test_pin_table_is_answered(monkeypatch):
    monkeypatch.setenv('DEXRAG_HR', '1')
    reply = saved['ls-006']
    assert reply['status'] == 'answer'
    pin = {(t['doc_id'],t['table']) for t in build_hr.build(1)['tables'] if t['rules'] == ['pin']}
    cited = {k for c,x in hr.citations(reply) for k in hr.source_tables(c,x['quote'],x['text'])}
    assert cited and cited <= pin
    assert flow.ask(SimpleNamespace(replay=True), '', fact=reply) is reply


def test_registry_versions():
    old, new = build_hr.build(1), build_hr.build()
    assert json.loads((hr.ROOT/'hr_registry.json').read_text()) == new
    assert new['version'] == 2
    assert all(set(t['rules']) <= set(hr.NAMES) for t in new['tables'])
    # Version 2 is version 1 in the same order, without the pin rule and the tables only it registered.
    fields = lambda t: {k:v for k,v in t.items() if k != 'near'}
    kept = [fields(t) | {'rules':[r for r in t['rules'] if r != 'pin']} for t in old['tables']]
    assert [fields(t) for t in new['tables']] == [t for t in kept if t['rules'] or t['station']]


def test_long():
    t = next(t for t in hr.load()['tables'] if t['rows'] > 30)
    assert hr.render(t, 'en')['text'].splitlines() == [t['header']]


def test_digest(tmp_path):
    path = tmp_path / 'bad.json'
    path.write_text('{"sha256":"bad"}')
    with pytest.raises(ValueError, match='sha256'):
        hr.load(path)

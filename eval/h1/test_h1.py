import hashlib
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import build_hr
import flow
import hr
from demo import server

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
    old, new = build_hr.build(1), build_hr.build(2)
    digest = hashlib.sha256(build_hr.dumps(old).encode()).hexdigest()
    assert digest == 'f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513'
    # Version 2 is version 1 in the same order, without the pin rule and the tables only it registered.
    fields = lambda t: {k:v for k,v in t.items() if k != 'near'}
    kept = [fields(t) | {'rules':[r for r in t['rules'] if r != 'pin']} for t in old['tables']]
    assert [fields(t) for t in new['tables']] == [t for t in kept if t['rules'] or t['station']]


# fable-h1c.md section 3, registered before the build.
WHOLE = {
    'pdo': {'canopen-en':[33,47,48,49,50,52,73,76,77,79,82,83,85,88,89,90,91,92,138,139,140],
            'canopen-zh':[34,48,49,51,72,75,76,78,81,82,84,87,88,89,90,91,132,133,134],
            'cia402':[40,41,42], 'lc1-com':[52,56,57]},
    'note': {'canopen-en':[74,76,77,78,79], 'canopen-zh':[73,75,76,77,78]},
    'dip': {'canopen-en':[69], 'canopen-zh':[68], 'dev-ss':[12,13,14], 'ev-ss-en':[13,14], 'ev-um':[21,100]}}
ROWS = {('afs-ss-en',25):1, ('bvp-com-en',36):1, ('bvp-com-zh',35):1, ('dev-com-en',35):1, ('dev-com-zh',35):1,
        ('lc1-com',36):1, ('dev-um-en',5):2, ('dev-um-zh',4):2, ('ev-com-en',0):4, ('ev-ss-en',5):1, ('ev-ss-en',30):1,
        ('ev-ss-en',31):1, ('ev-ss-zh',5):1, ('ev-ss-zh',10):6, ('ev-ss-zh',19):2, ('ev-ss-zh',20):2, ('ev-ss-zh',21):1,
        ('ev-um',6):6, ('ev-um',155):2}


def test_registry_v3():
    reg = build_hr.build()
    assert json.loads((hr.ROOT/'hr_registry.json').read_text()) == reg
    assert reg['version'] == 3 and len(reg['src_sha256']) == 28
    tabs = reg['tables']
    for rule, docs in WHOLE.items():
        got = {(t['doc_id'],t['table']) for t in tabs if rule in t['rules']}
        assert got == {(d,n) for d,ns in docs.items() for n in ns}, rule
    assert {(t['doc_id'],t['table']):len(t['station']) for t in tabs if t['station']} == ROWS
    assert not any('dip' in t['rules'] for t in tabs if t['station'])
    rows = lambda rule: sum(t['rows'] for t in tabs if rule in t['rules'])
    assert (rows('pdo'), rows('note'), rows('dip'), sum(ROWS.values())) == (1644, 450, 61, 37)
    assert (len(tabs), sum(t['rows'] if t['rules'] else len(t['station']) for t in tabs), reg['total']) == (78, 1876, 12309)


def quoting(doc, table, start):
    """A stored-form answer that quotes one whole source row, the only row of the table that starts with `start`."""
    sl = hr.mvp4.src_lines(doc)
    line, = [i for i in hr.mvp4.row_tables(doc)[table]['rows'] if sl[i][2].startswith(start)]
    page, _, raw = sl[line]
    chunk = next(c for c in hr.load()['chunks'].values() if c['doc_id'] == doc and raw in c['text'].splitlines()
                 and c['pages'][0] <= page <= c['pages'][-1])
    assert hr.source_rows(chunk, raw) == [(table,line)]
    return dict(status='answer', reply='r', claims=[dict(text='t', quote=raw, doc_id=doc, pages=[page,page])],
                timings={}, model='m', trace=dict(chunk_ids=[chunk['chunk_id']], dropped=[], llm_raw=''))


@pytest.mark.parametrize('doc,table,start,classes', [
    ('bvp-com-en', 36, '| 09-19 |', ['dip']),
    ('bvp-com-en', 36, '| 09-20 |', None),
    ('lc1-com', 36, '| 09-19 |', ['dip']),
    ('ev-ss-zh', 5, '| 高速數位輸出信號 |', ['dip']),
    ('ev-ss-zh', 5, '| 高電流輸出 |', None),
    ('lc1-com', 57, '| 4 |', ['pdo']),
    ('bvp-com-en', 14, '| Slave ID |', None),
])
def test_cited_row(monkeypatch, doc, table, start, classes):
    monkeypatch.setenv('DEXRAG_HR', '1')
    reply = quoting(doc, table, start)
    got = flow.ask(SimpleNamespace(replay=True), '', fact=reply)
    if classes is None:
        assert got is reply
    else:
        assert got['handoff']['class'] == classes
        assert (doc,hr.load()['tabs'][doc,table]['title']) in {(t['doc_id'],t['title']) for t in got['handoff']['tables']}


def test_later_step_is_checked(monkeypatch):
    """The controller's further step can replace the fact reply; what it returns goes through the same exit."""
    further = {k:v for k,v in quoting('lc1-com', 57, '| 4 |').items() if k != 'trace'} | {'route':'reasoning'}
    monkeypatch.setattr(flow.reason, 'ask_live', lambda *a, **k: dict(further))
    fact = saved['dp-006']
    ask = lambda: flow.ask(SimpleNamespace(), '', fact=fact, ctl={'next':'diagnosis','reason':''})
    monkeypatch.setenv('DEXRAG_HR', '1')
    assert ask()['handoff']['class'] == ['pdo']
    monkeypatch.setenv('DEXRAG_HR', '0')
    assert ask()['reply'] == 'r'


def test_long():
    t = next(t for t in hr.load()['tables'] if t['rows'] > 30)
    assert hr.render(t, 'en')['text'].splitlines() == [t['header']]


def test_load_refuses(tmp_path):
    good = json.loads((hr.ROOT/'hr_registry.json').read_text())
    def refused(match, reg, **kw):
        path = tmp_path/'bad.json'
        path.write_text(json.dumps(reg))
        with pytest.raises(ValueError, match=match):
            hr.load.__wrapped__(path, **kw)
    refused('version', build_hr.build(2))
    refused('version', {})
    tables = [dict(good['tables'][0], rules=['pin'])]+good['tables'][1:]
    refused('class', good | {'tables':tables})
    refused('chunks sha256', good | {'sha256':'bad'})
    src = tmp_path/'src'
    shutil.copytree(hr.ROOT/'corpus_v3/src', src)
    assert hr.load.__wrapped__(src=src)['version'] == 3
    one = src/'rms1-cal.md'
    text = one.read_text('utf-8')
    one.write_text(text[:-2]+'X'+text[-1:], 'utf-8')
    refused('src sha256.*rms1-cal', good, src=src)
    one.unlink()
    refused('src sha256.*rms1-cal', good, src=src)


def test_engine_refuses_to_start(monkeypatch, tmp_path):
    class Loaded(Exception):
        pass
    def stop():
        raise Loaded
    monkeypatch.setattr(server.retrieve, 'load_chunks', stop)  # the first heavy step
    path = tmp_path/'v2.json'
    path.write_text(build_hr.dumps(build_hr.build(2)))
    load = hr.load.__wrapped__
    monkeypatch.setattr(hr, 'load', lambda: load(path))
    monkeypatch.setenv('DEXRAG_HR', '1')
    with pytest.raises(ValueError, match='version'):
        server.DemoEngine(device='cpu')
    monkeypatch.setenv('DEXRAG_HR', '0')
    with pytest.raises(Loaded):
        server.DemoEngine(device='cpu')


def test_engine_has_one_exit(monkeypatch):
    monkeypatch.delenv('DEXRAG_REASON', raising=False)
    monkeypatch.setattr(flow.reason, 'ask_live', lambda *a, **k: 'reasoning')
    monkeypatch.setattr(flow, 'ask', lambda *a, **k: 'flow')
    engine = SimpleNamespace(_ask_fact=lambda q: 'fact')
    ask = lambda mode=None: server.DemoEngine.ask(engine, 'q', mode=mode)
    monkeypatch.setenv('DEXRAG_HR', '1')
    assert ask() == 'flow'
    for mode in ('general','think'):
        with pytest.raises(ValueError, match='DEXRAG_HR'):
            ask(mode)
    monkeypatch.setenv('DEXRAG_REASON', '1')
    with pytest.raises(ValueError, match='DEXRAG_HR'):
        ask()
    monkeypatch.setenv('DEXRAG_HR', '0')
    assert ask() == 'reasoning'
    monkeypatch.delenv('DEXRAG_REASON')
    assert (ask('general'), ask('think'), ask()) == ('fact','reasoning','flow')

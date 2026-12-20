"""Registry version 4 is tested with a list made from the expected one (h1d-expected.json), never with hr_list.json."""
import hashlib
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import build_hr
import flow
import hr
from demo import server
from eval.h1 import view

MATRIX = Path('/data/Dexmart/rag/gpu_job/e1/e1/replay/matrix.jsonl')
LOAD = hr.load
V3_SHA256 = '9ecd0b7ab86fcd85fea824905c81091051065843374151571b653e5a9433a112'  # hr_registry.json at 578ff13
saved = {x['id']: x['reply'] for x in map(json.loads, MATRIX.open())}


def verdict(x):
    """A line of h1d-expected.json as a verdict; the letter is a stand-in, the expected list has none."""
    return dict(doc_id=x['doc_id'], table=x['table'], pdo='a' if x['pdo'] else False, note=x['note'],
                note_at=['above'] if x['note'] else [], dip=x['dip'] or 'none', uncertain=False, why='expected', defect='')


def answer(root, stage, change={}):
    """Answer every pack of a stage as the expected list does; change: {(doc, table): fields} that answer otherwise."""
    expected = {(x['doc_id'],x['table']):verdict(x) for x in json.loads(view.brief('h1d-expected.json'))}
    expected |= {k:verdict(dict(doc_id=k[0],table=k[1],pdo=False,note=False,dip=[])) | expected.get(k,{}) | v
                 for k,v in change.items()}
    folder, got = (root/x for x in view.STAGES[stage])
    for path in folder.glob('*.jsonl'):
        out = []
        for x in map(json.loads,path.read_text().splitlines()):
            keys = [(x['doc_id'],t['table']) for t in x.get('tables',[x])]
            out += [expected[k] for k in keys if k in expected]
            out.append(dict(doc_id=x['doc_id'],page=x.get('page'),none=[n for d,n in keys if (d,n) not in expected]))
        (got/path.name).write_text(view.jsonl(out))


def first_packs(root):
    P = view.population()
    packs = view.sheets(P['view'], P['judged'])
    view.put(root, 'first', packs, 'p')
    return packs


@pytest.fixture(scope='module')
def fake(tmp_path_factory):
    """The whole pipeline, both viewers answering as the expected list does."""
    root = tmp_path_factory.mktemp('view')
    first_packs(root)
    answer(root, 'first')
    view.second(root)
    answer(root, 'second')
    view.arb(root)
    audit = view.merge(root, root/'hr_list.json')
    (root/'hr_registry.json').write_text(build_hr.dumps(build_hr.build(4, root/'hr_list.json')))
    return SimpleNamespace(root=root, audit=audit, list=root/'hr_list.json', registry=root/'hr_registry.json')


@pytest.fixture
def load():
    return LOAD.__wrapped__


@pytest.fixture(autouse=True)
def served(fake, monkeypatch):
    monkeypatch.setattr(hr, 'load', lambda: LOAD(fake.registry))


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
    reg = build_hr.build(3)
    assert hashlib.sha256(build_hr.dumps(reg).encode()).hexdigest() == V3_SHA256
    tabs = reg['tables']
    for rule, docs in WHOLE.items():
        got = {(t['doc_id'],t['table']) for t in tabs if rule in t['rules']}
        assert got == {(d,n) for d,ns in docs.items() for n in ns}, rule
    assert {(t['doc_id'],t['table']):len(t['station']) for t in tabs if t['station']} == ROWS


def test_registry_v4(fake):
    raw = fake.registry.read_text()
    assert build_hr.dumps(build_hr.build(4, fake.list)) == raw
    reg = json.loads(raw)
    assert reg['version'] == 4 and reg['list_sha256'] == hashlib.sha256(fake.list.read_bytes()).hexdigest()
    tabs = reg['tables']
    count = lambda rule: sum(rule in t['rules'] for t in tabs)
    stations = [len(t['station']) for t in tabs if t['station']]
    assert (count('pdo'), count('note'), count('dip'), len(stations), sum(stations)) == (46, 14, 9, 18, 33)
    assert (len(tabs), build_hr.registered_rows(reg), reg['total']) == (81, 1910, 12309)


def test_list_is_checked(fake, tmp_path):
    def refused(match, change):
        bad = json.loads(fake.list.read_text())
        change(bad, next(x for x in bad['entries'] if (x['doc_id'],x['table']) == ('ev-ss-zh',19)))
        path = tmp_path/'list.json'
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError, match=match):
            build_hr.build(4, path)
    flip = lambda s: ('1' if s[0] == '0' else '0')+s[1:]
    refused('title', lambda l,x: x.update(title=x['title'][:-1]+'改'))
    refused('header', lambda l,x: x.update(header=x['header']+' '))
    refused('row 441', lambda l,x: x['dip'][0].update(text=x['dip'][0]['text'].replace('8','9',1)))
    refused('row 40', lambda l,x: x['dip'][0].update(line=40))
    refused('no table', lambda l,x: x.update(table=999))
    refused('twice', lambda l,x: l['entries'].append(x))
    refused('no class', lambda l,x: x.update(dip=[]))
    refused('src_sha256.*ev-ss-zh', lambda l,x: l['src_sha256'].update({'ev-ss-zh':flip(l['src_sha256']['ev-ss-zh'])}))
    refused('chunks_sha256', lambda l,x: l.update(chunks_sha256=flip(l['chunks_sha256'])))
    refused('version', lambda l,x: l.update(version=3))


def quoting(doc, table, start):
    """A stored-form answer that quotes one whole source row: source line `start`, or the only row that starts with it."""
    sl = hr.mvp4.src_lines(doc)
    line, = [i for i in hr.mvp4.row_tables(doc)[table]['rows'] if i == start or sl[i][2].startswith(str(start))]
    page, _, raw = sl[line]
    chunk = next(c for c in hr.load()['chunks'].values() if c['doc_id'] == doc and raw in c['text'].splitlines()
                 and c['pages'][0] <= page <= c['pages'][-1])
    assert (table,line) in hr.source_rows(chunk, raw)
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
    ('ev-ss-zh', 19, 441, ['dip']),
    ('ev-ss-zh', 19, 442, None),
    ('ev-um', 155, 3974, None),
    ('canopen-en', 86, '| SVOFF |', ['note']),
])
def test_cited_row(monkeypatch, doc, table, start, classes):
    monkeypatch.setenv('DEXRAG_HR', '1')
    reply = quoting(doc, table, start)
    got = flow.ask(SimpleNamespace(replay=True), '', fact=reply)
    if classes is None:
        assert got is reply
    else:
        assert len(hr.source_rows(hr.load()['chunks'][reply['trace']['chunk_ids'][0]], reply['claims'][0]['quote'])) == 1
        assert got['handoff']['class'] == classes
        assert (doc,hr.load()['tabs'][doc,table]['title']) in {(t['doc_id'],t['title']) for t in got['handoff']['tables']}


def test_later_step_does_not_run(monkeypatch):
    """The release looks up only (PLAN 9.20, PM 2026-12-20): no further step can replace the checked fact reply."""
    calls = []
    further = {k:v for k,v in quoting('lc1-com', 57, '| 4 |').items() if k != 'trace'} | {'route':'reasoning'}
    monkeypatch.setattr(flow.reason, 'ask_live', lambda *a, **k: calls.append(1) or dict(further))
    fact = saved['dp-006']
    ask = lambda: flow.ask(SimpleNamespace(), '', fact=fact, ctl={'next':'diagnosis','reason':''})
    monkeypatch.setenv('DEXRAG_HR', '1')
    got = ask()
    assert got['reply'].startswith(fact['reply']) and got['flow']['next'] == 'handoff' and not calls
    monkeypatch.setenv('DEXRAG_HR', '0')
    assert ask()['reply'] == 'r' and calls


def test_long():
    t = next(t for t in hr.load()['tables'] if t['rows'] > 30)
    assert hr.render(t, 'en')['text'].splitlines() == [t['header']]


def test_load_refuses(load, fake, tmp_path):
    good = json.loads(fake.registry.read_text())
    def refused(match, reg, **kw):
        path = tmp_path/'bad.json'
        path.write_text(json.dumps(reg))
        with pytest.raises(ValueError, match=match):
            load(path, **kw)
    refused('version', build_hr.build(2))
    refused('version', build_hr.build(3))
    refused('list_sha256', {k:v for k,v in good.items() if k != 'list_sha256'})
    refused('version', {})
    tables = [dict(good['tables'][0], rules=['pin'])]+good['tables'][1:]
    refused('class', good | {'tables':tables})
    refused('chunks sha256', good | {'sha256':'bad'})
    src = tmp_path/'src'
    shutil.copytree(hr.ROOT/'corpus_v3/src', src)
    assert load(fake.registry, src=src)['version'] == 4
    one = src/'rms1-cal.md'
    text = one.read_text('utf-8')
    one.write_text(text[:-2]+'X'+text[-1:], 'utf-8')
    refused('src sha256.*rms1-cal', good, src=src)
    one.unlink()
    refused('src sha256.*rms1-cal', good, src=src)


def test_engine_refuses_to_start(load, monkeypatch, tmp_path):
    class Loaded(Exception):
        pass
    def stop():
        raise Loaded
    monkeypatch.setattr(server.retrieve, 'load_chunks', stop)  # the first heavy step
    path = tmp_path/'v2.json'
    path.write_text(build_hr.dumps(build_hr.build(2)))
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


def test_packs(fake):
    """564 pages and 1,021 tables, each once; at most 45 pages; every page of a table has an image in the pack."""
    P = view.population()
    packs = [list(map(json.loads,p.read_text().splitlines())) for p in sorted((fake.root/'packs').glob('*.jsonl'))]
    pages = [(x['doc_id'],x['page']) for lines in packs for x in lines]
    keys = [(x['doc_id'],t['table']) for lines in packs for x in lines for t in x['tables']]
    assert (len(P['pop_pages']), len(P['ext_pages']), len(P['rest_pages'])) == (520, 44, 215)
    assert len(pages) == len(set(pages)) == 564 and set(pages) == P['view']
    assert len(keys) == len(set(keys)) == 1021 and set(keys) == P['judged']
    assert max(map(len,packs)) <= 45
    for lines in packs:
        images = {x['image'] for x in lines}
        for x in lines:
            for t in x['tables']:
                a, b = t['pages']
                assert {str(view.image(x['doc_id'],p)) for p in range(a,b+1)} <= images | set(t.get('more_images',{}).values())


def test_packs_tell_nothing(fake, disputed):
    """No question, switch name, registry or expected verdict in what the viewers and the arbiter get."""
    questions = [x for p in [*hr.ROOT.glob('eval/*/dev_*.jsonl'),hr.ROOT/'eval/mvp3_dev.jsonl']
                 for x in map(json.loads,p.open()) if x.get('id') and x.get('question')]
    assert len(questions) >= 728
    ids = re.compile(r'(?<![\w-])(?:'+'|'.join(sorted({re.escape(x['id']) for x in questions}))+r')(?![\w-])')
    table = {'table','title','header','pages','rows_total','rows'}
    page = {'doc_id','page','image','tables'}
    case = {'doc_id','images','verdicts'}|table
    for root, folder, names in ((fake.root,'packs',page), (fake.root,'packs2',page), (disputed.root,'packs2',page),
                                (disputed.root,'packs_arb',case)):
        lines = [json.loads(l) for p in sorted((root/folder).glob('*.jsonl')) for l in p.read_text().splitlines()]
        text = json.dumps(lines,ensure_ascii=False)
        assert lines and 'DEXRAG' not in text and not ids.search(text)
        assert not [x['id'] for x in questions if json.dumps(x['question'],ensure_ascii=False)[1:-1] in text]
        assert all(x.keys() == names for x in lines)
        assert all(t.keys()-{'more_images'} == table for x in lines for t in x.get('tables',[]))


def test_pipeline(fake):
    audit = fake.audit
    assert all(v['ok'] for v in audit.values() if isinstance(v,dict) and 'ok' in v)
    assert [audit['coverage'][k] for k in ('judged','population','extension')] == [1021, 661, 45]
    assert (audit['sample']['of'], audit['rest']['pages'], audit['second']['differ']) == (60, 30, 0)
    # What the expected list changes in version 3: four tables added, one removed, two with fewer rows.
    assert [(x['doc_id'],x['table'],x['kind']) for x in audit['changes']['items']] == [
        ('afs-ss-en',40,'added'), ('canopen-en',86,'added'), ('canopen-zh',85,'added'), ('ev-ss-zh',19,'changed'),
        ('ev-ss-zh',20,'changed'), ('ev-um',5,'added'), ('ev-um',155,'removed')]
    assert {x['by'] for x in audit['changes']['items']} == {'v1+v2'}


@pytest.fixture(scope='module')
def disputed(fake, tmp_path_factory):
    """The second viewer reads a sampled table and a table outside the population otherwise; the arbiter follows once."""
    root = tmp_path_factory.mktemp('disputed')
    first_packs(root)
    answer(root, 'first')
    view.second(root)
    key = json.loads((root/'second_key.json').read_text())
    seen = {k for ks in view.answers(root,'second')['missing'].values() for k in ks}
    unseen = min(seen-view.population()['judged'])
    sampled = tuple(key['sample']['plain'][0])
    answer(root, 'second', {sampled:dict(pdo='b',why='second'), unseen:dict(note=True,note_at=['below'],why='second')})
    view.arb(root)
    answer(root, 'arbiter', {sampled:dict(pdo='b',why='保守列入：兩種讀法都通'), unseen:dict(why='沒有系列名')})
    return SimpleNamespace(root=root, sampled=sampled, unseen=unseen)


def test_disputes(disputed):
    root = disputed.root
    path = root/'packs_arb/r01.jsonl'
    before = path.read_text()
    cases = {(x['doc_id'],x['table']):x for x in map(json.loads,before.splitlines())}
    assert cases.keys() == {disputed.sampled,disputed.unseen}
    assert {bool(v['pdo']) for v in cases[disputed.sampled]['verdicts']} == {False,True}
    view.arb(root)
    assert path.read_text() == before
    audit = view.merge(root, root/'hr_list.json')
    assert audit['sample']['wrong'] == [disputed.sampled] and audit['sample']['ok']
    assert audit['rest']['value'] == 0 and audit['cautious']['value'] == 1
    entry, = [x for x in json.loads((root/'hr_list.json').read_text())['entries'] if (x['doc_id'],x['table']) == disputed.sampled]
    assert (entry['pdo'], entry['by']) == ('b', 'arbiter')


def test_verdict_lines():
    k = 'ev-ss-zh', 19
    good = dict(doc_id=k[0],table=k[1],pdo=False,note=False,note_at=[],dip='none',uncertain=False,why='',defect='')
    bad = lambda **x: view.parse(good|x,k)[1]
    assert not bad() and not bad(dip=[441])
    assert bad(dip=[440]) and bad(dip='441') and bad(dip=['441']) and bad(pdo=True) and bad(note='true')
    text = lambda s: view.parse(good|dict(dip_text=[s]),k)[0]
    assert text('SW2')['unresolved'] == ['SW2']  # more than one row begins with it
    assert text('none such')['unresolved'] == ['none such']
    found, wrong = view.parse(good|dict(doc_id='bvp-com-en',table=36,dip_text=['09-19']),('bvp-com-en',36))
    assert (found['dip'], found['unresolved'], wrong) == ([744], [], [])
    rows = list(view.tables()[k]['rows'])
    assert view.sig(view.parse(good|dict(dip=rows),k)[0]) == view.sig(view.parse(good|dict(dip='all'),k)[0])


def test_unfinished_answers(fake, tmp_path):
    """check names what is missing or malformed, the next step refuses, and packs that have answers are not replaced."""
    packs = first_packs(tmp_path)
    answer(tmp_path, 'first')
    one, two, *_ = sorted((tmp_path/'v1').glob('*.jsonl'))
    two.unlink()
    a = view.answers(tmp_path, 'first')
    assert list(a['missing']) == [two.name] and not a['bad']
    with pytest.raises(SystemExit, match='not finished'):
        view.second(tmp_path)
    x = next(x for x in packs[0] if x['tables'])
    again = dict(doc_id=x['doc_id'],page=x['page'],none=[x['tables'][0]['table']])
    one.write_text(one.read_text()+view.jsonl([again])+'{"doc_id":')
    bad = view.answers(tmp_path, 'first')['bad']
    assert len(bad) == 2 and 'second verdict' in bad[0] and 'unreadable' in bad[1]
    with pytest.raises(SystemExit, match='already has answers'):
        view.put(tmp_path, 'first', packs[1:], 'p')
    answer(tmp_path, 'first')
    first_packs(tmp_path)
    view.second(tmp_path)
    text = lambda root: {p.name:p.read_text() for p in (root/'packs2').glob('*.jsonl')}
    assert text(tmp_path) == text(fake.root)

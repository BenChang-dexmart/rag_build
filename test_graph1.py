import json
from pathlib import Path

import graph1


def edge(key, product='p1', aliases=(), dst='cause', doc='manual', page=1, rel='caused_by'):
    return {
        'src': {'kind': key.split(':', 1)[0], 'key': key, 'product': product},
        'aliases': list(aliases),
        'rel': rel,
        'dst': {'kind': 'cause', 'key': dst},
        'text': dst,
        'doc_id': doc,
        'page': page,
    }


def set_edges(monkeypatch, records):
    monkeypatch.setattr(graph1, 'load', lambda: records)


def test_numeric_normalization():
    assert graph1.normalize('閃五下') == 'blink:5'
    assert graph1.normalize('閃爍五次') == 'blink:5'
    assert graph1.normalize('flashes five times') == 'blink:5'
    assert graph1.normalize('5 blinks') == 'blink:5'
    assert graph1.normalize('５號') == 'alarm:5'
    assert graph1.normalize('AL-05') == 'alarm:5'
    assert graph1.normalize('alarm 5') == 'alarm:5'
    assert graph1.normalize('錯誤碼 5') == 'alarm:5'
    assert graph1.normalize('03-13', 'parameter') == 'param:03-13'


def test_generic_alias_matching_and_product_filter(monkeypatch):
    records = [
        edge('signal:brake-release', aliases=['制動解除', 'Brake Release'], product='p1'),
        edge('signal:brake-release', aliases=['制動解除'], product='p2', doc='other'),
        edge('protocol:cyclic-sync', aliases=['Cyclic-Sync', '循環同步'], product='p1'),
    ]
    set_edges(monkeypatch, records)
    assert graph1.link('請檢查 制動 解除 訊號', ['p1']) == ['signal:brake-release']
    assert graph1.link('cyclic sync lost', ['p1']) == ['protocol:cyclic-sync']
    assert graph1.link('制動解除', ['p2']) == ['signal:brake-release']
    assert graph1.link('Brake Release', ['p2']) == []
    assert graph1.link('Brake Release', ['missing']) == []


def test_numeric_families_require_indexed_nodes(monkeypatch):
    records = [
        edge('blink:5'), edge('alarm:5'), edge('alarm:5', aliases=['E05']),
        edge('param:03-13'), edge('protocol:exception-response', aliases=['02h', '0x02']),
        edge('protocol:emcy-2310', aliases=['2310h']),
    ]
    set_edges(monkeypatch, records)
    assert 'blink:5' in graph1.link('閃 5 下表示什麼?', ['p1'])
    assert 'blink:5' in graph1.link('flashes five times', ['p1'])
    assert 'alarm:5' in graph1.link('５號警報', ['p1'])
    assert 'alarm:5' in graph1.link('AL-05', ['p1'])
    assert 'alarm:5' in graph1.link('E05 appears', ['p1'])
    assert graph1.link('E06 appears', ['p1']) == []
    assert 'param:03-13' in graph1.link('parameter 03-13', ['p1'])
    assert 'protocol:exception-response' in graph1.link('exception 0x02', ['p1'])
    assert 'protocol:exception-response' in graph1.link('exception 02h', ['p1'])
    assert 'protocol:emcy-2310' in graph1.link('EMCY 2310h', ['p1'])


def test_pages_direct_first_hop_and_dedupe(monkeypatch):
    records = [
        edge('alarm:5', dst='cause-a', doc='d1', page=2),
        edge('alarm:5', dst='cause-b', doc='d1', page=2, rel='indicated_by'),
        edge('cause:a', dst='check-a', doc='d2', page=4),
    ]
    # Use a shared destination key so the second-hop edge is reachable.
    records[0]['dst']['key'] = 'cause:a'
    records[1]['dst']['key'] = 'cause:a'
    set_edges(monkeypatch, records)
    assert graph1.pages('alarm 5', ['p1'], hops=2) == [('d1', 2, 'cause-a'), ('d2', 4, 'check-a')]


def test_no_question_specific_literals_in_source():
    source = Path(graph1.__file__).read_text(encoding='utf8')
    code = '\n'.join(line.split('#', 1)[0] for line in source.splitlines())
    assert 'EBRAKE' not in code
    assert 'broadcast' not in code

import json
from pathlib import Path

import graph1


def edge(key, product='p1', aliases=(), dst='cause', doc='manual', page=1, rel='caused_by'):
    dst_kind=dst.split(':', 1)[0] if ':' in dst else 'cause'
    return {
        'src': {'kind': key.split(':', 1)[0], 'key': key, 'product': product},
        'aliases': list(aliases),
        'rel': rel,
        'dst': {'kind': dst_kind, 'key': dst},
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
    assert graph1.normalize('alarm error code 15') == 'alarm:15'
    assert graph1.normalize('fault code 20') == 'alarm:20'
    assert graph1.normalize('警報碼 4') == 'alarm:4'
    assert graph1.normalize('異警 15') == 'alarm:15'
    assert graph1.normalize('E-15') == 'alarm:15'
    assert graph1.normalize('E15') == 'alarm:15'
    assert graph1.normalize('E 15') == 'e15'
    assert graph1.normalize('blinking 20 times') == 'blink:20'
    assert graph1.normalize('flashing five times') == 'blink:5'
    assert graph1.normalize('03-13', 'parameter') == 'param:03-13'


def test_generic_alias_matching_and_product_filter(monkeypatch):
    records = [
        edge('signal:brake-release', aliases=['制動解除', 'Brake Release'], product='p1'),
        edge('signal:brake-release-other', aliases=['制動解除'], product='p2', doc='other'),
        edge('protocol:cyclic-sync', aliases=['Cyclic-Sync', '循環同步'], product='p1'),
    ]
    set_edges(monkeypatch, records)
    assert graph1.link('請檢查 制動 解除 訊號', ['p1']) == ['signal:brake-release']
    assert graph1.link('cyclic sync lost', ['p1']) == ['protocol:cyclic-sync']
    assert graph1.link('制動解除', ['p2']) == ['signal:brake-release-other']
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


def test_hex_tokens_only_link_protocol_object_bit_or_exception(monkeypatch):
    records = [edge(f'{kind}:code', aliases=['02h', '6041h', '0x02', 'E02h'])
               for kind in ('protocol', 'object', 'bit', 'exception', 'alarm', 'blink', 'param', 'condition')]
    # Numeric alarm aliases share the same hexadecimal search key.
    records.extend([edge('alarm:2', aliases=['02h', '0x02']),
                    edge('blink:2', aliases=['02h', '0x02'])])
    set_edges(monkeypatch, records)
    for token in ('02h', '6041h', '0x02', 'E02h', '０２ｈ'):
        for prefix in ('Modbus exception ', 'alarm reports Modbus exception ', '例外碼'):
            got = graph1.link(prefix + token + '回應', ['p1'])
            assert set(got) == {f'{kind}:code' for kind in ('protocol', 'object', 'bit', 'exception')}
    assert 'alarm:2' in graph1.link('警報 2，Modbus exception 02h', ['p1'])


def test_bare_numbers_need_alarm_wording_but_named_aliases_still_link(monkeypatch):
    set_edges(monkeypatch, [edge('alarm:2', aliases=['2', 'Overload']),
                           edge('blink:3', aliases=['3']),
                           edge('alarm:1234', aliases=['1234'])])
    for question in ('2 motors', '3 axes', '第 2 號馬達', '1234 registers'):
        assert graph1.link(question, ['p1']) == []
    assert graph1.link('警報 2', ['p1']) == ['alarm:2']
    assert graph1.link('閃 3 下', ['p1']) == ['blink:3']
    assert graph1.link('Overload', ['p1']) == ['alarm:2']
    for wording in ('alarm', '警報', '異警', '閃', 'blink', 'flash', 'ALM', 'AL-', '錯誤碼', '故障碼', '報警'):
        assert 'alarm:1234' in graph1.link(f'{wording} 1234', ['p1'])


def test_exception_chain_excludes_alarm_through_shared_nodes(monkeypatch):
    records = [
        edge('protocol:exception-response', aliases=['02h', '0x02'], dst='condition:bad-address'),
        edge('alarm:2', aliases=['02h', '0x02', 'Over load'], dst='condition:bad-address'),
        edge('alarm:2', dst='check:reset', rel='reset'),
        edge('condition:bad-address', dst='check:register', rel='check'),
    ]
    set_edges(monkeypatch, records)
    for token in ('02h', '0x02'):
        question = f'Modbus exception {token} after a register read. Is this motor overload?'
        linked = graph1.link(question, ['p1'])
        assert 'protocol:exception-response' in linked
        assert not any(key.startswith(('alarm:', 'blink:')) for key in linked)
        got = graph1.chain(question, ['p1'])
        assert got and not any(f['src']['key'].split(':',1)[0] in ('alarm','blink') for f in got)


def test_number_followed_by_hao_links_only_that_alarm(monkeypatch):
    set_edges(monkeypatch, [edge('alarm:2', aliases=['2', '02h', '0x02']),
                           edge('alarm:7', aliases=['7']),
                           edge('blink:2', aliases=['2', '02h', '0x02']),
                           edge('alarm:1234')])
    for wording in ('報 2 號', '跳出2號', '出現了 2 號', '顯示代碼2號',
                    '2 號警報', '2號異警', '2 號   警報', '報２號'):
        question = f'輸送帶連續跑了 7 秒才{wording}，保護條件是什麼？'
        assert graph1.link(question, ['p1']) == ['alarm:2']
        assert graph1.chain(question, ['p1'])[0]['src']['key'] == 'alarm:2'
    assert graph1.link('顯示 1234 號', ['p1']) == ['alarm:1234']
    for question in ('2號', '2 號腳位', '2 號軸', '第2號馬達', '第 2 號馬達', '顯示 12345 號',
                     '顯示02h號', '報0x02號'):
        assert graph1.link(question, ['p1']) == []
    assert graph1.link('報 2 號，Modbus 02h', ['p1']) == ['alarm:2']


def test_named_alarm_aliases_survive_words_and_hour_notation():
    for question, alarm in (
        ('BVP 驅動器出現 Overload，each axis 要檢查什麼？', 'alarm:2'),
        ('What does overvoltage mean for each axis on BVP?', 'alarm:4'),
        ('BVP 連續運轉 24h 後出現 Overload', 'alarm:2'),
        ('BVP 連續運轉 12h 後出現 Overload', 'alarm:2'),
        ('BVP Overload near the beach', 'alarm:2'),
    ):
        assert alarm in graph1.link(question, ['bvp'])


def test_equipment_numbers_do_not_link_real_alarms():
    for question in ('BVP CN1 的 3 號腳位接什麼', 'BVP 1 號軸和 2 號軸同時運轉'):
        assert not any(key.startswith(('alarm:', 'blink:')) for key in graph1.link(question, ['bvp']))


def test_numbered_alarm_three_links_real_alarm_not_equipment_numbers():
    assert 'alarm:3' in graph1.link('BVP 第 3 號警報是什麼', ['bvp'])
    for question in ('BVP CN1 的 3 號腳位接什麼', 'BVP 1 號軸和 2 號軸同時運轉'):
        assert not any(key.startswith(('alarm:', 'blink:')) for key in graph1.link(question, ['bvp']))


def test_alarm_blink_and_hex_real_world_surface_variants(monkeypatch):
    records=[edge('alarm:15'),edge('alarm:20'),edge('blink:20'),
             edge('alarm:15',aliases=['E-15','AL_15']),
             edge('protocol:exception-response',aliases=['0x0A','0Ah'])]
    set_edges(monkeypatch,records)
    assert 'alarm:15' in graph1.link('alarm error code 15', ['p1'])
    assert 'alarm:20' in graph1.link('fault code 20', ['p1'])
    assert 'alarm:15' in graph1.link('E-15', ['p1'])
    assert 'alarm:15' in graph1.link('AL_15', ['p1'])
    assert 'alarm:15' in graph1.link('異警 15', ['p1'])
    assert 'blink:20' in graph1.link('blinking 20 times', ['p1'])
    assert 'blink:20' in graph1.link('flashing 20 times', ['p1'])
    assert 'protocol:exception-response' in graph1.link('exception 0x0A', ['p1'])


def test_quote_derived_alarm_and_led_aliases_and_surface_variants(monkeypatch):
    alarm=edge('alarm:15',dst='cause:ext-error',doc='dev',page=28)
    alarm['quote']='| 15 | External stop | EXT-ERROR input is ON. |'
    led=edge('signal:STO',dst='check:sto-supply',doc='dev',page=28,rel='check')
    led['quote']='| Super-Fast Blink (30ms) | STO | STO1 or STO2 power not connected. |'
    set_edges(monkeypatch,[alarm,led])
    assert 'alarm:15' in graph1.link('external stop', ['p1'])
    assert 'signal:STO' in graph1.link('super-fast blink (30 ms period)', ['p1'])
    assert 'signal:STO' in graph1.link('急速閃爍', ['p1'])
    assert 'signal:STO' in graph1.link('STO supply', ['p1'])


def test_quote_derived_led_pattern_families(monkeypatch):
    quotes=[('signal:FAST','Fast Blink'),('signal:SLOW','Slow Blink'),
            ('signal:STEADY','Steady ON'),('signal:OFF','熄滅'),
            ('signal:QUICK','快速閃爍'),('signal:SLOWZH','慢速閃爍')]
    records=[]
    for key,pattern in quotes:
        row=edge(key,dst='state:led-state',rel='state_effect')
        row['quote']=f'| ALM-LED | {pattern} | normal state |'
        records.append(row)
    set_edges(monkeypatch,records)
    for question,key in [('fast blinking','signal:FAST'),('slow blink','signal:SLOW'),
                         ('steady on','signal:STEADY'),('熄滅','signal:OFF'),
                         ('快速閃爍','signal:QUICK'),('慢速閃爍','signal:SLOWZH')]:
        assert key in graph1.link(question,['p1'])


def test_quote_table_labels_link_peak_current_wording(monkeypatch):
    row=edge('product:series',dst='condition:current-rating',rel='supports')
    row['quote']='| Max. Peak Output Current | A | 45 |'
    set_edges(monkeypatch,[row])
    assert 'product:series' in graph1.link('peak output current', ['p1'])


def test_manual_term_synonyms_and_identifier_separator_variants(monkeypatch):
    records=[edge('protection:overvoltage-discharge',aliases=['過壓放電電壓']),
             edge('cause:regenerative-braking',aliases=['回生制動']),
             edge('protection:undervoltage',aliases=['低電壓']),
             edge('signal:EXT-ERROR',aliases=['EXT-ERROR input'])]
    set_edges(monkeypatch,records)
    assert 'protection:overvoltage-discharge' in graph1.link('overvoltage discharge', ['p1'])
    assert 'protection:overvoltage-discharge' in graph1.link('過壓放電', ['p1'])
    assert 'cause:regenerative-braking' in graph1.link('回生制動', ['p1'])
    assert 'cause:regenerative-braking' in graph1.link('regenerative braking', ['p1'])
    assert 'protection:undervoltage' in graph1.link('undervoltage', ['p1'])
    assert 'protection:undervoltage' in graph1.link('低電壓', ['p1'])
    for q in ('EXT-ERROR input','EXT ERROR input','EXT_ERROR input'):
        assert 'signal:EXT-ERROR' in graph1.link(q,['p1'])


def test_product_case_and_series_aliases(monkeypatch):
    records = [
        edge('alarm:13', product='dev', dst='cause:over-voltage'),
        edge('signal:m1-ready', product='m1', dst='cause:ready'),
        edge('protocol:canopen-sync', product='canopen', dst='cause:sync'),
    ]
    set_edges(monkeypatch, records)
    assert graph1.link('alarm 13', ['DEV']) == ['alarm:13']
    assert graph1._product_matches('EVDR', 'ev')
    assert graph1._product_matches('EVER', 'ev')
    assert graph1._product_matches('M1C', 'm1')
    assert graph1._product_matches('M1E', 'm1')
    assert graph1._product_matches('BVP', 'bvp')
    assert graph1._product_matches('LC1', 'lc1')
    assert graph1._product_matches('OMX', 'omx')
    assert graph1._product_matches('OMS', 'oms2')
    assert graph1._product_matches('AFS', 'afs')
    assert graph1._product_matches('RMS1', 'rms1')
    assert graph1._product_matches('CANopen', 'canopen')
    assert graph1.pages('alarm 13', ['DEV']) == [('manual', 1, 'cause:over-voltage')]


def test_alarm_prefix_does_not_match_english_word_endings(monkeypatch):
    set_edges(monkeypatch,[edge(f'alarm:{n}',product='dev') for n in (1,2,3,4)])
    for question in (
        'I use 2 motors at 220 V',
        'There are 3 LEDs on the front panel',
        'How long is the time 3 sec delay',
        'Use 4 wires for the brake',
        'There are 2 axes on the drive',
        'The drive shows E 15',
    ):
        assert graph1.link(question,['dev'])==[], question


def test_alarm_number_surfaces_do_not_match_prefix_of_longer_codes(monkeypatch):
    set_edges(monkeypatch,[edge(f'alarm:{n}',product='dev') for n in (1,2,10,12,21,24)])
    for question,expected in (('alarm 24','alarm:24'),('alarm 21','alarm:21'),
                              ('Alarm 10 on the drive','alarm:10'),('alarm 12','alarm:12')):
        assert graph1.link(question,['dev'])==[expected], question


def test_table_label_ngrams_skip_stopword_only_phrases(monkeypatch):
    phrases=('on the','is on','when the','and the','to the','the motor','set the')
    records=[]
    for i,phrase in enumerate(phrases):
        row=edge(f'param:label-{i}',product='dev')
        row['quote']=f'| {phrase} | value |'
        records.append(row)
    set_edges(monkeypatch,records)
    index=graph1._entity_index(records)
    for phrase in phrases:
        assert 'tokens:'+phrase not in index
    probes=(
        'Drive model N030 shows nothing on the display',
        'The rate is 1000 rpm and the motor vibrates',
        'The LED is on, what does that mean?',
        'When the drive starts, the LED flashes once',
        'What happens when the drive is on the table and the power is off?',
    )
    for question in probes:
        assert graph1.link(question,['dev'])==[], question


def test_same_node_key_in_excluded_product_is_not_linked(monkeypatch):
    set_edges(monkeypatch,[edge('alarm:13',product='ev'),edge('alarm:13',product='dev')])
    assert graph1.link('alarm 13',['ev'])==['alarm:13']
    assert graph1.link('alarm 13',['m1'])==[]


def test_destination_alias_walks_back_across_relation(monkeypatch):
    records = [
        edge('alarm:4', product='dev', aliases=['AL-04'], dst='blink:4',
             doc='dev-manual', page=9, rel='indicated_by'),
        edge('alarm:4', product='dev', dst='cause:overload',
             doc='dev-manual', page=10, rel='caused_by'),
        edge('cause:overload', product='dev', dst='check:load',
             doc='dev-manual', page=11, rel='check'),
    ]
    set_edges(monkeypatch, records)
    assert graph1.link('4 blinks', ['DEV']) == ['blink:4']
    assert graph1.pages('4 blinks', ['DEV']) == [
        ('dev-manual', 9, 'blink:4'),
        ('dev-manual', 10, 'cause:overload'),
        ('dev-manual', 11, 'check:load'),
    ]


def test_key_text_and_alias_matching_without_resolved_product(monkeypatch):
    records = [
        edge('protocol:mit-mode', product='omx', aliases=['MIT Mode'],
             dst='behavior:position-command', doc='omx-manual', page=7,
             rel='protocol_behavior'),
        edge('signal:stop-state', product='dev', aliases=['STOP MODE'],
             dst='behavior:drive-stops', doc='dev-manual', page=20,
             rel='has_behavior'),
    ]
    set_edges(monkeypatch, records)
    assert graph1.link('OMX MIT-mode controller', []) == ['protocol:mit-mode']
    assert graph1.link('STOP MODE behaviour', []) == ['signal:stop-state']
    assert graph1.link('controller uses MIT mode', ['omx']) == ['protocol:mit-mode']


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


def test_pages_rank_source_hop_fact_count_language_and_stability(monkeypatch):
    records = [
        edge('alarm:5', dst='cause:shared', doc='z-direct-zh', page=9),
        edge('cause:shared', dst='check:one', doc='a-hop-zh', page=2),
        edge('cause:shared', dst='check:two', doc='b-hop-en', page=3),
        edge('cause:shared', dst='check:three', doc='b-hop-en', page=3),
        edge('check:two', dst='state:result', doc='c-hop2-zh', page=4),
    ]
    set_edges(monkeypatch, records)
    first = graph1.pages('警報 5', ['p1'], hops=2)
    second = graph1.pages('警報 5', ['p1'], hops=2)
    assert first == second
    assert [(doc, page) for doc, page, _ in first] == [
        ('z-direct-zh', 9), ('b-hop-en', 3), ('a-hop-zh', 2), ('c-hop2-zh', 4)]


def test_no_question_specific_literals_in_source():
    source = Path(graph1.__file__).read_text(encoding='utf8')
    code = '\n'.join(line.split('#', 1)[0] for line in source.splitlines())
    assert 'EBRAKE' not in code
    assert 'broadcast' not in code


def test_hex_token_ignores_ranges():
    import graph1
    assert graph1._hex_token('0x10') == 'hex:16'
    assert graph1._hex_token('02h') == 'hex:2'
    assert graph1._hex_token('01~0x0f') is None
    assert graph1._hex_token('0xzz') is None


def test_build_normalizes_destination_kind(tmp_path, monkeypatch):
    parts=tmp_path/'parts';parts.mkdir()
    row=edge('alarm:5',dst='cause:over-current',doc='manual-zh',page=4)
    row['dst']['kind']='cause:over-current'
    (parts/'one.jsonl').write_text(json.dumps(row,ensure_ascii=False)+'\n',encoding='utf8')
    monkeypatch.setattr(graph1,'PARTS',parts)
    monkeypatch.setattr(graph1,'OUT',tmp_path/'graph.jsonl')
    monkeypatch.setattr(graph1,'valid',lambda r:True)
    monkeypatch.setattr(graph1,'_LOADED_EDGES',None)
    monkeypatch.setattr(graph1,'_INDEX_CACHE',{})
    graph1.build()
    built=json.loads((tmp_path/'graph.jsonl').read_text(encoding='utf8'))
    assert built['dst']['kind']=='cause'


def test_kind_normalization_maps_semantic_prefixes_and_drops_unknown():
    assert graph1._normalize_kind('protection', 'protection:overcurrent') == 'condition'
    assert graph1._normalize_kind('unknown', 'protocol:canopen') == 'protocol'
    assert graph1._normalize_kind('cause', 'protocol:canopen') == 'protocol'
    assert graph1._normalize_kind('label', 'label:ready') is None


def test_build_drops_unmapped_destination_kind_and_counts_it(tmp_path, monkeypatch, capsys):
    parts=tmp_path/'parts';parts.mkdir()
    supported=edge('alarm:5',dst='protocol:canopen')
    unsupported=edge('alarm:5',dst='label:ready')
    supported['dst']['kind']='protocol'
    unsupported['dst']['kind']='label'
    (parts/'one.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in (supported,unsupported)),encoding='utf8')
    monkeypatch.setattr(graph1,'PARTS',parts)
    monkeypatch.setattr(graph1,'OUT',tmp_path/'graph.jsonl')
    monkeypatch.setattr(graph1,'valid',lambda r:True)
    monkeypatch.setattr(graph1,'_LOADED_EDGES',None)
    graph1.build()
    built=[json.loads(line) for line in (tmp_path/'graph.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(built)==1 and built[0]['dst']['kind']=='protocol'
    assert 'total kept 1, dropped 1 (kind 1)' in capsys.readouterr().out


def test_load_merges_sources_and_pages_keeps_every_page(tmp_path, monkeypatch):
    a=edge('alarm:5',dst='cause:over-current',doc='manual-zh',page=4)
    b=edge('alarm:5',dst='cause:over-current',doc='manual-en',page=8)
    a['text']='過電流保護';a['quote']='過電流保護'
    b['text']='Overcurrent protection';b['quote']='Overcurrent protection'
    path=tmp_path/'graph.jsonl'
    path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in (a,b)),encoding='utf8')
    monkeypatch.setattr(graph1,'OUT',path)
    monkeypatch.setattr(graph1,'_LOADED_EDGES',None)
    monkeypatch.setattr(graph1,'_INDEX_CACHE',{})
    facts=graph1.load()
    assert len(facts)==1
    assert facts[0]['sources']==[
        {'doc_id':'manual-zh','page':4,'quote':'過電流保護','text':'過電流保護','lang':'zh'},
        {'doc_id':'manual-en','page':8,'quote':'Overcurrent protection','text':'Overcurrent protection','lang':'en'}]
    assert graph1.pages('alarm 5',['p1'])==[
        ('manual-en',8,'Overcurrent protection'),('manual-zh',4,'過電流保護')]


def test_chain_orders_relations_prefers_language_and_caps(monkeypatch):
    records=[
        edge('alarm:5',dst='blink:5',doc='d-en',page=1,rel='indicated_by'),
        edge('alarm:5',dst='blink:5',doc='d-zh',page=2,rel='indicated_by'),
        edge('alarm:5',dst='cause:over-current',doc='d-zh',page=3,rel='caused_by'),
        edge('cause:over-current',dst='check:supply',doc='d-zh',page=4,rel='check'),
        edge('cause:over-current',dst='state:reset',doc='d-zh',page=5,rel='reset'),
    ]
    records[0]['text']='LED blinks five times'
    records[0]['quote']='LED blinks five times'
    records[1]['text']='指示燈閃五次';records[1]['quote']='指示燈閃五次'
    records[2]['text']='過電流可能造成此警報';records[2]['quote']=records[2]['text']
    records[3]['text']='檢查電源';records[3]['quote']=records[3]['text']
    records[4]['text']='重新啟動';records[4]['quote']=records[4]['text']
    set_edges(monkeypatch,records)
    zh=graph1.chain('閃 5 下的原因與檢查',['p1'])
    assert [f['rel'] for f in zh]==['indicated_by','caused_by','check','reset']
    assert zh[0]['doc_id']=='d-zh'
    en=graph1.chain('5 blinks cause and check',['p1'])
    assert en[0]['doc_id']=='d-en'
    assert len(graph1.chain('閃 5 下',['p1'],cap=2))==2


def test_chain_dedupes_identical_source_text(monkeypatch):
    a=edge('alarm:5',dst='blink:5',doc='d1',page=1,rel='indicated_by')
    b=edge('alarm:5',dst='blink:6',doc='d2',page=2,rel='means')
    a['text']=b['text']='same fact text'
    set_edges(monkeypatch,[a,b])
    got=graph1.chain('alarm 5',['p1'])
    assert len(got)==1


def test_chain_stays_with_linked_alarm_codes_and_prefers_nearer_fact(monkeypatch):
    records=[
        edge('alarm:3',product='ev',dst='blink:3',doc='d3',page=1,rel='indicated_by'),
        edge('alarm:3',product='ev',dst='condition:overload',doc='d3',page=2,rel='caused_by'),
        edge('alarm:3',product='ev',dst='check:reset',doc='d3',page=3,rel='reset'),
        edge('alarm:1',product='ev',dst='condition:overload',doc='d1',page=1,rel='indicated_by'),
        edge('alarm:2',product='ev',dst='condition:overload',doc='d2',page=1,rel='indicated_by'),
        edge('condition:overload',product='ev',dst='check:inspect',doc='d3',page=4,rel='check'),
    ]
    for r in records:r['text']=r['quote']=r['doc_id']+':'+str(r['page'])
    set_edges(monkeypatch,records)
    got=graph1.chain('EV 驅動器 ALM 燈閃 3 下的原因與檢查',['ev'])
    assert not any(f['src']['key'] in ('alarm:1','alarm:2') for f in got)
    assert any(f['src']['key']=='alarm:3' and f['rel']=='reset' for f in got)
    assert [f['rel'] for f in got[:3]]==['indicated_by','caused_by','reset']


def test_chain_sorts_distance_before_relation_order(monkeypatch):
    direct=edge('alarm:5',dst='cause:shared',doc='direct',page=1,rel='reset')
    farther=edge('cause:shared',dst='check:far',doc='farther',page=2,rel='indicated_by')
    direct['text']=direct['quote']='direct reset'
    farther['text']=farther['quote']='farther indicated'
    set_edges(monkeypatch,[direct,farther])
    got=graph1.chain('alarm 5',['p1'])
    assert [f['rel'] for f in got]==['reset','indicated_by']


def test_chain_pairing_promotes_only_through_identifier_kinds(monkeypatch):
    # The linked node shares a fact with alarm:3; the code is promoted only
    # when the linked node's raw key prefix is in graph1.PAIR_KINDS.
    for linked, promotes in (('param:01-01', True), ('protection:overload', True),
                             ('function:servo-on', True), ('state:servo-ready', True),
                             ('meaning:overload', False), ('cause:overload', False),
                             ('Over load', False)):
        for forward in (True, False):
            pair = (edge(linked, dst='alarm:3', rel='indicated_by') if forward
                    else edge('alarm:3', dst=linked, rel='means'))
            records = [pair, edge('alarm:3', dst='check:reset', rel='reset')]
            set_edges(monkeypatch, records)
            monkeypatch.setattr(graph1, 'link', lambda *_: [linked])
            got = graph1.chain('diagnostic question', ['p1'])
            alarm_facts = [f for f in got if 'alarm:3' in (f['src']['key'], f['dst']['key'])]
            reset = any(f['src']['key'] == 'alarm:3' and f['rel'] == 'reset' for f in got)
            assert reset is promotes, (linked, forward)
            if promotes:
                assert len(alarm_facts) == 2
            else:
                assert all(f['src']['key'] != 'alarm:3' for f in alarm_facts)


def test_modbus_dev_question_keeps_zero_alarm_or_blink_premises():
    import reason
    rows = [json.loads(line) for line in (Path(__file__).parent / 'eval/reason1/ai_dev.jsonl').read_text().splitlines()]
    question = next(row['question'] for row in rows if row['id'] == 'rd-018')
    got = graph1.chain(question, reason.resolve_products(question))
    assert got
    assert all(not f[side]['key'].startswith(('alarm:', 'blink:')) for f in got for side in ('src', 'dst'))


def test_no_products_produces_no_graph_evidence_or_premises():
    import reason
    question='LED 閃 5 下是什麼意思'
    assert reason.resolve_products(question)==[]
    assert graph1.pages(question,[])==[]
    assert graph1.passages(question,[],[],cap=4)==[]
    assert graph1.chain(question,[])==[]


def test_ev_alarm_three_chain_excludes_other_alarm_codes():
    import reason
    question='EV 驅動器 ALM 燈閃 3 下的原因與檢查'
    products=reason.resolve_products(question)
    assert products==['ev']
    graph=graph1.load()
    alarm_three_has_reset=any(f.get('src',{}).get('product')=='ev' and
                              f.get('src',{}).get('key')=='alarm:3' and f.get('rel')=='reset'
                              for f in graph)
    got=graph1.chain(question,products)
    assert any(f['src']['key']=='alarm:3' for f in got)
    assert not any(f['src']['key'] in ('alarm:1','alarm:2') for f in got)
    if alarm_three_has_reset:
        assert any(f['src']['key']=='alarm:3' and f['rel']=='reset' for f in got)


def test_language_fallback_uses_cjk_share_of_quote():
    assert graph1._source_lang('manual','閃爍五次表示通訊故障')=='zh'
    assert graph1._source_lang('manual','The status means 故障')=='en'


def test_valid_rejects_empty_key():
    import graph1
    r = {"src": {"kind": "protection", "key": "protection:", "product": "ev"}, "rel": "triggers",
         "dst": {"kind": "condition", "key": "condition:over-heat"}, "doc_id": "x", "page": 1, "quote": "q"}
    assert graph1.valid(r) is False

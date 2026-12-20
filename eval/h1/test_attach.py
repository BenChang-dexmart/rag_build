"""The attached table is the table as the manual prints it: heading path, the lines above it, the table, its notes."""
import json
import re

import pytest
import hr
import mvp4

TABS = hr.load()['tabs']


def attached(doc, table):
    return hr.render(TABS[doc,table], 'en')


def body(t):
    """What was attached before: the pipe lines and the notes right under them, or the header line of a long table."""
    tab = mvp4.row_tables(t['doc_id'])[t['table']]
    lines = [raw for _,_,raw in mvp4.src_lines(t['doc_id'])[tab['first']:tab['last']+1] if raw.startswith('|')]
    text = '\n'.join(lines+tab['notes'])
    return [t['header']] if t['rows'] > 30 or len(text) > 2500 else text.splitlines()


@pytest.mark.parametrize('table,name', [(40,'RPDO1 ( Index 1600h )'), (41,'RPDO2 ( Index 1601h )'), (42,'TPDO1 ( Index 1A00h )')])
def test_identity_printed_above(table, name):
    """The line above names this table; the line below names the next one and stays out."""
    t = attached('cia402', table)
    assert t['above'] == [name] and t['below'] == []
    assert t['text'].startswith(name+'\n')


def test_path():
    t = attached('canopen-en', 92)
    assert t['path'] == ['16 Dexmart PDO Mapping', '16.3 3. CiA 402 CAN PDO Mapping'] and t['title'] == t['path'][-1]
    assert hr.caption(t, 'en').count(' > ') == 1
    assert t['long'] and t['above'][0].startswith('When parameter 09-26') and t['text'].splitlines()[-1] == TABS['canopen-en',92]['header']


def test_figure_names_the_heading():
    """Two headings over one figure: its caption says which one the first table belongs to. Drawing labels are no text."""
    models = 'Applicable Models：AFSDR- U1K0RAE、AFSDR-U1K0R□'
    for table, title in ((11,'Horizontal Installation'), (12,'Vertical Installation')):
        t = attached('afs-ss-en', table)
        assert t['path'] == ['Mounting Dimension (Unit: mm)', models, title] and t['title'] == title
        assert t['above'] == t['below'] == []
    assert attached('afs-ss-en', 10)['above'] == []


def test_condition_holds_for_the_next_part():
    """A table that follows another with the same header and nothing between them stands under the same lines."""
    for first, second, value in ((47,48,'= 0'), (49,50,'= 1')):
        a, b = attached('canopen-en', first), attached('canopen-en', second)
        assert value in a['above'][-1] and b['above'] == a['above'] and a['below'] == b['below'] == []
    assert attached('canopen-en', 139)['above'] == []


def test_notes_below():
    assert attached('ev-ss-en', 27)['below'] == ['*1. Only EVDR-K045CQ, EVDR-N045CQ support Hall input.']  # after the figure
    assert attached('dev-um-zh', 4)['below'] == ['注意 SW1&2配置需要重新上電才能生效。']
    assert attached('lc1-com', 56)['below'] == []
    t = attached('canopen-en', 33)
    assert any('only supports 8 or 16 bits' in x for x in t['below'])
    assert attached('ev-ss-en', 30)['below'] == []  # the text after the drawing introduces the next one


def test_conditions_above():
    assert attached('afs-ss-en', 40)['above'][0].startswith('Note: AFSDR-U500RA')
    t = attached('ev-ss-en', 31)
    assert 'Please set the SW2-8 to OFF.' in t['above'] and not any('to ON' in x for x in t['above'])


def test_page_layout():
    """Three tables the source lays out otherwise than the page."""
    t = attached('afs-ss-en', 25)
    assert t['path'] == ['Interface'] and t['above'] == []
    assert attached('ev-um', 5)['path'] == ['2. 準備', '2.4. 機種與產品版本標示說明', '機種標示說明']
    t = attached('ev-um', 6)
    assert t['below'][0].startswith('CN6[') and 'ALM LED' in t['below'] and t['below'][-1].startswith('NOTE ')


def test_every_registered_table():
    assert len(TABS) == 88
    for (doc,table),t in TABS.items():
        got = hr.render(t, 'zh')
        lines = got['text'].splitlines()
        old = body(t)
        at = lines.index(old[0])
        assert [x for x in lines[at:] if x][:len(old)] == old, (doc,table)
        assert (got['rows'],got['pages'],got['section']) == (t['rows'],t['pages'],t['section'])
        assert got['long'] == (old == [t['header']] and t['rows'] > 3)
        headings = {mvp4.shown_section(mvp4.mvp_index.ws(x[2].lstrip('#'))) for x in mvp4.src_lines(doc) if x[2].startswith('#')}
        assert got['path'] and set(got['path']) <= headings and not any('<!--' in x for x in lines)
        raw = {x[2] for x in mvp4.src_lines(doc)} | headings
        assert set(got['above']+got['below']) <= raw
        json.dumps(got)
        assert not re.search(r'\[圖\]', got['text'])

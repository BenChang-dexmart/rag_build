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


def pipes(t):
    return [x for x in t['text'].splitlines() if x.startswith('|')]


def test_page_layout():
    """Tables the source lays out otherwise than the page."""
    t = attached('afs-ss-en', 25)
    assert t['path'] == ['Interface'] and t['above'] == []
    assert attached('ev-um', 5)['path'] == ['2. 準備', '2.4. 機種與產品版本標示說明', '機種標示說明']
    t = attached('ev-um', 6)  # 17 rows down to the earthing screw; the drawing's labels above it are no text
    rows = pipes(t)[2:]
    assert len(rows) == 17 and rows[11].startswith('|CN6[馬達回授訊號]|馬達過溫開關')
    assert rows[-1] == '|接地螺絲|請使用參閱「3.3 連接」中的說明接地。|' and rows[15].startswith('|PWR LED|恆亮')
    assert t['above'] == ['E.00 的介面請參閱'] and len(t['below']) == 1 and t['below'][0].startswith('NOTE ')
    rows = pipes(attached('ev-um', 21))  # the page prints no header
    assert len(rows) == 2 and all(x.startswith('|SW2-8|') for x in rows) and not any('|設定|' in x for x in rows)


def test_row_across_a_page():
    rows = pipes(attached('dev-um-zh', 4))
    assert rows.count(rows[0]) == 1
    alarm = [x for x in rows if 'ALARM LED' in x]
    assert len(alarm) == 1 and '| ALM-M1<br>ALM-M2 |' in alarm[0] and alarm[0].index('ALM-M1表示') < alarm[0].index('OFF：正常')


def test_empty_part_on_the_next_page():
    """The table's empty part on the next page goes; the text under it is the table's."""
    t = attached('canopen-zh', 34)
    assert pipes(t).count(pipes(t)[0]) == 1 and len(pipes(t)) == 11
    assert t['below'][0].startswith('Number of entries') and t['below'][-1].startswith('例如：Mapping Parameter 1 = 30460810h')


def test_picture_named():
    t = hr.render(TABS['canopen-en',134], 'zh')
    assert t['text'].startswith('見 PDF 第 162 頁下方截圖\n')
    assert t['above'] == ['- Set OP Mode to 8 (CSP) during connection', '- Box1 → SDOs, click Append...', 'Box 1 (01-OMS1C-N010RE )']


@pytest.mark.parametrize('doc,table,page', [('ev-ss-en',30,10), ('ev-ss-en',31,11), ('ev-ss-zh',19,6), ('ev-ss-zh',20,7)])
def test_wiring_diagram(doc, table, page):
    """A table written out from a wiring diagram: the page prints no header, a line says where the diagram is."""
    for lg, line in (('zh', f'見 PDF 第 {page} 頁接線圖'), ('en', f'See the wiring diagram on PDF page {page}.')):
        t = hr.render(TABS[doc,table], lg)
        assert t['text'].splitlines()[0] == line and not pipes(t) and t['long']


def test_editor_marks_left_out():
    """The corrected value stays; the note on it does not."""
    assert '| 5 | ENC-A+ | Differential encoder channel A+ |' in attached('ev-ss-en', 27)['text']
    assert '| <0x1403> | 2 | 1 | 254 | 0xFE |' in attached('canopen-en', 134)['text']
    assert '(導通電壓 2VDC 以下)<br>' in attached('ev-ss-zh', 5)['text']
    assert hr.unmarked('9[原印 8，依同份 p3 表修正] [手冊不一致：p1]x[依新版規格書 p2：5 Ω]', 'zh') == '9x'
    assert hr.unmarked('( -1 ~ 1 )[截圖印 Limit ±2；本頁 p3]', 'zh') == '( -1 ~ 1 )'


def test_name_read_from_the_drawing():
    """The editors' name for a value of a drawing is not shown as text of the page."""
    for lg, row in (('zh', '| edge distance（依圖判讀，手冊未印名稱） | 60 |'),
                    ('en', '| edge distance (read from the drawing; no name printed) | 60 |')):
        assert hr.unmarked('| [判讀] edge distance | 60 |', lg) == row
        assert row in hr.render(TABS['afs-ss-en',8], lg)['text'].splitlines()


# Every bracket of the corpus that is not printed in a manual (listed from corpus_v3/src, 2026-12-21).
EDITOR = re.compile(r'\[(?:圖|判讀)\]|\[(?:中英版不一致|手冊不一致|手冊疑似錯誤|來源遮擋|原印|截圖印|依新版規格書|待確認)')


def test_no_editor_mark_in_any_attached_table():
    corpus = {m[0] for p in hr.SRC.glob('*.md') for m in EDITOR.finditer(p.read_text())}
    assert {'[圖]', '[判讀]', '[原印', '[截圖印', '[來源遮擋'} <= corpus
    for key,t in TABS.items():
        for lg in ('zh','en'):
            got = hr.render(t, lg)
            shown = '\n'.join([hr.caption(got,lg), got['title'], *got['path'], *got['above'], *got['below'], got['text']])
            assert not EDITOR.search(shown), (key,lg)


def test_every_registered_table():
    assert len(TABS) == 88
    for (doc,table),t in TABS.items():
        got = hr.render(t, 'zh')
        lines = got['text'].splitlines()
        old = [hr.unmarked(x, 'zh') for x in body(t)]
        page = hr.LAYOUT.get((doc,table), {})
        if hr.picture(doc, table) != 'wiring' and not {'merge','rows','headerless'} & set(page):
            table_part = [x for x in lines if x.startswith('|')]
            left = [x for x in old if x.startswith('|') and (x not in table_part or old.count(x) > table_part.count(x))]
            assert all(x == old[0] or hr.RULE.match(x) or not x.strip('| ') for x in left), (doc,table)
            at = lines.index(old[0])
            assert [x for x in lines[at:] if x and x not in left][:len(old)-len(left)] == [x for x in old if x not in left]
        assert (got['rows'],got['pages'],got['section']) == (t['rows'],t['pages'],t['section'])
        assert got['long'] == (old == [t['header']] and t['rows'] > 3)
        headings = {mvp4.shown_section(mvp4.mvp_index.ws(x[2].lstrip('#'))) for x in mvp4.src_lines(doc) if x[2].startswith('#')}
        assert got['path'] and set(got['path']) <= headings and not any('<!--' in x for x in lines)
        raw = {hr.unmarked(x[2], 'zh') for x in mvp4.src_lines(doc)} | headings
        assert set(got['above']+got['below']) <= raw and not hr.MARK.search(got['text'])
        json.dumps(got)
        assert not re.search(r'\[圖\]', got['text'])

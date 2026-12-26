"""H1. Resolve checked citations against the same source row ids as mvp4."""
import hashlib
import json
import os
import re
from functools import cache
from pathlib import Path

import lookup_v3
import mvp4

ROOT = Path(__file__).parent
SRC = ROOT/'corpus_v3/src'
VERSION = 4  # the registry version served (build_hr.py)
NAMES = {'dip': ('撥碼與站號','DIP switches and node IDs'),
         'pdo': ('PDO 映射','PDO mapping'),
         'note': ('表內適用註記','table applicability notes')}
NOTE = re.compile(lookup_v3.NOTE_LINE.pattern+r'|^注(?:意|\s*[:：])', re.I)
# Registered tables the source lays out otherwise than the PDF page (looked up on the page images, 2026-12-21).
# Source lines count from 0; load() pins the sources. path: its headings on the page. above, below: the lines that stand
# there. see: which picture on the page holds it (zh, en). merge: two source rows the page prints as one row across a page
# break. rows: (name, first, last) source lines the page prints as rows of the table. headerless: the page prints no header.
LAYOUT = {('afs-ss-en',25): {'path':['Interface'], 'above':[]},  # p7: CN6 is the connector before it
          ('canopen-en',134): {'above':[5072,5073,5114], 'see':('下方截圖','bottom screenshot')},  # p162: three pictures
          ('dev-um-zh',4): {'merge':[(150,155)]},  # p5-6: the ALARM LED row
          ('ev-um',5): {'path':['2. 準備','2.4. 機種與產品版本標示說明','機種標示說明']},  # p3-4: a sibling of 變更代碼說明
          ('ev-um',6): {'above':[173], 'below':[215], 'rows':[('CN6[馬達回授訊號]',196,196), ('內部設定器 VR',197,200),
                        ('STA LED',201,205), ('ALM LED',206,210), ('PWR LED',211,213), ('接地螺絲',214,214)]},  # p5
          ('ev-um',21): {'headerless':True}}  # p9
# Notes the editors wrote into the source: what the PDF prints is the value before them.
MARK = re.compile(r'\s*\[(?:(?:中英版不一致|手冊疑似錯誤|手冊不一致|來源遮擋)[：:]|原印 |截圖印 |依新版規格書 )[^\]]*\]')
# A name the editors gave to a value of a drawing: the page prints none.
JUDGED = re.compile(r'\[判讀\]\s*([^|\n]*[^|\s])')
# What a row is marked 'dip' for: a switch or a node ID (build_hr.py classifies by them).
SWITCH = re.compile(r'(?<![A-Za-z0-9])SW\s?\d+|撥碼|指撥|\bDIP\b', re.I)
STATION_T = re.compile(r'(?<![A-Za-z-])(?:CAN|Slave|Node|RS-?485)\s+ID(?![A-Za-z])|站號|局號|通訊\s*ID', re.I)
STATION_P = re.compile(r'(?:slave|node)\s*ID|站號|局號|通訊\s*ID', re.I)
# A sentence or a question about setting something up, whatever it is set with.
SETTING = re.compile(r'設|设|調|调|配置|切換|切换|選擇|选择|開關|开关|跳線|\b(?:set|setup|setting|configur\w*|switch\w*|select\w*|jumper)\b', re.I)
RULE = re.compile(r'\|(?:\s*:?-+:?\s*\|)+$')


def unmarked(s, lg):
    """A source line without the editors' marks; a name they read from the drawing says so."""
    return JUDGED.sub(r'\1（依圖判讀，手冊未印名稱）' if lg == 'zh' else r'\1 (read from the drawing; no name printed)', MARK.sub('', s))


def see(lg, what, page):
    return f'見 PDF 第 {page} 頁{what[0]}' if lg == 'zh' else f'See the {what[1]} on PDF page {page}.'


def src_digests(src=SRC):
    return {p.stem:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(src.glob('*.md'))}


@cache
def load(path=ROOT/'hr_registry.json', src=SRC):
    """The registry with its chunks, or ValueError when it is not the version, classes and corpus this code serves."""
    registry = json.loads(path.read_text())
    if registry.get('version') != VERSION:
        raise ValueError(f"H1 registry version {registry.get('version')}, not {VERSION}")
    if not registry.get('list_sha256'):
        raise ValueError('H1 registry has no list_sha256: it was not built from hr_list.json')
    unknown = {r for t in registry['tables'] for r in t['rules']}-set(NAMES)
    if unknown:
        raise ValueError(f'H1 registry has unknown class {sorted(unknown)}')
    raw = (ROOT/'index_mvp3/chunks.jsonl').read_bytes()
    if hashlib.sha256(raw).hexdigest() != registry['sha256']:
        raise ValueError('H1 chunks sha256 mismatch')
    want, got = registry.get('src_sha256') or {}, src_digests(src)
    if got != want:
        raise ValueError(f'H1 src sha256 mismatch: {sorted(k for k in want.keys()|got.keys() if want.get(k) != got.get(k))}')
    chunks = {c['chunk_id']:c for c in map(json.loads,raw.splitlines())}
    tabs = {(t['doc_id'],t['table']):t for t in registry['tables']}
    return dict(registry, chunks=chunks, tabs=tabs)


def figures(sl):
    """Source line -> the number of the figure block it stands in, 0 outside."""
    out, n, inside = [], 0, False
    for _,_,raw in sl:
        if raw.startswith('<!-- fig '):
            n, inside = n+1, True
        out.append(n if inside else 0)
        if raw.startswith('<!-- /fig'):
            inside = False
    return out


def heading_path(sl, first, caption=''):
    """The headings a table stands under, outermost first. Headings that follow each other over one figure leave the last
    one as the nearest: the figure's caption then says which of them is the table's."""
    path, group = [], []  # group: the headings of the last level under the same parent
    for _,_,raw in sl[:first]:
        m = re.match(r'(#+)\s+(.*)', raw)
        if m:
            level, name = len(m[1]), mvp4.shown_section(mvp4.mvp_index.ws(m[2]))
            group = group+[name] if path and path[-1][0] == level else [name]
            path = [x for x in path if x[0] < level]+[(level,name)]
    names = [name for _,name in path]
    return names[:-1]+[caption] if caption in group else names


def last_line(doc, table):
    """The table's last source line: an empty part that continues it on the next page is the table's too."""
    sl, fig, last = mvp4.src_lines(doc), figures(mvp4.src_lines(doc)), mvp4.row_tables(doc)[table]['last']
    while last+1 < len(sl) and sl[last+1][2].startswith('|') and not fig[last+1]:
        last += 1
    return last


def picture(doc, table):
    """The kind of figure the table was written out from, '' for a printed table."""
    sl, first = mvp4.src_lines(doc), mvp4.row_tables(doc)[table]['first']
    if not figures(sl)[first]:
        return ''
    while not sl[first][2].startswith('<!-- fig '):
        first -= 1
    return re.search(r'kind=(\w+)', sl[first][2])[1]


@cache
def surroundings(doc, table):
    """(heading path, source lines above, source lines below) of a table.

    Above: the text back to the previous heading or table. A table that follows one with the same header and nothing
    between them is its next part and stands under the same lines. Below: the text that runs on from the table to a
    heading or a figure (text that runs on to another table introduces that one), then the notes up to the next heading
    or table. The text inside a figure is the drawing's labels, not text of the manual."""
    sl, tabs = mvp4.src_lines(doc), mvp4.row_tables(doc)
    fig, t = figures(sl), tabs[table]
    first, last = t['first'], last_line(doc, table)
    own = fig[first]
    with_table = {fig[i] for i,x in enumerate(sl) if x[2].startswith('|')}
    text = lambda i: not fig[i] and sl[i][2].strip() and not sl[i][2].startswith('<!--')

    above, caption, i = [], '', first-1
    while i >= 0 and not sl[i][2].startswith(('#','|')) and (fig[i] in (0,own) or fig[i] not in with_table):
        if own and fig[i] == own and sl[i][2].startswith('[圖]'):
            caption = mvp4.shown_section(mvp4.mvp_index.ws(sl[i][2][3:]))
        if text(i):
            above.append(i)
        i -= 1
    path = heading_path(sl, first, caption)
    before = tabs.get(table-1)
    if (before and last_line(doc, table-1) == i and before['header'] == t['header'] and
            all(not x[2].strip() or x[2].startswith('<!-- page') for x in sl[i+1:first])):
        above = surroundings(doc, table-1)[1][::-1]

    below, run, i = [], not own, last+1
    while i < len(sl) and not sl[i][2].startswith('#') and not (sl[i][2].startswith('|') and not fig[i]):
        run = run and not fig[i]
        if text(i) and (run or NOTE.match(sl[i][2])):
            below.append(i)
        i += 1
    if run and i < len(sl) and sl[i][2].startswith('|'):
        below = [j for j in below if NOTE.match(sl[j][2])]

    page = LAYOUT.get((doc,table),{})
    path = page.get('path', path)
    return path, page.get('above', above[::-1]), page.get('below', below)


def table_lines(doc, table):
    """The pipe lines of a table as the page prints it: empty rows and a header with no rows under it left out."""
    sl, t, page = mvp4.src_lines(doc), mvp4.row_tables(doc)[table], LAYOUT.get((doc,table),{})
    lines = {i:sl[i][2] for i in range(t['first'], last_line(doc,table)+1) if sl[i][2].startswith('|')}
    for i,j in page.get('merge',[]):
        a, b = (lines[k].strip().strip('|').split('|') for k in (i,j))
        lines[i] = '|'+'|'.join(x if x == y else f' {x.strip()}<br>{y.strip()} ' for x,y in zip(a,b))+'|'
        for k in range(i+1, j+1):
            lines.pop(k, None)
    for name,a,b in page.get('rows',[]):
        texts = [re.sub(r'^#+\s+','',sl[k][2]).strip() for k in range(a,b+1)]
        assert texts[0].startswith(name), (doc,table,name)
        lines[a] = f"|{name}|{'<br>'.join(x for x in [texts[0][len(name):].strip()]+texts[1:] if x)}|"
    out = [x for x in lines.values() if x.strip('| ')]
    while len(out) > 4 and out[-2] == out[0] and RULE.match(out[-1].strip()):
        out = out[:-2]
    return out[2:] if page.get('headerless') else out


def render(t, lg):
    """The table as the manual prints it; of a long one the header line only, with the same lines above and below.
    A table written out from a wiring diagram has no header on the page: a line says where the diagram is instead."""
    doc = t['doc_id']
    tab = mvp4.row_tables(doc)[t['table']]
    sl = mvp4.src_lines(doc)
    lines = [raw for _,_,raw in sl[tab['first']:tab['last']+1] if raw.startswith('|')]
    short = t['rows'] > 30 or len('\n'.join(lines+tab['notes'])) > 2500
    path, above, below = surroundings(doc, t['table'])
    above, below = ([unmarked(re.sub(r'^#+\s+','',sl[i][2]), lg) for i in x] for x in (above,below))
    page = LAYOUT.get((doc,t['table']),{})
    where = ('接線圖','wiring diagram') if picture(doc, t['table']) == 'wiring' else page.get('see')
    head = [see(lg, where, t['pages'][0])] if where else []
    body = [] if picture(doc, t['table']) == 'wiring' else [t['header']] if short else table_lines(doc, t['table'])
    parts = ['\n'.join(x) for x in (head+above, [unmarked(x, lg) for x in body], below) if x]
    return {k:t[k] for k in ('doc_id','pages','section','rows')} | dict(
        title=path[-1], path=path, above=above, below=below, text='\n\n'.join(parts), long=short)


def passages(ids):
    chunks = load()['chunks']
    hits = [k for k in ids if k in chunks]
    mapping = dict(zip(hits,mvp4.widen(hits,chunks)))
    return [mvp4.passage(mapping.get(k,k),chunks) for k in ids]


def spanning_rows(c,q):
    """An evidence key can quote several consecutive rows without pipe markup."""
    if not q:
        return []
    doc = c['doc_id']
    hits = []
    for n,t in mvp4.row_tables(doc).items():
        lines = []
        for i in t['rows']:
            page,norm,_ = mvp4.src_lines(doc)[i]
            if c['pages'][0]<=page<=c['pages'][-1]:
                lines.append((i,norm))
        body = ' '.join(s for _,s in lines)
        start = body.find(q)
        if start<0 or body.find(q,start+1)>=0:
            continue
        pos = 0
        group = []
        for i,s in lines:
            if pos<start+len(q) and pos+len(s)>start:
                group.append((n,i))
            pos += len(s)+1
        if len(group)>1:
            hits.append(group)
    return hits[0] if len(hits)==1 else []


def source_rows(c, quote, text='', fallback=True):
    """(table, source line) of every table row the quote binds to, registered or not."""
    doc = c['doc_id']
    q = mvp4.mvp_index.ws(quote)
    row = mvp4.passage_row(c,q)[0] if q else None
    if row:
        hits = [(row['table'],i) for i in row['lines']]
    else:
        hits = [(n,i) for i,p,n,_,s in mvp4.quoted_rows(c,q,text) if q and s in mvp4.mvp_index.ws(c['text'])]
        if not hits and not fallback:
            hits = spanning_rows(c,q)
        if len(hits)!=1 and fallback:
            lines = {mvp4.mvp_index.ws(l) for l in c['text'].splitlines() if l.startswith('|')}
            hits = [(n,i) for i,p,n,_,s in mvp4.table_rows(doc)
                    if c['pages'][0]<=p<=c['pages'][-1] and s in lines]
    return hits


def source_tables(c, quote, text='', fallback=True):
    return {(c['doc_id'],n) for n,_ in source_rows(c,quote,text,fallback)}


def aside(doc, line, quote, text, question):
    """Whether the row's remark on a switch or a node ID is beside the point of the answer: it stands in one line of a cell
    with several, the quote is on this row, reaches into that cell and ends before that line, and neither the sentence nor
    the question is about a switch, an ID, a setting or a function printed from the remark on (PM 2026-12-22, fix 4)."""
    said = f'{text} {question}'
    mention = lambda s: any(rx.search(s) for rx in (SWITCH,STATION_T,STATION_P))
    if mention(f'{quote} {said}') or SETTING.search(said):
        return False
    raw = mvp4.src_lines(doc)[line][2]
    cells = [x for x in lookup_v3.cells(raw) if mention(x)]
    if len(cells) != 1 or raw.count(cells[0]) != 1:
        return False
    lines = cells[0].split('<br>')
    k = next((n for n,x in enumerate(lines) if mention(x)), 0)  # 0 too when only the joined lines read as one
    start = raw.index(cells[0])
    remark = start+len('<br>'.join(lines[:k]))
    row,q = mvp4.mvp_index.ws(raw),mvp4.mvp_index.ws(quote)
    if not k or not q or row.count(q) != 1:
        return False
    end = row.index(q)+len(q)
    if not len(mvp4.mvp_index.ws(raw[:start])) < end <= len(mvp4.mvp_index.ws(raw[:remark])):
        return False
    return not any(x in said for x in re.findall(r'[A-Z]+(?:-[A-Z0-9]+)+', raw[remark:]))


def bind(c, quote, text='', fallback=True, question=None):
    """question: given for an answer only; a row marked alone for a remark the answer leaves aside is then not bound."""
    result = {}
    rows = source_rows(c,quote,text,fallback)
    for n,i in rows:
        key = c['doc_id'],n
        t = load()['tabs'].get(key)
        if t:
            rules = set(t['rules'])
            if i in t['station'] and (question is None or len(rows) > 1 or not aside(c['doc_id'],i,quote,text,question)):
                rules.add('dip')
            if rules:
                result.setdefault(key,set()).update(rules)
    return result


def citations(reply):
    trace = reply.get('trace',{})
    ps = passages(trace.get('chunk_ids',[]))
    if reply['status']=='abstain':
        for x in trace.get('dropped',[]):
            j = x.get('passage')
            if isinstance(j,int) and 1<=j<=len(ps):
                yield ps[j-1],x
        return
    try:
        original = json.loads(trace.get('llm_raw') or '{}').get('claims') or []
        original = original + (trace.get('again') or {}).get('claims', [])  # DEXRAG_AGAIN: the sentences of the second call
    except (ValueError,TypeError,AttributeError):
        original = []
    for x in reply.get('claims',[]):
        if not x.get('quote') or not x.get('doc_id'):
            continue
        doc = x['doc_id']
        a,b = x['pages'][0],x['pages'][-1]
        found = [p for p in ps if p['doc_id']==doc and p['pages'][0]<=b and p['pages'][-1]>=a
                 and mvp4.has(mvp4.mvp_index.ws(x['quote']),mvp4.mvp_index.ws(p['text']))]
        # Checked output omits the passage ordinal. Recover it only on exact agreement.
        said = trace.get('completed',{}).get(x.get('text'),x.get('text'))  # DEXRAG_COMPLETE: before the program added to it
        ordinals = {v.get('passage') for v in original if isinstance(v,dict)
                    and v.get('quote')==x['quote'] and v.get('text')==said
                    and isinstance(v.get('passage'),int)}
        if len(ordinals)==1:
            j = next(iter(ordinals))
            if 1<=j<=len(ps) and ps[j-1] in found:
                found = [ps[j-1]]
        if not found:
            found = [p for p in load()['chunks'].values() if p['doc_id']==doc and
                     p['pages'][0]<=b and p['pages'][-1]>=a and
                     mvp4.has(mvp4.mvp_index.ws(x['quote']),mvp4.mvp_index.ws(p['text']))]
        for p in found:
            yield p,x


def intro(classes,lg):
    names = ('、' if lg=='zh' else ', ').join(NAMES[k][lg=='en'] for k in classes)
    return (f'這題涉及{names}，需工程人員確認，不直接提供數值。這一題尚未轉交，請聯絡工程人員。' if lg=='zh' else
            f'This requires engineering review ({names}). No values are given directly. It has not been sent to anyone yet; please contact an engineer.')


def answers():
    """DEXRAG_HRANSWER=1 (operator 2026-12-24: what the manual answers is answered): a checked answer stands with the tables it
    cites under it, and tables without one are shown as what the manual prints. Off: both are the hand-off to a person."""
    return os.environ.get('DEXRAG_HRANSWER') == '1'


# DEXRAG_HRANSWER: above the tables under an answer; and in place of an answer: tables shown whole, or one with its header only
COMPARE = {'zh':'請對照手冊原表。', 'en':'Please check it against the table in the manual.'}
PRINTED = {'zh':('手冊的原表是這樣寫的，請對照；還是不確定，再找真人。', '手冊的原表較長，這裡只列表頭，請依下面的頁次查看；還是不確定，再找真人。'),
           'en':('This is what the manual prints; please check it. If you are still not sure, ask a person.',
                 'The table in the manual is long and only its header is shown here; please look it up on the pages below. If you are still not sure, ask a person.')}


def caption(t,lg):
    count = (f"（共 {t['rows']} 列）" if lg=='zh' else f" ({t['rows']} rows)") if t['long'] else ''
    return mvp4.where(lg,t['doc_id'],*t['pages'])+' '+' > '.join(t['path'])+count


def cited(reply,question=None):
    """The registered tables the reply cites, {(doc, table): registry entry}, and their classes."""
    selected = {}
    classes = set()
    tabs = load()['tabs']
    for c,x in citations(reply):
        for key,rules in bind(c,x.get('quote') or '',x.get('text',''),question=question if reply['status']=='answer' else None).items():
            selected[key] = tabs[key]
            classes.update(rules)
    return selected,classes


def apply(reply,lg,question=None):
    if reply.get('status') not in ('answer','abstain') or 'handoff' in reply or 'attached' in reply:
        return reply
    selected,classes = cited(reply,question)
    if not selected:
        return reply
    tabs = load()['tabs']
    normalize = lambda s: re.sub(r'\s+','',s).casefold()
    for t in list(selected.values()):
        for key,u in tabs.items():
            if len(selected)>=4:
                break
            if (u['doc_id']==t['doc_id'] and normalize(t['header']).strip('|') and
                    normalize(t['header'])==normalize(u['header']) and
                    max(t['pages'][0],u['pages'][0])<=min(t['pages'][1],u['pages'][1])+1):
                selected[key]=u
    tables = [render(t,lg) for t in list(selected.values())[:4]]
    classes = sorted(classes)
    shown = [caption(t,lg)+'\n'+t['text'] for t in tables]
    if answers() and reply['status']=='answer':
        attached = [COMPARE[lg]]+shown  # desk.py takes the same text off the end again
        return reply | dict(reply='\n\n'.join([reply['reply']]+attached), attached=attached)
    body = [PRINTED[lg][any(t['long'] for t in tables)] if answers() else intro(classes,lg)]+shown
    return dict(status='abstain', route='hr_handoff', reply='\n\n'.join(body), claims=[],
                handoff={'class':classes,'tables':tables} | ({'printed':True} if answers() else {}), flow={'next':'handoff'},
                timings=reply.get('timings',{}),model=reply.get('model'))

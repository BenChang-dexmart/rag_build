"""Build H1 from canonical engine tables and chunk ancestry only.

python build_hr.py [--version 1] [--out PATH]. Version 1 also registers pin tables; hr.NAMES needs its pin entry back to
serve it."""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import mvp4
import lookup_v3

ROOT = Path(__file__).parent
CHUNKS = ROOT/'index_mvp3/chunks.jsonl'
DIP = re.compile(r'SW\d+\s*[-－]\s*\d+|ID\d+\s*\(SW|撥碼|指撥|\bDIP\b', re.I)
PDO = re.compile(r'(?:PDO|Multi[- ]CMD)\s*(?:Mapping|映射)', re.I)
PIN = re.compile(r'\bPins?\b|腳位|接腳|端子', re.I)
NAME = re.compile(r'Node\s*ID|站號|局號|Slave\s*ID|通訊\s*ID', re.I)
CLASSES = {1: ('dip','pdo','pin','note'), 2: ('dip','pdo','note')}
VERSION = 2


def inventory(chunks, version=VERSION):
    """marks: the classes whose markers stand in or near the table, registered or not."""
    by_line = defaultdict(list)
    for c in chunks:
        for line in c['text'].splitlines():
            if line.startswith('|'):
                by_line[c['doc_id'],line].append(c)
    for doc in sorted({c['doc_id'] for c in chunks}):
        sl = mvp4.src_lines(doc)
        for num,t in mvp4.row_tables(doc).items():
            a,b = t['first'],t['last']
            lines = [raw for _,_,raw in sl[a:b+1] if raw.startswith('|')]
            matches = {c['chunk_id']:c for i in t['rows']+[a]
                       for c in by_line[doc,sl[i][2]] if c['pages'][0]<=sl[i][0]<=c['pages'][-1]}
            if not matches:
                matches = {c['chunk_id']:c for c in chunks if c['doc_id']==doc and
                           c['pages'][0]<=sl[a][0]<=c['pages'][-1] and c['section_title']==t['title']}
            c = max(matches.values(), key=lambda x: (t['title'] in x['section_title'], sum(l in x['text'] for l in lines)), default=None)
            header = sl[t['head_line']][2] if t['header'] else ''
            title = t['title']
            path = ' '.join(c['section_path']) if c else ''
            body = '\n'.join(lines)
            rules = []
            if DIP.search(title+'\n'+body):
                rules.append('dip')
            if PDO.search(path+' '+title):
                rules.append('pdo')
            if PIN.search(header):
                rules.append('pin')
            if mvp4.SERIES_NOTE.search(body):
                rules.append('note')
            rules = [r for r in rules if r in CLASSES[version]]
            station = [i for i in t['rows'] if any(NAME.fullmatch(v.strip()) for v in lookup_v3.cells(sl[i][2]))]
            nearby = '\n'.join(raw for _,_,raw in sl[max(0,a-5):b+5])
            marks = [k for k,rxs in (('dip',(DIP,NAME)),('pdo',(PDO,)),('pin',(PIN,)),('note',(mvp4.SERIES_NOTE,)))
                     if k in CLASSES[version] and any(rx.search(nearby+' '+path) for rx in rxs)]
            yield dict(doc_id=doc, table=num, pages=[sl[a][0],sl[b][0]], title=title,
                       section=f"s{c['section_index']:03}" if c else '', chunks=list(matches),
                       header=header, rows=len(t['rows']), rules=rules, station=station,
                       marks=marks)


def build(version=VERSION):
    data = CHUNKS.read_bytes()
    tables = list(inventory(list(map(json.loads,data.splitlines())),version))
    registered = [{k:v for k,v in t.items() if k!='marks'} | dict(near=bool(t['marks']))
                  for t in tables if t['rules'] or t['station']]
    return dict(version=version,sha256=hashlib.sha256(data).hexdigest(),tables=registered,
                total=sum(t['rows'] for t in tables))


def dumps(reg):
    return json.dumps(reg,ensure_ascii=False,indent=2)+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',type=int,choices=CLASSES,default=VERSION)
    parser.add_argument('--out',type=Path,default=ROOT/'hr_registry.json')
    args = parser.parse_args()
    reg = build(args.version)
    print(reg['total'],sum(t['rows'] if t['rules'] else len(t['station']) for t in reg['tables']))
    args.out.write_text(dumps(reg))

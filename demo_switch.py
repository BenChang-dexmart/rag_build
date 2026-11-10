#!/usr/bin/env python3
"""Offline pack/proof/compare helpers, plus the host-only HTTP rehearsal client.

Runtime code comes from the pinned revision; this module never imports it on the
laptop. No question-specific behavior is added to the answering application.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unicodedata
import urllib.request

ROOT = Path(__file__).resolve().parent
REV = '2997be499f93630fe8fa299d5debad9505664e12'
PACK = ROOT / 'gpu_job/mvp3_job_demo_2997be4.tgz'
REHEARSAL = Path('/data/Dexmart/rag/docs/demo/2026-11-08-rehearsal.md')
BASELINE = Path('/data/Dexmart/rag/docs/demo/rehearsal_2026-11-06.jsonl')


def rows(path):
    return [json.loads(s) for s in Path(path).read_text('utf-8').splitlines() if s.strip()]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def atomic(path, data):
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    tmp.replace(path)


def tables(text):
    general, think = [], []
    section = ''
    for line in text.splitlines():
        if line.startswith('## '):
            section = line
        cells = [s.strip() for s in line.strip().strip('|').split('|')]
        if not line.startswith('|') or not cells[0].isdigit():
            continue
        if '一般 mode' in section:
            general.append({'number': int(cells[0]), 'id': cells[1], 'expected': cells[2]})
        elif '思考 mode' in section:
            think.append({'number': int(cells[0]), 'id': cells[1], 'theme': cells[2]})
    if len(general) != 10 or len(think) != 8:
        raise ValueError('rehearsal must specify 10 general and 8 think questions')
    return general, think


def deadline_epoch(value):
    d = dt.datetime.fromisoformat(value)
    if d.tzinfo is None:
        raise ValueError('deadline requires timezone')
    local = d.astimezone(dt.timezone(dt.timedelta(hours=8)))
    now = dt.datetime.now(local.tzinfo)
    if local.date() != now.date():
        raise ValueError('deadline must be today in Asia/Taipei')
    if d <= now:
        raise ValueError('deadline must be in the future')
    if local.time() > dt.time(21, 30):
        raise ValueError('deadline exceeds 21:30 Asia/Taipei')
    return int(d.timestamp())


def document_keys(chunks):
    # Exact retrieve.prefix_text + emb_key, without importing runtime modules.
    return [hashlib.sha256(('document\0' + '\n'.join([
        c.get('title') or '', *(c.get('section_path') or []), c['text']])).encode()).hexdigest()
            for c in chunks]


def prove(expected, actual):
    a, b = rows(Path(expected) / 'chunks.jsonl'), rows(Path(actual) / 'chunks.jsonl')
    # Full rows include provenance, source SHA, pages and search metadata.
    if not a or a != b:
        raise ValueError('Fact-4 chunks differ from pinned source rebuild')
    keys = document_keys(a)
    return {'chunks': len(a), 'reference_chunks_sha256': sha(Path(expected) / 'chunks.jsonl'),
            'candidate_chunks_sha256': sha(Path(actual) / 'chunks.jsonl'),
            'text_sha256': hashlib.sha256('\n'.join(c['text'] for c in a).encode()).hexdigest(),
            'corpus_hash': hashlib.sha256('\n'.join(sorted(keys)).encode()).hexdigest(),
            'full_rows_equal': True, 'ordered_keys_equal': keys == document_keys(b)}


def pack():
    if PACK.exists() or PACK.is_symlink():
        raise ValueError(f'preserve existing pack: {PACK}')
    # Same runtime surface as mvp3_gpu.CODE/DATA, with a fresh index and graph.
    # Never enumerate/read the forbidden sheet or any sealed data.
    patterns = ('*.py', 'eval/*.py', 'eval/reason1/*.py', 'demo/*.py', 'demo/*.sh',
                'demo/static/*.html', 'demo/questions.json', 'mvp4_prompts/*.txt',
                'llm1_prompts/mvp3/*', 'requirements-*.txt', 'gpu_demo.sh',
                'terminology.json', 'short_refs.json', 'product_registry.json', 'corpus.json',
                'eval/results/GPU1_freeze.json', 'eval/mvp3_dev.jsonl',
                'eval/reason1/ai_dev.jsonl', 'eval/reason1/cases_seed.jsonl',
                'eval/reason1/spec_parts/*.jsonl', 'eval/graph1/parts/*.jsonl',
                'eval/graph1/dev_g3.jsonl', 'corpus_v3/build.py', 'corpus_v3/verify.py',
                'corpus_v3/src/*.md', 'corpus_v3/corpus.json', 'corpus_v3/docs.json',
                'corpus_v3/product_registry.json', 'corpus_v3/ai_rulings.json')
    tracked = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', REV], cwd=ROOT, text=True).splitlines()
    # Path.match semantics: root '*.py' must not recursively include unrelated files.
    def selected(n):
        return any(len(n.split('/')) == len(p.split('/')) and fnmatch.fnmatchcase(n, p)
                   for p in patterns)
    names = [n for n in tracked if selected(n) and not Path(n).name.startswith('test_')]
    with tempfile.TemporaryDirectory(prefix='demo-2997be4-') as tmp:
        stage = Path(tmp)
        for n in names:
            dest = stage / n
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(subprocess.check_output(['git', 'show', f'{REV}:{n}'], cwd=ROOT))
        # Figures are ignored generated assets, as in mvp3_gpu.pack; bind hashes.
        figures = {}
        for source in (Path('/data/Dexmart/rag'), ROOT):
            for p in (source / 'corpus_v3/figs').glob('*/*.png'):
                figures[p.relative_to(source)] = p
        if not figures:
            raise ValueError('missing generated PNG assets from original DEMO pack')
        for name, p in figures.items():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
        (stage / 'gpu_job').mkdir()
        (stage / 'index').mkdir()
        for name in ('demo_switch.py', 'demo_switch_host.sh', 'gpu_demo_rehearsal.sh'):
            shutil.copyfile(ROOT / name, stage / name)
        shutil.copyfile(REHEARSAL, stage / 'demo/rehearsal.md')
        shutil.copyfile(BASELINE, stage / 'demo/baseline.jsonl')
        general, think = tables(REHEARSAL.read_text())
        qs = {q['id']: q for p in ('eval/reason1/ai_dev.jsonl', 'eval/graph1/dev_g3.jsonl')
              for q in rows(stage / p)}
        demo = json.loads((stage / 'demo/questions.json').read_text())
        dev = {q['question']: q for q in rows(stage / 'eval/mvp3_dev.jsonl')}
        for case, q in zip(general, demo, strict=True):
            if dev[q['question']]['id'] != case['id']:
                raise ValueError('demo order differs from rehearsal reference')
            case['question'] = q['question']
        for case in think:
            case['question'] = qs[case['id']]['question']
        atomic(stage / 'demo/rehearsal_cases.json', {'general': general, 'think': think})
        env = os.environ.copy()
        for key in tuple(env):
            if key.startswith(('DEXRAG_', 'DEMO_')) or key in ('PYTHONPATH', 'PYTHONHOME'):
                env.pop(key)
        env.update(DEXRAG_MVP='3', PYTHONDONTWRITEBYTECODE='1', HF_HUB_OFFLINE='1')
        def run(*args):
            subprocess.run([sys.executable, *args], cwd=stage, env=env, check=True)
        run('corpus_v3/build.py')
        run('-c', 'import ingest, retrieve; ingest.ingest(retrieve.MANIFEST, retrieve.INDEX)')
        run('lookup_v3.py', '--build')
        run('spec_v3.py', '--build')
        # cases.build reads the forbidden sheet: copy only the approved seed.
        shutil.copyfile(stage / 'eval/reason1/cases_seed.jsonl', stage / 'index/cases.jsonl')
        run('graph1.py', '--build')
        index = stage / 'index_mvp3'
        # Keep the same pinned dense metadata as mvp3_gpu.pack. The host
        # supplies only verified document vectors, never query-score stores.
        run('-c', 'import embed; from pathlib import Path; import json; '
            'p=Path("index_mvp3/embeddings/bge-m3/meta.json"); '
            'p.parent.mkdir(parents=True, exist_ok=True); '
            'p.write_text(json.dumps({"revision": embed.M3["revision"], "license": "mit"})+"\\n")')
        proof = prove(index, index)
        graph = rows(stage / 'index/graph1.jsonl')
        if not graph or proof['chunks'] != 1850:
            raise ValueError('unexpected index/empty graph')
        # Import with the selected runtime paths, without starting any models.
        runtime = json.loads(subprocess.check_output([sys.executable, '-c',
            'import json, retrieve, graph1, spec_v3, cases, lookup_v3; '
            'print(json.dumps({"chunks":len(retrieve.load_chunks()), '
            '"merged_graph_facts":len(graph1.load()), "spec_rows":len(spec_v3.load()), '
            '"case_rows":len(cases.load()), "lookup_rows":len(lookup_v3.load())}))'],
            cwd=stage, env=env, text=True))
        manifest = {'revision': REV, 'index': proof, 'graph_edges': len(graph),
                    'figure_count': len(figures),
                    'runtime_index': 'index_mvp3', 'runtime_graph': 'index/graph1.jsonl',
                    'reference_only': 'Fact-4 equality is checked on host before accepting its embeddings',
                    'runtime_check': runtime, 'service_environment': {'DEXRAG_TWIN': '0', 'DEXRAG_ROUTE': 'rule'},
                    'files': {str(p.relative_to(stage)): sha(p) for p in sorted(stage.rglob('*')) if p.is_file()}}
        atomic(stage / 'demo_manifest.json', manifest)
        PACK.parent.mkdir(exist_ok=True)
        with PACK.open('xb') as stream:
            with tarfile.open(fileobj=stream, mode='w:gz') as archive:
                for p in sorted(stage.rglob('*')):
                    if p.is_file():
                        archive.add(p, arcname=str(p.relative_to(stage)), recursive=False)
        atomic(PACK.with_suffix('.manifest.json'), manifest)
        print(json.dumps({'pack': str(PACK), 'bytes': PACK.stat().st_size,
                          'sha256': sha(PACK), 'index': proof, 'graph_edges': len(graph)}, indent=2))


def verify_pack(root):
    root = Path(root)
    manifest = json.loads((root / 'demo_manifest.json').read_text())
    if manifest['revision'] != REV:
        raise ValueError('wrong source revision')
    for name, digest in manifest['files'].items():
        p = root / name
        if not p.resolve().is_relative_to(root.resolve()) or sha(p) != digest:
            raise ValueError(f'pack file mismatch: {name}')
    return manifest


def prepare_index(root, fact4, output):
    root, fact4 = Path(root), Path(fact4)
    manifest = verify_pack(root)
    proof = prove(root / 'index_mvp3', fact4)
    if proof['corpus_hash'] != manifest['index']['corpus_hash']:
        raise ValueError('pack corpus mismatch')
    if rows(root / 'index_mvp3/blocks.jsonl') != rows(fact4 / 'blocks.jsonl'):
        raise ValueError('Fact-4 blocks differ from pinned source rebuild')
    proof['full_blocks_equal'] = True
    # Do not copy query vectors/scores (Fact-4 includes sealed query hashes).
    # embed.run_m3 persists scores, not document multi-vectors. Those scores
    # cannot serve arbitrary live Q&A. Only a genuine live cache is reusable.
    import torch
    sys.path.insert(0, str(root))
    import retrieve
    import llm1_host
    import embed
    keys = document_keys(rows(root / 'index_mvp3/chunks.jsonl'))
    dense_path = fact4 / 'embeddings/bge-m3/vectors.jsonl'
    if json.loads((fact4 / 'embeddings/bge-m3/meta.json').read_text())['revision'] != embed.M3['revision']:
        raise ValueError('Fact-4 embedding revision mismatch')
    key_set = set(keys)
    dense = {r['sha']: r['v'] for r in rows(dense_path) if r['sha'] in key_set}
    if set(dense) != set(keys):
        raise ValueError('Fact-4 document dense keys incomplete')
    proof['fact4_dense_document_keys'] = len(dense)
    proof['fact4_dense_sha256'] = sha(dense_path)
    # Install the proven source index at the exact path retrieve.INDEX uses.
    # Preserve the freshly built lookup/spec/graph in index/ separately.
    for name in ('chunks.jsonl', 'blocks.jsonl', 'report.json'):
        shutil.copyfile(fact4 / name, root / 'index_mvp3' / name)
    target_vectors = root / 'index_mvp3/embeddings/bge-m3/vectors.jsonl'
    target_vectors.write_text(''.join(json.dumps({'sha': k, 'v': dense[k]}) + '\n'
                                      for k in sorted(dense)), 'utf-8')
    source_cache = fact4 / 'demo_m3_chunks.pt'
    target_cache = root / 'index_mvp3/demo_m3_chunks.pt'
    if source_cache.exists():
        saved = torch.load(source_cache, map_location='cpu', weights_only=True)
        if saved.get('corpus_hash') != proof['corpus_hash'] or saved.get('keys') != keys:
            raise ValueError('Fact-4 live cache mismatch')
        if set(saved['dense']) != set(keys) or len(saved['colbert']) != len(keys):
            raise ValueError('Fact-4 live cache incomplete')
        if any(not isinstance(v, torch.Tensor) or v.ndim != 2 or v.shape[0] == 0 or
               v.shape[1] != 1024 or not torch.isfinite(v).all() for v in saved['colbert']):
            raise ValueError('Fact-4 live ColBERT tensor invalid')
        shutil.copyfile(source_cache, target_cache)
        proof['cache'] = 'reused validated Fact-4 live cache'
    else:
        # Exactly the encoder used by DemoEngine. Keep its dense output as well
        # (Fact-4 dense uses bf16, live uses fp32); verify drift before reuse.
        chunks = rows(root / 'index_mvp3/chunks.jsonl')
        enc = llm1_host.m3_live('cuda')
        live_dense, colbert = {}, []
        min_cos = 1.0
        for key, chunk in zip(keys, chunks):
            vector, multi = enc(retrieve.prefix_text(chunk, chunk['text']))
            a, b = torch.tensor(vector), torch.tensor(dense[key])
            cosine = float(torch.nn.functional.cosine_similarity(a, b, dim=0))
            min_cos = min(min_cos, cosine)
            if cosine < .99:
                raise ValueError('Fact-4 vs live dense drift > allowed embed.run_m3 threshold')
            live_dense[key] = vector
            colbert.append(multi.cpu())
        torch.save({'corpus_hash': proof['corpus_hash'], 'keys': keys,
                    'dense': live_dense, 'colbert': colbert}, target_cache)
        proof.update(cache='built live fp32 cache; Fact-4 has scores, no document ColBERT tensors',
                     dense_check_min_cos=min_cos)
    proof.update(cache_sha256=sha(target_cache), graph_edges=manifest['graph_edges'],
                 graph_sha256=sha(root / 'index/graph1.jsonl'),
                 installed_index='index_mvp3', reused_index_files=['chunks.jsonl', 'blocks.jsonl', 'report.json'],
                 query_scores_copied=False)
    atomic(output, proof)


def http_json(base, path, payload=None, timeout=10):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(base + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)


def rehearse(root, output, end, base='http://127.0.0.1:8800'):
    root, output = Path(root), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    summary = {'requests': 0, 'server_errors': 0, 'failures': [], 'sections': {
        name: {'planned': planned, 'completed': 0, 'succeeded': 0, 'failed': 0}
        for name, planned in [('general', 10), ('think', 8), ('clarify', 2)]},
        'abort_reason': None, 'completed': False,
        'reboot_test': 'skipped; minimum enabled check recorded by host job'}
    # Keep a partial summary even if the parent's hard timeout kills the client.
    atomic(output / 'summary.json', summary)

    def remaining():
        seconds = end - time.time() - 140
        if seconds <= 0:
            raise TimeoutError('rehearsal deadline')
        return seconds

    def wait_page(startup=False):
        # Startup retains its 15-minute allowance. After a failed request only
        # sustained page/connection failure, not an /ask error, ends the run.
        since = time.monotonic()
        while True:
            budget = remaining()
            try:
                if startup:
                    http_json(base, '/questions', timeout=min(5, budget))
                with urllib.request.urlopen(base + '/', timeout=min(5, remaining())) as response:
                    if response.status != 200:
                        raise ValueError('page not ready')
                return
            except (OSError, ValueError):
                if time.monotonic() - since > (900 if startup else 60):
                    raise TimeoutError('page not ready within 15 min' if startup
                                       else 'server page/connection down for >60s')
                time.sleep(min(5, remaining()))

    def ask(case, mode, section, state=None, expected=None):
        budget = remaining()
        start = time.monotonic()
        record = {'id': case['id'], 'mode': mode, 'section': section,
                  'question': case['question'], 'status': 'error'}
        try:
            reply = http_json(base, '/ask', {'question': case['question'], 'mode': mode,
                                            'state': state}, timeout=min(180, budget))
            record.update(reply)
            record['http_status'] = 200
            if reply.get('status') not in ('answer', 'clarify', 'abstain', 'escalate'):
                raise ValueError('invalid API status')
            if expected and reply['status'] != expected:
                raise ValueError(f'two-turn response did not {expected}')
        except Exception as exc:
            record['error'] = str(exc)
            record.setdefault('http_status', getattr(exc, 'code', None))
        finally:
            record['wall_s'] = round(time.monotonic() - start, 4)
            record['total_s'] = record.get('timings', {}).get('total_s', record['wall_s'])
            with (output / 'answers.jsonl').open('a') as f:
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
                f.flush()
        counts = summary['sections'][section]
        counts['completed'] += 1
        counts['failed' if 'error' in record else 'succeeded'] += 1
        summary['requests'] += 1
        if 'error' in record:
            summary['server_errors'] += 1
            summary['failures'].append({k: record[k] for k in
                                       ('id', 'section', 'status', 'error', 'http_status', 'wall_s', 'total_s')})
        atomic(output / 'summary.json', summary)
        if 'error' in record:
            wait_page()
        return record
    try:
        cases = json.loads((root / 'demo/rehearsal_cases.json').read_text())
        wait_page(startup=True)
        for case in cases['general']:
            ask(case, 'general', 'general')
        for case in cases['think']:
            ask(case, 'think', 'think')
        # The pending state is created by the browser for a fact-path clarify.
        ambiguous = next(c for c in cases['general'] if 'clarify' in c['expected'])
        first = ask(ambiguous | {'id': 'clarify-1'}, 'general', 'clarify', expected='clarify')
        # Follow-up text comes from the approved rehearsal instructions.
        doc = (root / 'demo/rehearsal.md').read_text()
        followup = re.search(r'then 「([^」]+)」', doc)
        if not followup:
            raise ValueError('missing rehearsal follow-up')
        ask({'id': 'clarify-2', 'question': followup[1]}, 'general', 'clarify',
            first.get('state') or {'pending': ambiguous['question'], 'inferred': False}, expected='answer')
        summary['completed'] = True
    except Exception as exc:
        summary['abort_reason'] = str(exc)
        raise
    finally:
        atomic(output / 'summary.json', summary)


def normalized(text):
    return unicodedata.normalize('NFKC', text).casefold()


def key_check(expected, reply, baseline):
    """Conservative lexical smoke check, not a correctness judge.

    Numeric keys are extracted from the expected line, excluding model/index
    identifiers. Non-numeric anchors must also occur in the prior good reply.
    Absence of comparable anchors yields REVIEW, never a vacuous pass.
    """
    # Parameter identifiers and values are independently checked.
    numbers = re.findall(r'(?<![\w.])\d+(?:\.\d+)?(?![\d.]|[a-zA-Z0-9]*[-])', expected)
    numbers = list(dict.fromkeys(numbers))
    # Drop numeric substrings inside alphanumeric model identifiers/hex indexes.
    numbers = [n for n in numbers if re.search(r'(?<![\w.])' + re.escape(n) + r'(?![\w.])', expected)
               or re.search(r'(?<![\w.])' + re.escape(n) + r'\s*(?:V|A|mm|s)\b', expected)]
    found = lambda n: re.search(r'(?<![\d.])' + re.escape(n) + r'(?:\.0+)?(?![\d.])', reply) is not None
    if numbers:
        return 'yes' if all(found(n) for n in numbers) else 'NO'
    words = set(re.findall(r'[a-z]+(?:[-/][a-z]+)*', normalized(expected)))
    stop = {'the', 'a', 'an', 'is', 'of', 'each', 'one', 'no', 'named', 'system', 'asks', 'back', 'which', 'product'}
    anchors = [w for w in words - stop if w in normalized(baseline)]
    if not anchors:
        return 'REVIEW'
    return 'yes' if all(w in normalized(reply) for w in anchors) else 'NO'


def cited(record):
    if record.get('status') == 'clarify':
        return 'n/a'
    if record.get('claims'):
        return 'yes' if all(c.get('quote') and (c.get('doc_id') or c.get('cite')) and
                            (c.get('pages') or c.get('cite')) for c in record['claims']) else 'NO'
    # Historical log omitted structured claims; only title/page text survives.
    return 'yes' if re.search(r'(?:第\s*\d+\s*頁|\bp\.\s*\d+)', record.get('reply', '')) else 'NO'


def compare(results, reference, baseline):
    general, _ = tables(Path(reference).read_text())
    old = {r['id']: r for r in rows(baseline) if r.get('mode') == 'general'}
    new_rows = [r for r in rows(results) if r.get('mode') == 'general' and r['id'] in old]
    new = {r['id']: r for r in new_rows}
    print('| id | status vs expected | status vs 11/06 | key new | key 11/06 | citation new | citation 11/06 | seconds |')
    print('|---|---|---|---|---|---|---|---|')
    ok = len(new_rows) == len(general)
    for case in general:
        a, b = new.get(case['id'], {}), old.get(case['id'], {})
        expected_status = 'clarify' if 'clarify' in case['expected'] else 'answer'
        status = 'yes' if a.get('status') == expected_status else 'NO'
        prior = 'yes' if a.get('status') == b.get('status') and b else 'NO'
        key = ('n/a' if expected_status == 'clarify' else
               key_check(case['expected'], a.get('reply', ''), b.get('reply', '')))
        old_key = ('n/a' if expected_status == 'clarify' else
                   key_check(case['expected'], b.get('reply', ''), b.get('reply', '')))
        values = [case['id'], status, prior, key, old_key, cited(a), cited(b),
                  str(a.get('total_s', a.get('wall_s', '?')))]
        print('| ' + ' | '.join(values) + ' |')
        ok = ok and status == prior == 'yes' and key in ('yes', 'n/a') and cited(a) in ('yes', 'n/a') and not a.get('error')
    print('Key/citation checks are lexical smoke checks; PM reviews complete replies, especially units, conditions and think advice.')
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('pack')
    d = sub.add_parser('deadline'); d.add_argument('value')
    p = sub.add_parser('prepare-index'); p.add_argument('root'); p.add_argument('fact4'); p.add_argument('output')
    r = sub.add_parser('rehearse'); r.add_argument('root'); r.add_argument('output'); r.add_argument('end', type=int)
    c = sub.add_parser('compare'); c.add_argument('results', type=Path)
    c.add_argument('--reference', type=Path, default=REHEARSAL)
    c.add_argument('--baseline', type=Path, default=BASELINE)
    a = parser.parse_args()
    if a.command == 'pack': pack()
    elif a.command == 'deadline': print(deadline_epoch(a.value))
    elif a.command == 'prepare-index': prepare_index(a.root, a.fact4, a.output)
    elif a.command == 'rehearse': rehearse(a.root, a.output, a.end)
    elif a.command == 'compare': sys.exit(0 if compare(a.results, a.reference, a.baseline) else 1)


if __name__ == '__main__':
    main()

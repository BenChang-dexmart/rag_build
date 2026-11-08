"""Offline helpers and shell orchestration using synthetic files/command stubs."""
import datetime as dt
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
from unittest.mock import patch
import urllib.error

import pytest

import demo_switch as D

ROOT = Path(__file__).resolve().parent


def write(path, text, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if executable:
        path.chmod(0o700)
    return path


class FrozenDateTime(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 11, 8, 4, tzinfo=dt.timezone.utc).astimezone(tz)


def test_deadline_converts_and_caps_taiwan(monkeypatch):
    monkeypatch.setattr(D.dt, 'datetime', FrozenDateTime)
    assert D.deadline_epoch('2026-11-08T21:30:00+08:00') == D.deadline_epoch('2026-11-08T13:30:00+00:00')
    # Taiwan date is decisive, including UTC values crossing local midnight.
    for value in ('2026-11-08T21:30:01+08:00', '2026-11-08T13:31:00+00:00',
                  '2026-11-08T12:00:00', '2026-11-09T21:00:00+08:00',
                  '2026-11-07T21:00:00+08:00', '2026-11-08T16:00:00Z',
                  '2026-11-08T11:59:59+08:00', '2026-11-08T12:00:00+08:00'):
        with pytest.raises(ValueError):
            D.deadline_epoch(value)


def test_document_keys_match_runtime_and_bind_order():
    import retrieve
    chunks = [{'text': 'synthetic Ω evidence', 'title': 'Manual', 'section_path': ['Chapter']}]
    assert D.document_keys(chunks) == [retrieve.emb_key('document', retrieve.prefix_text(chunks[0], chunks[0]['text']))]
    assert D.document_keys(chunks) != D.document_keys([chunks[0] | {'title': 'Different'}])


@pytest.mark.parametrize('field,value', [('text', 'changed'), ('source_sha256', 'bad'),
                                        ('pages', [3, 4]), ('title', 'changed')])
def test_proof_refuses_text_provenance_or_search_drift(tmp_path, field, value):
    c = {'chunk_id': 'synthetic:1', 'text': 'evidence', 'title': 'Manual',
         'source_sha256': 'source-hash', 'pages': [1, 2]}
    a, b = tmp_path / 'expected', tmp_path / 'candidate'
    write(a / 'chunks.jsonl', json.dumps(c) + '\n')
    write(b / 'chunks.jsonl', json.dumps(c) + '\n')
    proof = D.prove(a, b)
    assert proof['chunks'] == 1 and proof['ordered_keys_equal']
    assert proof['reference_chunks_sha256'] == proof['candidate_chunks_sha256']
    write(b / 'chunks.jsonl', json.dumps(c | {field: value}) + '\n')
    with pytest.raises(ValueError, match='chunks differ'):
        D.prove(a, b)


def test_verify_pack_refuses_tamper_or_wrong_revision(tmp_path):
    write(tmp_path / 'code.py', 'original')
    manifest = {'revision': D.REV, 'files': {'code.py': D.sha(tmp_path / 'code.py')}}
    D.atomic(tmp_path / 'demo_manifest.json', manifest)
    assert D.verify_pack(tmp_path) == manifest
    write(tmp_path / 'code.py', 'tampered')
    with pytest.raises(ValueError, match='mismatch'):
        D.verify_pack(tmp_path)
    D.atomic(tmp_path / 'demo_manifest.json', manifest | {'revision': 'old'})
    with pytest.raises(ValueError, match='revision'):
        D.verify_pack(tmp_path)


def test_key_and_citation_checks_detect_regressions():
    expected = 'maximum current 32 A, 7 s'
    prior = '32 A for 7 seconds (Manual, p. 4)'
    assert D.key_check(expected, prior, prior) == 'yes'
    assert D.key_check(expected, '320 A for 7 seconds', prior) == 'NO'
    assert D.key_check('no numeric or comparable tokens', 'anything', '') == 'REVIEW'
    assert D.cited({'status': 'answer', 'reply': prior}) == 'yes'
    assert D.cited({'status': 'answer', 'reply': 'unsupported'}) == 'NO'
    assert D.cited({'status': 'clarify'}) == 'n/a'


def test_compare_reference_baseline_and_missing_results(tmp_path, capsys):
    # Baseline log intentionally omitted claims. Its rendered citations survive.
    old = [r for r in D.rows(D.BASELINE) if r.get('mode') == 'general']
    p = write(tmp_path / 'answers.jsonl', ''.join(json.dumps(r) + '\n' for r in old))
    assert D.compare(p, D.REHEARSAL, D.BASELINE)
    assert 'status vs 11/06' in capsys.readouterr().out
    write(p, '\n'.join(json.dumps(r) for r in old[:-1]))
    assert not D.compare(p, D.REHEARSAL, D.BASELINE)


def fake_cases(tmp_path):
    cases = {'general': [{'id': f'g{i}', 'question': f'synthetic {i}',
                          'expected': 'clarify' if i == 9 else 'answer'} for i in range(10)],
             'think': [{'id': f't{i}', 'question': f'synthetic thinking {i}'} for i in range(8)]}
    D.atomic(write(tmp_path / 'demo/rehearsal_cases.json', '{}'), cases)
    write(tmp_path / 'demo/rehearsal.md', 'then 「synthetic model」')
    return cases


def test_http_sequence_and_pending_state_without_network(tmp_path):
    cases = fake_cases(tmp_path)
    out = tmp_path / 'results'; out.mkdir()
    calls = []
    def fake_http(base, path, payload=None, timeout=10):
        if payload is None:
            return cases['general']
        calls.append(payload)
        return {'status': 'clarify' if payload['question'] == 'synthetic 9' else 'answer',
                'reply': 'synthetic reply', 'claims': [], 'timings': {'total_s': .25}}
    response = type('Response', (), {'status': 200, '__enter__': lambda s: s,
                                    '__exit__': lambda *a: None})()
    with patch.object(D, 'http_json', side_effect=fake_http), patch.object(D.urllib.request, 'urlopen', return_value=response):
        D.rehearse(tmp_path, out, D.time.time() + 2000)
    records = D.rows(out / 'answers.jsonl')
    assert len(records) == len(calls) == 20
    assert [p['mode'] for p in calls] == ['general'] * 10 + ['think'] * 8 + ['general'] * 2
    assert calls[-1]['state'] == {'pending': 'synthetic 9', 'inferred': False}
    assert all(r['total_s'] == .25 and 'wall_s' in r for r in records)
    summary = json.loads((out / 'summary.json').read_text())
    assert summary['requests'] == 20 and summary['failures'] == []
    assert [s['completed'] for s in summary['sections'].values()] == [10, 8, 2]


@pytest.mark.parametrize('failure', ['timeout', 'http', 'status', 'clarify_first', 'clarify_second'])
def test_rehearsal_records_failure_and_continues(tmp_path, monkeypatch, failure):
    fake_cases(tmp_path)
    out = tmp_path / 'results'; out.mkdir()
    clock = [1000.0]
    monkeypatch.setattr(D.time, 'time', lambda: clock[0])
    monkeypatch.setattr(D.time, 'monotonic', lambda: clock[0])
    response = type('Response', (), {'status': 200, '__enter__': lambda s: s,
                                    '__exit__': lambda *a: None})()
    calls = []
    bad_index = {'timeout': 11, 'http': 1, 'status': 2, 'clarify_first': 19, 'clarify_second': 20}[failure]
    def fail(base, path, payload=None, timeout=10):
        if payload is None:
            return []
        calls.append(payload)
        if len(calls) == bad_index:
            if failure == 'timeout':
                assert timeout == 180
                clock[0] += 181
                raise TimeoutError('synthetic think >180s')
            if failure == 'http':
                raise urllib.error.HTTPError(base + path, 500, 'synthetic HTTP error', {}, None)
            return {'status': 'unexpected' if failure == 'status' else 'abstain'}
        return {'status': 'clarify' if payload['question'] == 'synthetic 9' else 'answer'}
    with patch.object(D, 'http_json', side_effect=fail), patch.object(D.urllib.request, 'urlopen', return_value=response):
        D.rehearse(tmp_path, out, 4000)
    records = D.rows(out / 'answers.jsonl')
    assert len(records) == len(calls) == 20
    bad = records[bad_index - 1]
    assert bad['error'] and 'status' in bad and bad['total_s'] >= 0
    assert sum('error' in r for r in records) == 1
    if failure == 'timeout':
        assert bad['wall_s'] == bad['total_s'] == 181 and bad['status'] == 'error'
    if failure == 'http':
        assert bad['http_status'] == 500
    if failure == 'status':
        assert bad['status'] == 'unexpected' and bad['http_status'] == 200
    summary = json.loads((out / 'summary.json').read_text())
    assert summary['requests'] == 20 and summary['abort_reason'] is None
    assert summary['failures'][0]['id'] == bad['id'] and len(summary['failures']) == 1
    assert summary['sections'][bad['section']]['failed'] == 1
    assert calls[-1]['state'] == {'pending': 'synthetic 9', 'inferred': False}


@pytest.mark.parametrize('outage', [30, 70])
def test_rehearsal_only_stops_for_sustained_dead_server(tmp_path, monkeypatch, outage):
    fake_cases(tmp_path)
    clock = [1000.0]
    monkeypatch.setattr(D.time, 'time', lambda: clock[0])
    monkeypatch.setattr(D.time, 'monotonic', lambda: clock[0])
    monkeypatch.setattr(D.time, 'sleep', lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    calls = []
    def http(base, path, payload=None, timeout=10):
        if payload is None:
            return []
        calls.append(payload)
        if len(calls) == 1:
            raise ConnectionError('synthetic disconnected')
        return {'status': 'clarify' if payload['question'] == 'synthetic 9' else 'answer'}
    response = type('Response', (), {'status': 200, '__enter__': lambda s: s,
                                    '__exit__': lambda *a: None})()
    def page(*args, **kwargs):
        if calls and clock[0] < 1000 + outage:
            raise ConnectionError('synthetic page down')
        return response
    out = tmp_path / 'results'
    with patch.object(D, 'http_json', side_effect=http), patch.object(D.urllib.request, 'urlopen', side_effect=page):
        if outage > 60:
            with pytest.raises(TimeoutError, match='down for >60s'):
                D.rehearse(tmp_path, out, 4000)
        else:
            D.rehearse(tmp_path, out, 4000)
    summary = json.loads((out / 'summary.json').read_text())
    assert len(D.rows(out / 'answers.jsonl')) == summary['requests'] == (1 if outage > 60 else 20)
    assert len(summary['failures']) == 1
    assert bool(summary['abort_reason']) == (outage > 60)
    assert clock[0] == 1000 + (65 if outage > 60 else 30)


def test_rehearsal_deadline_still_writes_summary(tmp_path):
    fake_cases(tmp_path)
    out = tmp_path / 'results'
    with pytest.raises(TimeoutError, match='deadline'):
        D.rehearse(tmp_path, out, D.time.time() + 100)
    summary = json.loads((out / 'summary.json').read_text())
    assert summary['requests'] == 0 and summary['abort_reason'] == 'rehearsal deadline'


def test_initial_page_timeout_still_writes_summary(tmp_path, monkeypatch):
    fake_cases(tmp_path)
    clock = [1000.0]
    monkeypatch.setattr(D.time, 'time', lambda: clock[0])
    monkeypatch.setattr(D.time, 'monotonic', lambda: clock[0])
    monkeypatch.setattr(D.time, 'sleep', lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    monkeypatch.setattr(D, 'http_json', lambda *a, **kw: [])
    with patch.object(D.urllib.request, 'urlopen', side_effect=ConnectionError('synthetic down')):
        with pytest.raises(TimeoutError, match='15 min'):
            D.rehearse(tmp_path, tmp_path / 'results', 4000)
    summary = json.loads((tmp_path / 'results/summary.json').read_text())
    assert summary['requests'] == 0 and summary['abort_reason'] and not summary['completed']


@pytest.mark.parametrize('cached', [False, True])
def test_prepare_installs_only_proven_documents_and_live_tensors(tmp_path, monkeypatch, cached):
    torch = pytest.importorskip('torch')
    import embed
    import llm1_host
    root, source = tmp_path / 'new', tmp_path / 'fact4'
    chunk = {'chunk_id': 'synthetic:1', 'title': 'Manual', 'text': 'synthetic evidence'}
    key = D.document_keys([chunk])[0]
    for folder in (root / 'index_mvp3', source):
        write(folder / 'chunks.jsonl', json.dumps(chunk) + '\n')
        write(folder / 'blocks.jsonl', json.dumps({'text': chunk['text']}) + '\n')
        write(folder / 'report.json', '{"total_chunks":1}')
    vector = [1.0] + [0.0] * 1023
    multi = torch.ones((2, 1024), dtype=torch.float16)
    write(root / 'index/graph1.jsonl', '{}\n')
    write(root / 'index_mvp3/embeddings/bge-m3/meta.json', '{}')
    write(source / 'embeddings/bge-m3/meta.json', json.dumps({'revision': embed.M3['revision']}))
    write(source / 'embeddings/bge-m3/vectors.jsonl', ''.join(json.dumps(r) + '\n' for r in
          ({'sha': key, 'v': vector}, {'sha': 'query-only-key', 'v': vector})))
    write(source / 'embeddings/m3-colbert/scores.jsonl', 'must not be copied')
    proof = D.prove(root / 'index_mvp3', source)
    monkeypatch.setattr(D, 'verify_pack', lambda p: {'index': proof, 'graph_edges': 1})
    calls = []
    def encoder(device):
        calls.append(device)
        return lambda text: (vector, multi)
    monkeypatch.setattr(llm1_host, 'm3_live', encoder)
    if cached:
        torch.save({'corpus_hash': proof['corpus_hash'], 'keys': [key],
                    'dense': {key: vector}, 'colbert': [multi]}, source / 'demo_m3_chunks.pt')
    output = tmp_path / 'proof.json'
    D.prepare_index(root, source, output)
    actual = json.loads(output.read_text())
    assert actual['full_blocks_equal'] and actual['query_scores_copied'] is False
    assert calls == ([] if cached else ['cuda'])
    installed = D.rows(root / 'index_mvp3/embeddings/bge-m3/vectors.jsonl')
    assert [r['sha'] for r in installed] == [key]
    assert not (root / 'index_mvp3/embeddings/m3-colbert').exists()
    saved = torch.load(root / 'index_mvp3/demo_m3_chunks.pt', weights_only=True)
    assert saved['keys'] == [key] and torch.equal(saved['colbert'][0], multi)


def test_watcher_continuous_ssh_failure_stops_after_twenty_minutes(tmp_path):
    bindir, env = shell_environment(tmp_path)
    write(bindir / 'aws', '#!/bin/bash\necho "$*" >>"$TEST_ROOT/aws.log"\n', True)
    write(bindir / 'ssh', '#!/bin/bash\nexit 255\n', True)
    write(bindir / 'sleep', '#!/bin/bash\nexit 0\n', True)
    write(bindir / 'date', '''#!/bin/bash
if [ "${1:-}" = +%s ]; then
  count=0
  if [ -f "$TEST_ROOT/ticks" ]; then read -r count <"$TEST_ROOT/ticks"; fi
  echo "$((count + 1))" >"$TEST_ROOT/ticks"
  echo "$((TEST_NOW + count * 600))"
else
  /bin/date "$@"
fi
''', True)
    env['TEST_NOW'] = str(int(FrozenDateTime.now(dt.timezone.utc).timestamp()))
    script = (ROOT / 'demo_switch_watch.sh').read_text().replace('/data/Dexmart/rag-post', str(tmp_path)).replace('/home/ben/.local/bin/aws', str(bindir / 'aws'))
    write(tmp_path / 'watch.sh', script)
    write(tmp_path / 'demo_switch.py', (ROOT / 'demo_switch.py').read_text())
    deadline = '2026-11-08T21:30:00+08:00'
    result = subprocess.run(['bash', str(tmp_path / 'watch.sh'), deadline], env=env, capture_output=True, timeout=10)
    assert result.returncode == 1
    done = (tmp_path / 'gpu_job/demo_2997be4/WATCH_DONE').read_text()
    assert 'reason=ssh_unavailable_20min' in done
    assert 'stop-instances' in (tmp_path / 'aws.log').read_text()


def host_environment(tmp_path, free_bytes=20 * 1024 ** 3):
    bindir, env = shell_environment(tmp_path)
    write(bindir / 'mv', '''#!/bin/bash
if [ "${TEST_FAILURE:-}" = second-mv ] && [ "$1" = "$HOME/rag_2997be4_new" ]; then exit 22; fi
exec /bin/mv "$@"
''', True)
    write(bindir / 'df', f'#!/bin/bash\necho Avail\necho {free_bytes}\n', True)
    write(bindir / 'sudo', '''#!/bin/bash
echo "$*" >>"$TEST_ROOT/sudo.log"
if [ "$1 $2" = 'systemctl start' ] && [ "${TEST_FAILURE:-}" = service-start ] &&
   [ "$(cat "$HOME/rag/.version")" = 2997be4 ]; then exit 18; fi
if [ "$1" = shutdown ]; then
  test -f "$HOME/demo_2997be4/DONE" || exit 99
  echo "shutdown enabled=$(cat "$TEST_ROOT/enabled")" >>"$TEST_ROOT/order.log"
fi
case "$1" in
  tee) exec /usr/bin/tee "${@:2}" ;;
  mkdir) exec /usr/bin/mkdir "${@:2}" ;;
  rm) exec /usr/bin/rm "${@:2}" ;;
esac
''', True)
    write(bindir / 'systemctl', '#!/bin/bash\necho enabled\n', True)
    write(tmp_path / 'rag/.demo_pack', 'ae2582fa-old model 40\n')
    write(tmp_path / 'rag/.version', 'c4ee2ec')
    write(tmp_path / 'enabled', 'c4ee2ec')
    write(tmp_path / 'rag/.venv-llm/bin/python', '''#!/bin/bash
if [ "${TEST_FAILURE:-}" = prepare-index ] || [ "${TEST_FAILURE:-}" = rollback-failed ]; then exit 19; fi
echo "{}" >"${@: -1}"
''', True)
    (tmp_path / 'rag/.venv-gpu').mkdir()
    write(tmp_path / 'fact4/index_fact4/chunks.jsonl', '{}')
    installer = '''#!/bin/bash
version=$(cat "$HOME/rag/.version")
if [ "${TEST_FAILURE:-}" = install ] && [ "$version" = 2997be4 ]; then exit 20; fi
echo "$version" >"$TEST_ROOT/enabled"
echo "install $version" >>"$TEST_ROOT/order.log"
echo "$1" >"$HOME/rag/.demo_pack"
if [ "${TEST_FAILURE:-}" = rollback-failed ] && [ "$version" = c4ee2ec ]; then exit 21; fi
'''
    write(tmp_path / 'rag/demo/install.sh', installer)
    stage = tmp_path / 'pack'
    write(stage / 'demo/install.sh', installer)
    write(stage / '.version', '2997be4')
    # This obsolete packaged client must never be used by the parent.
    write(stage / 'demo_switch.py', 'raise RuntimeError("obsolete packaged client")')
    manifest = {'revision': D.REV, 'files': {str(p.relative_to(stage)): D.sha(p)
                                          for p in stage.rglob('*') if p.is_file()}}
    D.atomic(stage / 'demo_manifest.json', manifest)
    upload = tmp_path / 'demo_2997be4_upload'
    write(upload / 'demo_switch.py', (ROOT / 'demo_switch.py').read_text())
    with tarfile.open(upload / 'mvp3_job_demo_2997be4.tgz', 'w:gz') as archive:
        for p in stage.rglob('*'):
            if p.is_file():
                archive.add(p, arcname=str(p.relative_to(stage)), recursive=False)
    results = tmp_path / 'results'; results.mkdir()
    script = (ROOT / 'demo_switch_host.sh').read_text().replace('/home/ubuntu', str(tmp_path)).replace('/etc/systemd', str(tmp_path / 'etc/systemd'))
    host = write(tmp_path / 'host.sh', script)
    return bindir, env, host, results


@pytest.mark.parametrize('free_bytes', [1, 20 * 1024 ** 3])
def test_host_switch_and_rollback_with_stubbed_service(tmp_path, free_bytes):
    bindir, env, host, results = host_environment(tmp_path, free_bytes)
    result = subprocess.run(['bash', str(host), str(results)], env=env, capture_output=True, text=True, timeout=10)
    if free_bytes == 1:
        assert result.returncode != 0 and 'insufficient free disk' in result.stdout
        assert (tmp_path / 'rag/.demo_pack').read_text().startswith('ae2582fa')
        assert not (tmp_path / 'sudo.log').exists()
        return
    assert result.returncode == 0, result.stderr
    override = tmp_path / 'etc/systemd/system/dexmart-demo.service.d/demo2997.conf'
    assert 'Environment=DEXRAG_TWIN=0 DEXRAG_ROUTE=rule' in override.read_text()
    assert (tmp_path / 'rag/.venv-llm').is_symlink()
    assert (results / 'service-enabled.txt').read_text().strip() == 'enabled'
    result = subprocess.run(['bash', str(host), '--rollback'], env=env, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert not override.exists()
    assert (tmp_path / 'rag/.demo_pack').read_text().startswith('ae2582fa')
    assert (tmp_path / 'rag_2997be4_rollback').exists()
    assert (tmp_path / 'enabled').read_text().strip() == 'c4ee2ec'


@pytest.mark.parametrize('failure', ['second-mv', 'prepare-index', 'install', 'service-start', 'page-timeout',
                                    'rollback-failed', 'success'])
def test_automatic_rollback_before_done_and_shutdown(tmp_path, failure):
    bindir, env, host, unused_results = host_environment(tmp_path)
    env['TEST_FAILURE'] = failure
    upload = tmp_path / 'demo_2997be4_upload'
    write(upload / 'demo_switch_host.sh', host.read_text())
    # Keep real deadline validation; replace only the HTTP runner, which is
    # independently tested above, to exercise the real parent without sockets.
    client = (ROOT / 'demo_switch.py').read_text().replace(
        "elif a.command == 'rehearse': rehearse(a.root, a.output, a.end)",
        "elif a.command == 'rehearse':\n"
        "        if os.environ.get('TEST_FAILURE') == 'page-timeout': raise TimeoutError('synthetic page timeout')\n"
        "        atomic(Path(a.output) / 'summary.json', {'requests': 20})")
    write(upload / 'demo_switch.py', client)
    parent = write(tmp_path / 'parent.sh', (ROOT / 'gpu_demo_rehearsal.sh').read_text().replace('/home/ubuntu', str(tmp_path)))
    result = subprocess.run(['bash', str(parent), '2026-11-08T21:30:00+08:00'],
                            env=env, capture_output=True, text=True, timeout=10)
    results = tmp_path / 'demo_2997be4'
    done = json.loads((results / 'DONE').read_text())
    expected = 'not_needed' if failure == 'success' else 'failed' if failure == 'rollback-failed' else 'done'
    assert done['rollback'] == expected, (result.stderr, (results / 'job.log').read_text())
    assert (result.returncode == 0) == (failure == 'success')
    expected_version = '2997be4' if failure == 'success' else 'c4ee2ec'
    assert (tmp_path / 'enabled').read_text().strip() == expected_version
    assert (tmp_path / 'rag/.version').read_text() == expected_version
    order = (tmp_path / 'order.log').read_text().splitlines()
    assert order[-1] == f'shutdown enabled={expected_version}'
    if failure != 'success':
        assert order.count('install c4ee2ec') == 1
        assert (results / 'rollback.txt').read_text().strip() == f'rollback={expected}'
        assert not (tmp_path / 'etc/systemd/system/dexmart-demo.service.d/demo2997.conf').exists()
        assert (tmp_path / 'rag/.venv-llm').is_symlink() is False
    else:
        assert json.loads((results / 'summary.json').read_text())['requests'] == 20


@pytest.mark.parametrize('script', ['demo_switch.sh', 'gpu_demo_rehearsal.sh', 'demo_switch_watch.sh'])
def test_dry_run_is_pure(script):
    result = subprocess.run(['bash', str(ROOT / script), '--dry-run'], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout


def shell_environment(tmp_path):
    bindir = tmp_path / 'bin'; bindir.mkdir()
    # Freeze both Python validation and shell elapsed-time calculations. These
    # subprocess tests must work after the real wall clock passes 21:30.
    write(tmp_path / 'sitecustomize.py', '''import datetime as dt
class FrozenDateTime(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 11, 8, 4, tzinfo=dt.timezone.utc).astimezone(tz)
dt.datetime = FrozenDateTime
''')
    write(bindir / 'date', '''#!/bin/bash
if [ "${1:-}" = +%s ]; then echo 1794110400; else /bin/date "$@"; fi
''', True)
    env = os.environ.copy()
    env.update(PATH=str(bindir) + ':' + env['PATH'], HOME=str(tmp_path), TEST_ROOT=str(tmp_path),
               PYTHONPATH=str(tmp_path) + os.pathsep + env.get('PYTHONPATH', ''))
    return bindir, env


def test_watcher_fetch_failure_still_stops_and_waits(tmp_path):
    bindir, env = shell_environment(tmp_path)
    write(bindir / 'aws', '#!/bin/bash\necho "$*" >>"$TEST_ROOT/aws.log"\n', True)
    write(bindir / 'ssh', '#!/bin/bash\necho DONE\n', True)
    write(bindir / 'scp', '#!/bin/bash\nexit 1\n', True)
    script = (ROOT / 'demo_switch_watch.sh').read_text().replace('/data/Dexmart/rag-post', str(tmp_path)).replace('/home/ben/.local/bin/aws', str(bindir / 'aws'))
    write(tmp_path / 'watch.sh', script)
    write(tmp_path / 'demo_switch.py', (ROOT / 'demo_switch.py').read_text())
    deadline = '2026-11-08T21:30:00+08:00'
    result = subprocess.run(['bash', str(tmp_path / 'watch.sh'), deadline], env=env, capture_output=True, text=True, timeout=10)
    assert result.returncode == 1
    calls = (tmp_path / 'aws.log').read_text()
    assert 'stop-instances' in calls and 'wait instance-stopped' in calls
    done = (tmp_path / 'gpu_job/demo_2997be4/WATCH_DONE').read_text()
    assert 'fetch_status=partial' in done and 'stopped_confirmed=1' in done


def test_watcher_never_claims_done_without_confirmed_stop(tmp_path):
    bindir, env = shell_environment(tmp_path)
    write(bindir / 'aws', '#!/bin/bash\nexit 1\n', True)
    write(bindir / 'ssh', '#!/bin/bash\necho DONE\n', True)
    write(bindir / 'scp', '#!/bin/bash\nexit 1\n', True)
    write(bindir / 'sleep', '#!/bin/bash\nexit 0\n', True)
    script = (ROOT / 'demo_switch_watch.sh').read_text().replace('/data/Dexmart/rag-post', str(tmp_path)).replace('/home/ben/.local/bin/aws', str(bindir / 'aws'))
    write(tmp_path / 'watch.sh', script)
    write(tmp_path / 'demo_switch.py', (ROOT / 'demo_switch.py').read_text())
    deadline = '2026-11-08T21:30:00+08:00'
    result = subprocess.run(['bash', str(tmp_path / 'watch.sh'), deadline], env=env, capture_output=True, timeout=10)
    assert result.returncode == 1
    assert (tmp_path / 'gpu_job/demo_2997be4/WATCH_FAILED').exists()
    assert not (tmp_path / 'gpu_job/demo_2997be4/WATCH_DONE').exists()


@pytest.mark.parametrize('failure', ['switch', 'deadline'])
def test_host_error_marks_done_and_schedules_shutdown(tmp_path, failure):
    bindir, env = shell_environment(tmp_path)
    write(bindir / 'sudo', '#!/bin/bash\necho "$*" >>"$TEST_ROOT/sudo.log"\nexit 0\n', True)
    write(bindir / 'systemctl', '#!/bin/bash\nexit 0\n', True)
    upload = tmp_path / 'demo_2997be4_upload'
    write(upload / 'demo_switch.py', (ROOT / 'demo_switch.py').read_text())
    write(upload / 'demo_switch_host.sh', '#!/bin/bash\nexit 17\n')
    script = (ROOT / 'gpu_demo_rehearsal.sh').read_text().replace('/home/ubuntu', str(tmp_path))
    write(tmp_path / 'host.sh', script)
    deadline = '2026-11-08T21:30:00+08:00'
    if failure == 'deadline':
        deadline = '2026-11-08T21:31:00+08:00'
    result = subprocess.run(['bash', str(tmp_path / 'host.sh'), deadline], env=env, capture_output=True, timeout=10)
    assert result.returncode != 0
    assert json.loads((tmp_path / 'demo_2997be4/DONE').read_text())['exit_status'] != 0
    calls = (tmp_path / 'sudo.log').read_text()
    assert 'shutdown -h ' in calls
    if failure == 'switch':
        assert '--on-calendar=' in calls and 'shutdown -h +2' in calls
    else:
        assert 'shutdown -h now' in calls

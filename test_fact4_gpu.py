"""CPU-only Fact-4 orchestration checks. All host/SSH/SCP/AWS commands are stubs.

Production scripts are copied into TemporaryDirectory and only literal host,
venv and destination paths in those copies are rewritten. No sealed store reads.
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def write(root, name, data, executable=False):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data)
    if executable:
        p.chmod(0o700)
    return p


def records(p):
    return [json.loads(s) for s in p.read_text().splitlines()] if p.exists() else []


class Fact4Tests(unittest.TestCase):
    def invoke(self, root, *args, env=None, timeout=15):
        return subprocess.run(['bash', *args], cwd=root, env=env,
                              capture_output=True, text=True, timeout=timeout)

    def host(self, root):
        source = (ROOT / 'gpu_fact4.sh').read_text()
        source = source.replace('/home/ubuntu/fact4', str(root))
        source = source.replace('/home/ubuntu/rag/.venv-', str(root / '.venv-'))
        write(root, 'gpu_fact4.sh', source)
        # The driver is real; the runtime modules assert that its remapping
        # precedes importing any consumer with derived paths.
        write(root, 'retrieve.py', '''from pathlib import Path
from types import SimpleNamespace
import os
ROOT = Path.cwd()
INDEX = ROOT / 'index_mvp3'
EMBEDDINGS = INDEX / 'embeddings'
MANIFEST = ROOT / 'corpus_v3/corpus.json'
benchmark = SimpleNamespace(CHUNKS=INDEX / 'chunks.jsonl')
''')
        write(root, 'stub_common.py', '''import json, os, signal, sys
from pathlib import Path
import retrieve

def record(command):
 assert retrieve.INDEX == Path.cwd() / 'index_fact4'
 assert retrieve.EMBEDDINGS == retrieve.INDEX / 'embeddings'
 assert retrieve.benchmark.CHUNKS == retrieve.INDEX / 'chunks.jsonl'
 stage = Path(os.environ.get('DEXRAG_QFILE', '')).name
 with open('calls.jsonl', 'a') as f:
  f.write(json.dumps({'cmd': command, 'stage': stage, 'args': sys.argv,
    'env': {k: os.environ.get(k) for k in ('DEXRAG_TWIN', 'DEXRAG_REASON', 'DEXRAG_GRAPH', 'DEXRAG_GRAPH2', 'DEXRAG_GRAPH2_FACT', 'DEXRAG_MVP', 'DEXRAG_DEVICE', 'DEXRAG_ROUTE', 'HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'PYTHONDONTWRITEBYTECODE')}}) + '\\n')
 print('PRIVATE_DIAGNOSTIC', flush=True)
 print('PRIVATE_DIAGNOSTIC', file=sys.stderr, flush=True)
 if os.environ.get('FAIL_AT') == command + ':' + stage:
  error = SystemExit if os.environ.get('FAIL_SYSTEM_EXIT') else RuntimeError
  raise error('synthetic failure')
 if os.environ.get('HANG_AT') == command + ':' + stage: signal.pause()
''')
        write(root, 'ingest.py', '''from pathlib import Path
import json
from stub_common import record

def ingest(manifest, out):
 record('index')
 assert not (Path.cwd() / 'index_mvp3').exists()
 (out / 'report.json').write_text(json.dumps({'total_chunks': 1850}))
 (out / 'chunks.jsonl').write_text('{}\\n')
 return {'total_chunks': 1850}
''')
        write(root, 'embed.py', '''from stub_common import record
M3 = {'revision': 'pinned'}
def main():
 record('embed')
 return 0
''')
        write(root, 'mvp3_gpu.py', '''from stub_common import record
import os, retrieve
GPU_STORE = retrieve.INDEX / 'gpu'
def rerank(deadline):
 assert GPU_STORE.name == 'gpu' and GPU_STORE.parent.name == 'index_fact4'
 record('rerank')
 return {'pairs': 10, 'scored': 9 if os.environ.get('INCOMPLETE_RERANK') else 10}
''')
        write(root, 'fact2_gpu.py', '''from stub_common import record
import json

def prepare(qfile, part):
 record('prepare')
 (part / 'requests.jsonl').write_text('{}\\n')
def render(qfile, part):
 record('render')
 (part / 'answers.jsonl').write_text(json.dumps({'id': 'synthetic', 'status': 'answer'}) + '\\n')
''')
        write(root, 'corpus_v3/build.py', "print('corpus build from labelled source')\n")
        write(root, 'llm1_host.py', '''from pathlib import Path
import json, os, sys
args = sys.argv
assert os.environ.get('DEXRAG_MVP') is None
assert args[args.index('--tier')+1] == '40'
assert args[args.index('--max-len')+1] == '24576'
with open('generation.jsonl', 'a') as f:
 f.write(json.dumps({'args': args, 'qfile': os.environ['DEXRAG_QFILE']}) + '\\n')
print('PRIVATE_GENERATION', flush=True)
print('PRIVATE_GENERATION', file=sys.stderr, flush=True)
if os.environ.get('FAIL_GENERATION'): sys.exit(9)
''')
        for file in ('sealed/mvp9_questions.jsonl', 'sealed/mvp8_questions.jsonl',
                     'sealed/questions.jsonl', 'eval/mvp3_dev.jsonl'):
            write(root, file, '{}\n')
        write(root, 'bin/systemctl', '#!/bin/bash\nprintf "%s\\n" "${DEMO_STATE-inactive}"\nexit 3\n', True)
        write(root, 'bin/sudo', '#!/bin/bash\nprintf "%s\\n" "$*" >> shutdown.calls\nexit "${SHUTDOWN_STATUS:-0}"\n', True)
        # Read-only venv executables; no real venv or model is opened.
        for name in ('.venv-gpu/bin/python3', '.venv-llm/bin/python'):
            write(root, name, '#!/bin/bash\nexec ' + sys.executable + ' "$@"\n', True).chmod(0o500)
        return dict(os.environ, PATH=str(root / 'bin') + ':' + os.environ['PATH'],
                    PYTHONDONTWRITEBYTECODE='1', DEXRAG_TWIN='1', DEXRAG_REASON='1',
                    DEXRAG_GRAPH='1', DEXRAG_GRAPH2='1', DEXRAG_GRAPH2_FACT='1')

    def test_five_stages_and_isolated_index(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.host(root)
            r = self.invoke(root, 'gpu_fact4.sh', '2099-01-01T00:00+08:00', env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            calls = records(root / 'calls.jsonl')
            self.assertEqual(calls[0]['cmd'], 'index')
            prepared = [r for r in calls if r['cmd'] == 'prepare']
            self.assertEqual([r['stage'] for r in prepared],
                             ['mvp9_questions.jsonl', 'mvp8_questions.jsonl', 'questions.jsonl', 'mvp3_dev.jsonl'])
            for row in calls:
                for k, value in dict(DEXRAG_TWIN='0', DEXRAG_MVP='3', DEXRAG_DEVICE='cuda',
                                     DEXRAG_ROUTE='rule', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                                     PYTHONDONTWRITEBYTECODE='1', DEXRAG_REASON=None, DEXRAG_GRAPH=None,
                                     DEXRAG_GRAPH2=None, DEXRAG_GRAPH2_FACT=None).items():
                    self.assertEqual(row['env'][k], value)
            self.assertEqual(len(records(root / 'generation.jsonl')), 4)
            self.assertFalse((root / 'index_mvp3').exists())
            work = root / 'gpu_job/fact4'
            summary = json.loads((work / 'summary.json').read_text())
            self.assertEqual(summary['chunks'], 1850)
            self.assertEqual((summary['tier'], summary['max_model_len'], summary['twin']), (40, 24576, 0))
            self.assertIn('first score', summary['official_F3'])
            self.assertIn('修正後', summary['F2'])
            self.assertTrue(all(s['state'] == 'complete' for s in summary['stages'].values()))
            for stage in ('index', 'f3', 'f2', 'hw1', 'dev'):
                self.assertTrue((work / stage / 'COMPLETE').exists())
                self.assertIn('PRIVATE_DIAGNOSTIC', (work / stage / 'stderr.log').read_text())
            self.assertNotIn('PRIVATE_', (work / 'fact4.log').read_text() + r.stdout + r.stderr)
            self.assertEqual(json.loads((work / 'DONE').read_text())['exit_status'], 0)
            self.assertEqual((root / 'shutdown.calls').read_text(), 'shutdown -h +15\n')
            # Neither a complete nor a partial first pass can be resumed.
            before = (root / 'calls.jsonl').read_bytes()
            again = self.invoke(root, 'gpu_fact4.sh', '2099-01-01T00:00+08:00', env=env)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual((root / 'calls.jsonl').read_bytes(), before)
            self.assertEqual((root / 'shutdown.calls').read_text().count('shutdown'), 1)

    def test_error_preserves_first_pass_and_shutdown(self):
        for failure in ('prepare:mvp9_questions.jsonl', 'prepare:mvp8_questions.jsonl', 'index:',
                        'embed:mvp9_questions.jsonl', 'rerank:mvp9_questions.jsonl', 'render:mvp9_questions.jsonl'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as t:
                root = Path(t); env = self.host(root)
                r = self.invoke(root, 'gpu_fact4.sh', '2099-01-01T00:00+08:00',
                                env=dict(env, FAIL_AT=failure))
                self.assertNotEqual(r.returncode, 0)
                work = root / 'gpu_job/fact4'
                self.assertTrue((work / 'DONE').exists())
                self.assertIn('shutdown -h +15', (root / 'shutdown.calls').read_text())
                summary = json.loads((work / 'summary.json').read_text())
                stage = 'f3' if 'mvp9' in failure else 'f2' if 'mvp8' in failure else 'index'
                if summary['stages']['index']['state'] == 'incomplete': stage = 'index'
                self.assertEqual(summary['stages'][stage]['state'], 'incomplete')
                self.assertEqual(summary['stages']['dev']['state'], 'not_started')
                if stage == 'f2': self.assertTrue((work / 'f3/COMPLETE').exists())
                private = (work / stage / 'stderr.log').read_text()
                self.assertIn('Traceback (most recent call last):', private)
                self.assertIn('RuntimeError: synthetic failure', private)
                self.assertIn('stub_common.py', private)
                public = (work / 'fact4.log').read_text() + r.stdout + r.stderr
                self.assertIn('fact4 driver failed (RuntimeError)', public)
                self.assertNotIn('synthetic failure', public)
                self.assertNotIn('PRIVATE_', public)
                self.assertNotIn('Traceback', public)

    def test_incomplete_rerank_does_not_generate_or_complete(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.host(root)
            r = self.invoke(root, 'gpu_fact4.sh', '2099-01-01T00:00+08:00', env=dict(env, INCOMPLETE_RERANK='1'))
            self.assertNotEqual(r.returncode, 0)
            self.assertFalse((root / 'generation.jsonl').exists())
            self.assertFalse((root / 'gpu_job/fact4/f3/COMPLETE').exists())
            self.assertTrue((root / 'gpu_job/fact4/DONE').exists())

    def test_driver_system_exit_keeps_private_traceback(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.host(root)
            r = self.invoke(root, 'gpu_fact4.sh', '2099-01-01T00:00+08:00',
                            env=dict(env, FAIL_AT='embed:mvp9_questions.jsonl', FAIL_SYSTEM_EXIT='1'))
            self.assertEqual(r.returncode, 1)
            work = root / 'gpu_job/fact4'
            private = (work / 'index/stderr.log').read_text()
            self.assertIn('Traceback (most recent call last):', private)
            self.assertIn('SystemExit: synthetic failure', private)
            public = (work / 'fact4.log').read_text() + r.stdout + r.stderr
            self.assertIn('fact4 driver failed (SystemExit)', public)
            self.assertNotIn('synthetic failure', public)
            self.assertNotIn('Traceback', public)
            self.assertTrue((work / 'DONE').exists())
            self.assertIn('shutdown -h +15', (root / 'shutdown.calls').read_text())

    def test_deadline_kills_workers_and_finalizes(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.host(root)
            deadline = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=3)).isoformat()
            r = self.invoke(root, 'gpu_fact4.sh', deadline, env=dict(env, HANG_AT='rerank:mvp9_questions.jsonl'))
            self.assertEqual(r.returncode, 124, r.stdout + r.stderr)
            work = root / 'gpu_job/fact4'
            self.assertEqual(json.loads((work / 'DONE').read_text())['exit_status'], 124)
            summary = json.loads((work / 'summary.json').read_text())
            self.assertEqual(summary['stages']['f3']['state'], 'incomplete')
            self.assertEqual(summary['stages']['f2']['state'], 'not_started')
            self.assertEqual((root / 'shutdown.calls').read_text(), 'shutdown -h +15\n')

    def test_expired_deadline_and_missing_venv_finalize(self):
        for condition in ('expired', 'missing_venv', 'missing_input', 'generation'):
            with self.subTest(condition=condition), tempfile.TemporaryDirectory() as t:
                root = Path(t); env = self.host(root)
                deadline = '2000-01-01T00:00+08:00' if condition == 'expired' else '2099-01-01T00:00+08:00'
                if condition == 'missing_venv': (root / '.venv-gpu/bin/python3').unlink()
                if condition == 'missing_input': (root / 'sealed/mvp9_questions.jsonl').unlink()
                if condition == 'generation': env['FAIL_GENERATION'] = '1'
                r = self.invoke(root, 'gpu_fact4.sh', deadline, env=env)
                self.assertNotEqual(r.returncode, 0)
                self.assertTrue((root / 'gpu_job/fact4/DONE').exists())
                self.assertTrue((root / 'shutdown.calls').exists())

    def test_preflight_refuses_demo_links_and_prior_job(self):
        for condition in ('active', 'activating', 'unknown', 'symlink', 'old_index', 'old_job'):
            with self.subTest(condition=condition), tempfile.TemporaryDirectory() as t:
                root = Path(t); env = self.host(root)
                if condition in ('active', 'activating', 'unknown'): env['DEMO_STATE'] = condition
                if condition == 'symlink': (root / 'link').symlink_to(root / 'retrieve.py')
                if condition == 'old_index': (root / 'index_fact4').mkdir()
                if condition == 'old_job': (root / 'gpu_job/fact4').mkdir(parents=True)
                r = self.invoke(root, 'gpu_fact4.sh', '2099-01-01T00:00+08:00', env=env)
                self.assertNotEqual(r.returncode, 0)
                self.assertFalse((root / 'calls.jsonl').exists())
                self.assertFalse((root / 'shutdown.calls').exists())

    def test_failed_shutdown_retains_done(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.host(root)
            r = self.invoke(root, 'gpu_fact4.sh', '2000-01-01T00:00+08:00', env=dict(env, SHUTDOWN_STATUS='1'))
            self.assertNotEqual(r.returncode, 0)
            self.assertTrue((root / 'gpu_job/fact4/DONE').exists())

    def pack_fixture(self, root):
        for file in ('gpu_fact4.sh', 'gpu_pack.sh'):
            write(root, file, (ROOT / file).read_text())
        for file in ('fact2_gpu.py', 'mvp4.py', 'mvp3_gpu.py', 'retrieve.py', 'embed.py',
                     'ingest.py', 'mvp_index.py', 'llm1_host.py', 'eval/benchmark.py',
                     'corpus_v3/build.py', 'corpus_v3/verify.py'):
            write(root, file, '# synthetic source\n')
        for file in ('corpus_v3/docs.json', 'corpus_v3/product_registry.json',
                     'index/lookup_v3.jsonl', 'index/spec_v3.jsonl', 'eval/results/GPU1_freeze.json'):
            write(root, file, '{}\n')
        write(root, 'corpus_v3/corpus.json', json.dumps({'documents': [{'markdown': 'manual.md'}]}))
        write(root, 'corpus_v3/src/manual.md', '| [判讀] overall width | 1 |\n')
        write(root, 'eval/mvp3_dev.jsonl', '\n'.join(json.dumps({'id': str(i), 'question': 'synthetic'}) for i in range(150)))
        write(root, 'index_mvp3/chunks.jsonl', 'OLD CACHE')
        write(root, 'eval/reason1/sheet_dev.jsonl', 'MUST NOT READ')

    def test_pack_list_does_not_open_question_files(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); self.pack_fixture(root)
            r = self.invoke(root, 'gpu_pack.sh', 'fact4', '--list', '--f3', '/not-opened/f3',
                            '--f2', '/not-opened/f2', '--hw1', '/not-opened/hw1')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('corpus_v3/src/manual.md', r.stdout)
            self.assertIn('sealed/mvp9_questions.jsonl', r.stdout)
            self.assertNotIn('sheet_dev', r.stdout)
            self.assertNotIn('index_mvp3', r.stdout)

    def test_pack_self_contained_regular_files_private_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / 'repo'; root.mkdir(); self.pack_fixture(root)
            inputs = []
            for name, n in (('f3', 200), ('f2', 201), ('hw1', 206)):
                inputs.append(write(Path(t), name, '\n'.join(json.dumps({'id': str(i), 'question': 'synthetic'}) for i in range(n))))
            source = root / 'corpus_v3/src/manual.md'
            target = write(Path(t), 'labelled.md', source.read_text())
            source.unlink(); source.symlink_to(target)
            out = Path(t) / 'private.tgz'
            args = ('gpu_pack.sh', 'fact4', '--f3', str(inputs[0]), '--f2', str(inputs[1]),
                    '--hw1', str(inputs[2]), '--out', str(out))
            r = self.invoke(root, *args)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(out.stat().st_mode & 0o777, 0o600)
            with tarfile.open(out) as archive:
                self.assertTrue(all(member.isfile() for member in archive))
                self.assertIn('[判讀]', archive.extractfile('corpus_v3/src/manual.md').read().decode())
                self.assertNotIn('index_mvp3/chunks.jsonl', archive.getnames())
                self.assertNotIn('eval/reason1/sheet_dev.jsonl', archive.getnames())
                self.assertEqual(len(archive.extractfile('sealed/mvp9_questions.jsonl').read().splitlines()), 200)
            before = out.read_bytes()
            self.assertNotEqual(self.invoke(root, *args).returncode, 0)
            self.assertEqual(out.read_bytes(), before)
            inputs[0].write_text('{}\n')
            self.assertNotEqual(self.invoke(root, *args[:-1], str(Path(t) / 'bad.tgz')).returncode, 0)
            self.assertFalse((Path(t) / 'bad.tgz').exists())

    def watcher(self, root):
        source = (ROOT / 'fact4_watch.sh').read_text()
        source = source.replace('/data/Dexmart/rag-post', str(root))
        for name in ('mvp9', 'mvp8', 'hw1'):
            source = source.replace('/data/' + name + '-sealed', str(root / 'private' / name))
        source = source.replace('/home/ben/.local/bin/aws', str(root / 'bin/aws'))
        write(root, 'fact4_watch.sh', source)
        stub = '#!' + sys.executable + '\n' + '''import datetime, json, os, sys
from pathlib import Path
root = Path.cwd()
name = Path(sys.argv[0]).name
args = sys.argv[1:]
with open('watch.calls', 'a') as f: f.write(json.dumps({'cmd': name, 'args': args}) + '\\n')
clock = root / 'clock'
now = int(clock.read_text()) if clock.exists() else 1000
if name == 'date':
 print(now if args == ['+%s'] else datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat())
elif name == 'sleep': clock.write_text(str(now + int(args[0])))
elif name == 'ssh':
 count = root / 'ssh.count'
 n = int(count.read_text()) if count.exists() else 0
 count.write_text(str(n + 1))
 if os.environ.get('SSH_FAIL') or (os.environ.get('SSH_RECOVER') and n < 2): sys.exit(255)
 print('RUNNING' if n == 0 else 'DONE')
elif name == 'scp':
 if os.environ.get('SCP_FAIL'): sys.exit(1)
 dest = Path(args[-1]); dest.mkdir(parents=True, exist_ok=True)
 for a in args:
  if a.startswith('ubuntu@'):
   tag = a.rsplit('/', 1)[-1]
   (dest / ('fetched-' + tag)).write_text('synthetic ' + tag)
elif name == 'aws':
 if os.environ.get('AWS_FAIL_AT') in args:
  print('synthetic AWS diagnostic', file=sys.stderr)
  print('LAST_AWS_ERROR', file=sys.stderr)
  sys.exit(1)
 if 'stop-instances' in args and os.environ.get('AWS_FAIL_ONCE'):
  once = root / 'aws.once'
  if not once.exists(): once.touch(); sys.exit(1)
'''
        for name in ('ssh', 'scp', 'aws', 'sleep', 'date'):
            write(root, 'bin/' + name, stub, True)
        return dict(os.environ, PATH=str(root / 'bin') + ':' + os.environ['PATH'])

    def test_watcher_fetches_private_stages_then_stop_wait_done(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.watcher(root)
            r = self.invoke(root, 'fact4_watch.sh', env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            calls = records(root / 'watch.calls')
            cmds = [c['cmd'] for c in calls]
            self.assertEqual(cmds.count('scp'), 4)
            self.assertEqual(cmds.count('ssh'), 2)
            aws = [c['args'] for c in calls if c['cmd'] == 'aws']
            self.assertIn('stop-instances', aws[0])
            self.assertIn('instance-stopped', aws[1])
            self.assertGreater(cmds.index('aws'), max(i for i, c in enumerate(cmds) if c == 'scp'))
            self.assertTrue((root / 'private/mvp9/fact4/fetched-f3').exists())
            self.assertTrue((root / 'private/mvp9/fact4/fetched-index').exists())
            self.assertTrue((root / 'private/mvp8/fact4/fetched-f2').exists())
            self.assertTrue((root / 'private/hw1/fact4/fetched-hw1').exists())
            work = root / 'gpu_job/fact4'
            self.assertTrue((work / 'fetched-dev').exists())
            self.assertFalse((work / 'fetched-f3').exists())
            done = (work / 'WATCH_DONE').read_text()
            for field in ('started_utc=', 'remote_done_utc=', 'stop_requested_utc=', 'stopped_utc=', 'fetch_status=complete'):
                self.assertIn(field, done)
            self.assertFalse((work / '.watch-lock').exists())
            self.assertNotEqual(self.invoke(root, 'fact4_watch.sh', env=env).returncode, 0)

    def test_watcher_stops_after_20min_ssh_failure_without_fetch(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.watcher(root)
            r = self.invoke(root, 'fact4_watch.sh', env=dict(env, SSH_FAIL='1'))
            self.assertEqual(r.returncode, 1)
            calls = records(root / 'watch.calls')
            self.assertFalse(any(c['cmd'] == 'scp' for c in calls))
            self.assertEqual(sum(c['cmd'] == 'ssh' for c in calls), 11)
            self.assertIn('reason=ssh_unavailable_20min', (root / 'gpu_job/fact4/WATCH_DONE').read_text())
            self.assertEqual(int((root / 'clock').read_text()), 2200)
            self.assertEqual(len([c for c in calls if c['cmd'] == 'aws']), 2)

    def test_watcher_fetch_failure_still_stops_and_records_partial(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.watcher(root)
            r = self.invoke(root, 'fact4_watch.sh', env=dict(env, SCP_FAIL='1'))
            self.assertEqual(r.returncode, 1)
            calls = records(root / 'watch.calls')
            self.assertEqual(len([c for c in calls if c['cmd'] == 'scp']), 4)
            self.assertEqual(len([c for c in calls if c['cmd'] == 'aws']), 2)
            self.assertIn('fetch_status=partial', (root / 'gpu_job/fact4/WATCH_DONE').read_text())

    def test_watcher_recovers_ssh_and_retries_aws(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); env = self.watcher(root)
            r = self.invoke(root, 'fact4_watch.sh', env=dict(env, SSH_RECOVER='1', AWS_FAIL_ONCE='1'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            calls = records(root / 'watch.calls')
            self.assertEqual(len([c for c in calls if c['cmd'] == 'aws']), 3)
            self.assertTrue((root / 'gpu_job/fact4/WATCH_DONE').exists())
            self.assertEqual([c['args'] for c in calls if c['cmd'] == 'sleep'], [['120']] * 3)

    def test_watcher_bounds_aws_stop_and_wait_failures(self):
        for operation in ('stop-instances', 'instance-stopped'):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as t:
                root = Path(t); env = self.watcher(root)
                r = self.invoke(root, 'fact4_watch.sh', env=dict(env, AWS_FAIL_AT=operation))
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                calls = records(root / 'watch.calls')
                aws = [c for c in calls if c['cmd'] == 'aws']
                self.assertEqual(sum(operation in c['args'] for c in aws), 30)
                self.assertEqual(len(aws), 30 if operation == 'stop-instances' else 31)
                # One poll sleep, then 29 gaps between the 30 failed attempts.
                self.assertEqual([c['args'] for c in calls if c['cmd'] == 'sleep'], [['120']] * 30)
                work = root / 'gpu_job/fact4'
                failed = (work / 'WATCH_FAILED').read_text()
                self.assertIn('failed_utc=', failed)
                self.assertIn('last_error=LAST_AWS_ERROR\n', failed)
                self.assertIn('exit_status=1', failed)
                self.assertFalse((work / 'WATCH_DONE').exists())
                self.assertFalse((work / '.watch-lock').exists())
                before = (root / 'watch.calls').read_bytes()
                self.assertNotEqual(self.invoke(root, 'fact4_watch.sh', env=env).returncode, 0)
                self.assertEqual((root / 'watch.calls').read_bytes(), before)

    def test_shell_syntax_and_side_effect_free_dry_runs(self):
        r = self.invoke(ROOT, '-n', 'gpu_fact4.sh')
        self.assertEqual(r.returncode, 0, r.stderr)
        for file in ('gpu_fact4.sh', 'fact4_watch.sh', 'gpu_pack.sh'):
            self.assertEqual(self.invoke(ROOT, '-n', file).returncode, 0)
        for file in ('gpu_fact4.sh', 'fact4_watch.sh'):
            r = self.invoke(ROOT, file, '--dry-run')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('stop', r.stdout)


if __name__ == '__main__':
    unittest.main()

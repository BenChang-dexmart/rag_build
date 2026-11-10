"""PH-2/C1 CPU regressions: synthetic inputs, no model, network, or sealed reads."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import types
import unittest
import urllib.error
from unittest.mock import patch

os.environ['DEXRAG_MVP'] = '3'
import fact2_gpu as F
import mvp3_gpu as P
import mvp4 as M


TAG = '[中英版不一致：zh p1 = 32 registers；en p2 = 16 registers]'


def chunk(doc, text, page=1, suffix='s001:c000'):
    return dict(chunk_id=doc + ':' + suffix, doc_id=doc, title=doc, section_title='',
                text=text, pages=[page, page], n_chars=len(text))


class Twins(unittest.TestCase):
    def setUp(self):
        self.old = chunk('dev-com-zh', '| Limit | 32 registers ' + TAG + ' |')
        self.new = chunk('dev-com-en', '| Limit | 16 registers ' + TAG + ' |', 2)
        self.by = {c['chunk_id']: c for c in (self.old, self.new)}
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(M, 'TWIN', True))
        self.stack.enter_context(patch.object(M, 'src_lines', side_effect=lambda doc: [
            (c['pages'][0], M.mvp_index.ws(c['text']), c['text']) for c in self.by.values() if c['doc_id'] == doc]))

    def test_old_only_appends_numbered_passage_without_changing_topk(self):
        ids = [self.old['chunk_id']]
        out = M.widen(ids, self.by)
        self.assertEqual(out, ids + [self.new['chunk_id']])
        self.assertEqual(ids, [self.old['chunk_id']])
        passages = [M.passage(cid, self.by) for cid in out]
        self.assertEqual(passages[1]['pages'], [2, 2])
        self.assertEqual(passages[1]['text'], self.new['text'])
        self.assertIn('[2]', M.messages('What limit?', passages)[1]['content'])

    def test_switch_off_is_previous_context(self):
        with patch.object(M, 'TWIN', False):
            self.assertEqual(M.widen([self.old['chunk_id']], self.by), [self.old['chunk_id']])

    def test_same_edition_and_pending_pairs(self):
        for pair in ('bvp-ss', 'pending'):
            old, new = chunk(pair + '-zh', TAG), chunk(pair + '-en', TAG, 2)
            by = {c['chunk_id']: c for c in (old, new)}
            self.assertEqual(M.twins([old['chunk_id']], by), [])

    def test_newer_side_already_present_including_sibling(self):
        ids = list(self.by)
        self.assertEqual(M.twins(ids, self.by), [])
        other = chunk('dev-com-en', 'Intro', 2, 's002:c000')
        self.by[other['chunk_id']] = other
        self.assertEqual(M.twins([ids[0], other['chunk_id'] + '+' + ids[1]], self.by), [])
        self.assertEqual(M.twins([self.new['chunk_id']], self.by), [])

    def test_no_note_and_other_note_kinds(self):
        for text in ('| Limit | 32 registers |', '[待確認：en p2]', '[手冊不一致：en p2]',
                     '[中英版不一致：not a page pair]'):
            self.old['text'] = text
            self.assertEqual(M.twins([self.old['chunk_id']], self.by), [])

    def test_no_other_document_kind_or_page_matches(self):
        self.new['doc_id'] = 'dev-um-en'
        self.assertEqual(M.twins([self.old['chunk_id']], self.by), [])
        self.new['doc_id'], self.new['pages'] = 'dev-com-en', [3, 3]
        self.assertEqual(M.twins([self.old['chunk_id']], self.by), [])

    def test_flags_and_absent_side_keep_existing_behaviour(self):
        for tag in ('[待確認：value]', '[手冊疑似錯誤：value]'):
            self.new['text'] = TAG + tag
            self.assertEqual(M.twins([self.old['chunk_id']], self.by), [])
        self.old['text'] = TAG.replace('16 registers', 'not listed')
        self.assertEqual(M.twins([self.old['chunk_id']], self.by), [])

    def test_absent_on_either_side_skips_even_when_newer_chunk_exists(self):
        for value in ('32 registers', '16 registers'):
            for absent in ('absent', '未列出'):
                with self.subTest(value=value, absent=absent):
                    self.old['text'] = TAG.replace(value, absent)
                    self.assertEqual(M.widen([self.old['chunk_id']], self.by), [self.old['chunk_id']])

    def test_decision25_notice_follows_question_language_and_preserves_values(self):
        output = {'text': json.dumps({'status': 'answer', 'claims': [
            {'text': 'Limit 32 registers', 'quote': 'Limit 32 registers', 'passage': 1}]})}
        for question, lg in (('DEV 上限是多少？', 'zh'), ('What is the DEV limit?', 'en')):
            with self.subTest(lg=lg), patch.object(M, 'check', return_value=('dev-com-zh', 1, 1)), \
                    patch.object(M, 'titles', return_value={'dev-com-zh': 'Manual ZH', 'dev-com-en': 'Manual EN'}), \
                    patch.object(M, 'pages_of', side_effect=lambda doc: {1: '32 registers', 2: '16 registers'}):
                reply = M.answer({'question': question}, output, [self.old])['reply']
                expected = M.NOTE[lg]['newer_pair'].format(
                    nl=M.LANG[lg]['en'], ol=M.LANG[lg]['zh'],
                    new=M.side(lg, 'dev-com-zh', 'en', '2', '16 registers'),
                    old=M.side(lg, 'dev-com-zh', 'zh', '1', '32 registers'))
                self.assertIn(expected, reply)
                self.assertIn('16 registers', reply)
                self.assertIn('32 registers', reply)
                self.assertNotIn('Note:' if lg == 'zh' else '注意：', reply)

    def test_duplicate_notes_do_not_duplicate_chunks_or_expand_recursively(self):
        self.old['text'] = TAG + TAG
        self.assertEqual(M.twins([self.old['chunk_id']], self.by), [self.new['chunk_id']])
        self.assertEqual(M.twins(M.widen([self.old['chunk_id']], self.by), self.by), [])

    def test_note_in_sibling_is_seen(self):
        intro = chunk('dev-com-zh', 'Intro')
        self.old['chunk_id'] = 'dev-com-zh:s001:c001'
        self.by = {c['chunk_id']: c for c in (intro, self.old, self.new)}
        self.assertEqual(M.widen([intro['chunk_id']], self.by),
                         [intro['chunk_id'] + '+' + self.old['chunk_id'], self.new['chunk_id']])

    def test_multiple_page_chunks_select_annotation_then_fallback(self):
        other = chunk('dev-com-en', 'Unrelated row', 2, 's002:c000')
        self.by[other['chunk_id']] = other
        self.assertEqual(M.twins([self.old['chunk_id'], other['chunk_id']], self.by), [self.new['chunk_id']])
        self.new['text'] = 'Limit 16 registers'
        self.assertEqual(M.twins([self.old['chunk_id']], self.by), [self.new['chunk_id'], other['chunk_id']])

    def test_zh_can_be_the_newer_side(self):
        old, new = chunk('ev-ss-en', TAG), chunk('ev-ss-zh', TAG, 1)
        by = {c['chunk_id']: c for c in (old, new)}
        self.assertEqual(M.twins([old['chunk_id']], by), [new['chunk_id']])

    def test_requests_preserve_raw_topk_and_append_twin(self):
        qs = [{'id': 'synthetic', 'question': 'What DEV limit?'}]
        with tempfile.TemporaryDirectory() as temp, patch.object(M, 'retrieved', return_value={'synthetic': [self.old]}), \
                patch.object(M, 'routes', return_value={'synthetic': ['dev']}), \
                patch.object(M.retrieve, 'load_chunks', return_value=list(self.by.values())), \
                patch.object(M, 'exact', return_value=[]), contextlib.redirect_stdout(io.StringIO()):
            req = Path(temp) / 'req.jsonl'
            M.requests(qs, req, models=(F.MODEL,), ks=(10,))
            row = F.rows(req)[0]
            self.assertEqual(row['topk_ids'], [self.old['chunk_id']])
            self.assertEqual(row['chunk_ids'], [self.old['chunk_id'], self.new['chunk_id']])


class Packing(unittest.TestCase):
    def test_listing_never_opens_sealed_inputs_and_omits_reason_data(self):
        with patch.object(Path, 'read_text', side_effect=AssertionError('no reads')), \
                patch.object(Path, 'read_bytes', side_effect=AssertionError('no reads')), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            P.pack_fact2(None, Path('/not-opened/hw1'), Path('/not-opened/f2'), True)
        text = output.getvalue()
        self.assertIn('sealed/questions.jsonl', text)
        self.assertIn('sealed/mvp8_questions.jsonl', text)
        self.assertIn('gpu_fact2.sh', text)
        self.assertIn('corpus_v3/ai_rulings.json', text)
        self.assertNotIn('sheet_dev.jsonl', text)
        self.assertNotIn('index/graph1.jsonl', text)

    def test_sealed_rx_still_rejects_accidental_inputs(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(P, 'ROOT', Path(temp)), \
                patch.object(P, 'DATA', ['holdout.jsonl']):
            (Path(temp) / 'holdout.jsonl').touch()
            with self.assertRaises(SystemExit): P.fact2_names()

    def test_pack_is_self_contained_private_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp); root = base / 'repo'; root.mkdir()
            hw1, f2 = base / 'hw1.jsonl', base / 'f2.jsonl'
            for p, n in ((hw1, 206), (f2, 200)):
                F.emit(p, [{'id': str(i), 'question': 'Synthetic'} for i in range(n)])
            baseline = root / 'gpu_job/fact2_recheck/dev_hw1_int4_source.jsonl'
            baseline.parent.mkdir(parents=True); baseline.write_text('{}\n')
            content = base / 'code.py'; content.write_text('synthetic')
            (root / 'linked.py').symlink_to(content)
            out = base / 'job.tgz'
            with patch.object(P, 'ROOT', root), patch.object(P, 'CODE', ['*.py']), \
                    patch.object(P, 'DATA', []), contextlib.redirect_stdout(io.StringIO()):
                P.pack_fact2(out, hw1, f2)
                with self.assertRaises(FileExistsError): P.pack_fact2(out, hw1, f2)
                with self.assertRaises(SystemExit): P.pack_fact2(root / 'bad.tgz', hw1, f2)
            self.assertEqual(out.stat().st_mode & 0o777, 0o600)
            with tarfile.open(out) as archive:
                self.assertTrue(archive.getmember('linked.py').isfile())
                self.assertEqual(archive.extractfile('linked.py').read(), b'synthetic')
                self.assertEqual(len(archive.extractfile('sealed/questions.jsonl').readlines()), 206)
                self.assertEqual(len(archive.extractfile('sealed/mvp8_questions.jsonl').readlines()), 200)


class HostHelpers(unittest.TestCase):
    def test_render_keeps_clarify_and_uses_request_passage_order(self):
        c = chunk('manual', 'Synthetic 16 registers')
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp); (work / 'llm').mkdir(); qfile = work / 'q.jsonl'
            F.emit(qfile, [{'id': 'a', 'question': 'Synthetic'}, {'id': 'b', 'question': 'Synthetic'}])
            key = F.MODEL + '|a|k10'
            F.emit(work / 'requests.jsonl', [{'key': key, 'chunk_ids': [c['chunk_id']], 'topk_ids': ['raw']}])
            F.emit(work / 'llm' / (F.MODEL + '.jsonl'), [{'key': key, 'text': 'synthetic'}])
            def answer(q, result, passages):
                if q['id'] == 'a':
                    self.assertEqual(passages, [c]); self.assertEqual(result['text'], 'synthetic')
                else:
                    self.assertIsNone(passages); self.assertIsNone(result)
                return {'status': 'answer' if result else 'clarify', 'reply': 'Synthetic'}
            with patch.object(M.retrieve, 'load_chunks', return_value=[c]), patch.object(M, 'answer', side_effect=answer), \
                    contextlib.redirect_stdout(io.StringIO()):
                F.render(qfile, work)
            result = F.rows(work / 'answers.jsonl')
            self.assertEqual([r['status'] for r in result], ['answer', 'clarify'])
            self.assertEqual(result[0]['topk_ids'], ['raw'])
            # Missing model outputs must fail, never masquerade as an abstain.
            (work / 'llm' / (F.MODEL + '.jsonl')).write_text('')
            with self.assertRaises(ValueError): F.render(qfile, work)

    def test_comparison_uses_raw_topk_without_twins(self):
        a = [{'id': 'a', 'topk_ids': ['x', 'y'], 'chunk_ids': ['L1', 'x+sibling', 'y', 'twin']},
             {'id': 'b', 'topk_ids': []}]
        b = [{'id': 'a', 'chunk_ids': ['L1', 'y', 'x+sibling']}, {'id': 'b', 'chunk_ids': None}]
        self.assertEqual(F.compare(a, b), dict(common=2, routed_both=1, same_set=1, same_order=0))

    def test_live_is_sequential_explicit_general_no_retry_or_resume(self):
        calls = []
        class Response(io.BytesIO):
            pass
        def urlopen(request, timeout):
            calls.append(json.loads(request.data))
            return Response(b'{"status":"answer","reply":"Synthetic","topk_ids":["a"]}')
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp); qfile = work / 'questions.jsonl'
            F.emit(qfile, [{'id': str(i), 'question': 'Synthetic'} for i in range(3)])
            with patch('urllib.request.urlopen', side_effect=urlopen), contextlib.redirect_stdout(io.StringIO()):
                F.live(qfile, work, 8800, float('inf'))
                with self.assertRaises(FileExistsError): F.live(qfile, work, 8800, float('inf'))
            self.assertEqual(len(calls), 3)
            self.assertTrue(all(c == {'question': 'Synthetic', 'mode': 'general'} for c in calls))
            self.assertEqual([r['id'] for r in F.rows(work / 'answers.jsonl')], ['0', '1', '2'])

    def test_live_deadline_preserves_partial_first_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp); qfile = work / 'q.jsonl'
            F.emit(qfile, [{'id': 'a', 'question': 'Synthetic'}])
            with patch('urllib.request.urlopen') as request:
                with self.assertRaises(TimeoutError): F.live(qfile, work, 8800, 0)
                request.assert_not_called()
            self.assertTrue((work / 'answers.jsonl').exists())

    def test_live_records_errors_once_and_continues_with_counts_only_stdout(self):
        failures = [urllib.error.HTTPError('private-url', 500, 'private-body', {}, None),
                    io.BytesIO(b'{"status":"bad","reply":"private-body"}'),
                    TimeoutError('private-body'),
                    urllib.error.URLError('private-body'),
                    io.BytesIO(b'not json'), io.BytesIO(b'[]')]
        success = io.BytesIO(b'{"status":"answer","topk_ids":["raw"]}')
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp); qfile = work / 'q.jsonl'
            F.emit(qfile, [{'id': str(i), 'question': 'private-question'} for i in range(7)])
            stdout = io.StringIO()
            with patch('urllib.request.urlopen', side_effect=failures + [success]) as request, \
                    contextlib.redirect_stdout(stdout):
                F.live(qfile, work, 8801, float('inf'))
            self.assertEqual(request.call_count, 7)  # Exactly one attempt per question.
            result = F.rows(work / 'answers.jsonl')
            self.assertEqual([r['id'] for r in result], [str(i) for i in range(7)])
            self.assertEqual([r['error_class'] for r in result[:-1]],
                             ['HTTPError', 'ValueError', 'TimeoutError', 'URLError', 'JSONDecodeError', 'ValueError'])
            self.assertTrue(all(set(r) == {'id', 'status', 'error_class'} and r['status'] == 'error'
                                for r in result[:-1]))
            self.assertEqual(result[-1]['status'], 'answer')
            self.assertEqual(json.loads(stdout.getvalue().removeprefix('fact2 live ')),
                             {'n': 7, 'statuses': {'error': 6, 'answer': 1}})
            self.assertNotIn('private', (work / 'answers.jsonl').read_text() + stdout.getvalue())

    def test_serve_delegates_real_handler_and_engine_and_records_raw_hits(self):
        calls = []
        class Engine:
            def __init__(self, device):
                self.ix = types.SimpleNamespace(search=lambda q, k: [(1, {'chunk_id': 'raw'})])
            def ask(self, question, mode=None):
                calls.append((question, mode)); self.ix.search(question, 10)
                return {'status': 'answer'}
        def server(host, port, engine):
            def run():
                self.assertEqual(engine.ask('Synthetic', mode='general')['topk_ids'], ['raw'])
                with self.assertRaises(ValueError): engine.ask('Synthetic', mode='think')
            return types.SimpleNamespace(serve_forever=run)
        module = types.SimpleNamespace(DemoEngine=Engine, create_server=server)
        with patch.dict(sys.modules, {'demo.server': module}), patch.dict(os.environ), \
                contextlib.redirect_stdout(io.StringIO()):
            os.environ.pop('DEXRAG_REASON', None)
            F.serve(8800)
        self.assertEqual(calls, [('Synthetic', 'general')])

    def test_preflight_rejects_demo_tree_links_and_demo_port(self):
        for root in (Path('/home/ubuntu/rag'), Path('/home/ubuntu/rag/c1'), Path('/home/ubuntu')):
            with self.subTest(root=root), self.assertRaises(SystemExit):
                F.preflight(root, 8801, 8001)
        with tempfile.TemporaryDirectory() as temp, patch('socket.socket') as socket:
            root = Path(temp)
            F.preflight(root, 8801, 8001)
            self.assertEqual(socket.call_count, 2)
            for ports in ((8800, 8001), (8801, 8801), (8801, 8800), (0, 8001)):
                with self.subTest(ports=ports), self.assertRaises(SystemExit): F.preflight(root, *ports)
            socket.return_value.__enter__.return_value.bind.side_effect = OSError('occupied')
            with self.assertRaises(SystemExit): F.preflight(root, 8801, 8001)
            (root / 'index_mvp3').symlink_to('/home/ubuntu/rag/index_mvp3')
            with self.assertRaises(SystemExit): F.preflight(root, 8801, 8001)

    def test_summary_preserves_completed_stages_and_marks_partial_live(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); work = root / 'work'; work.mkdir()
            (root / 'baseline').mkdir()
            answer = {'id': 'synthetic', 'status': 'answer', 'topk_ids': ['raw']}
            F.emit(root / 'baseline/dev_hw1_int4_answers.jsonl', [answer])
            for name in F.STAGES:
                (work / name).mkdir(parents=True)
                F.emit(work / name / 'answers.jsonl', [answer])
            with (work / 'twin0/live/answers.jsonl').open('a') as f:
                f.write(json.dumps({'id': 'failed', 'status': 'error', 'error_class': 'HTTPError'}) + '\n')
            for name in F.STAGES[:3]: (work / name / 'COMPLETE').touch()
            previous = Path.cwd()
            try:
                os.chdir(root)
                with contextlib.redirect_stdout(io.StringIO()): F.summary(work)
                result = json.loads((work / 'summary.json').read_text())
                self.assertEqual(result['stages']['twin0/f2']['state'], 'complete')
                self.assertEqual(result['stages']['twin0/live']['state'], 'incomplete')
                self.assertEqual(result['stages']['twin0/live']['statuses'], {'answer': 1, 'error': 1})
                self.assertNotIn('F2_live_vs_batch_top10', result)
                for name in F.STAGES: (work / name / 'COMPLETE').touch()
                with contextlib.redirect_stdout(io.StringIO()): F.summary(work)
                result = json.loads((work / 'summary.json').read_text())
                self.assertTrue(all(x['state'] == 'complete' for x in result['stages'].values()))
                self.assertEqual(result['F2_live_vs_batch_top10']['same_set'], 1)
                self.assertEqual(result['stages']['twin0/live']['statuses']['error'], 1)
                self.assertEqual(result['twin1_dev_vs_hw1_top10']['same_order'], 1)
                self.assertEqual((result['tier'], result['max_model_len']), (40, 24576))
                self.assertEqual(result['official_F2'], 'twin0/f2')
            finally:
                os.chdir(previous)

    def shell_fixture(self, root):
        script = (M.ROOT / 'gpu_fact2.sh').read_text()
        # Only the synthetic copy changes dependency paths. Production always uses
        # absolute /home/ubuntu/rag venvs and the job's own code from its cwd.
        script = script.replace('/home/ubuntu/rag/.venv-', str(root / '.venv-'))
        (root / 'gpu_fact2.sh').write_text(script)
        for name in ('eval/mvp3_dev.jsonl', 'sealed/questions.jsonl', 'sealed/mvp8_questions.jsonl'):
            p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('{}\n')
        stub = '#!' + sys.executable + '\n' + '''import json, os, signal, sys
from pathlib import Path
args = sys.argv
if Path(args[0]).name == 'systemctl':
 print(os.environ.get('STUB_DEMO_STATE', 'inactive'))
 sys.exit(3)
with open('calls.jsonl', 'a') as f:
 f.write(json.dumps({'args': args, 'twin': os.environ.get('DEXRAG_TWIN'), 'reason': os.environ.get('DEXRAG_REASON'), 'device': os.environ.get('DEXRAG_DEVICE'), 'qfile': os.environ.get('DEXRAG_QFILE')}) + '\\n')
for command in ('embed.py', 'mvp3_gpu.py', 'llm1_host.py'):
 if command in args:
  print('PRIVATE_DIAGNOSTIC:' + command + ':stdout')
  print('PRIVATE_DIAGNOSTIC:' + command + ':stderr', file=sys.stderr)
if os.environ.get('STUB_FAIL_STAGE') and 'prepare' in args:
 if args[args.index('--work') + 1].endswith(os.environ['STUB_FAIL_STAGE']): sys.exit(9)
if 'serve' in args:
 if os.environ.get('STUB_FAIL_LIVE') == 'startup' and 'fact2_gpu.py' in args: sys.exit(9)
 def stop(sig, frame):
  with open('stopped.jsonl', 'a') as f: f.write(json.dumps({'twin': os.environ.get('DEXRAG_TWIN')}) + '\\n')
  sys.exit(0)
 signal.signal(signal.SIGTERM, stop)
 signal.pause()
elif os.environ.get('STUB_FAIL_LIVE') == 'startup' and any(a.endswith('/questions') for a in args):
 sys.exit(9)
elif len(args) > 1 and args[1] == '-' and len(args) == 2:
 text = sys.stdin.read()
 if 'tier_util' in text: print('repo revision 0.5')
 else: sys.exit(9)
elif 'render' in args or 'live' in args:
 part = Path(args[args.index('--work')+1])
 (part / 'answers.jsonl').write_text('{}\\n')
 if 'live' in args and os.environ.get('STUB_FAIL_LIVE') == 'client': sys.exit(9)
 if 'live' in args and os.environ.get('STUB_HANG_LIVE'): signal.pause()
elif 'summary' in args:
 work = Path(args[args.index('--work')+1])
 done = [p.relative_to(work).as_posix() for p in work.glob('twin*/*/COMPLETE')]
 with open('summaries.jsonl', 'a') as f: f.write(json.dumps(sorted(done)) + '\\n')
'''
        for name in ('.venv-llm/bin/python', '.venv-gpu/bin/python', '.venv-llm/bin/vllm', 'bin/systemctl', 'bin/python3'):
            p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(stub); p.chmod(0o555)
        return dict(os.environ, FACT2_DEADLINE_CHILD='1', DEXRAG_REASON='1',
                    PATH=str(root / 'bin') + ':' + os.environ['PATH'])

    def test_script_seven_stages_and_40gb_on_cpu_stubs(self):
        """No real systemctl, CUDA, model, setup command or HTTP is executed."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); env = self.shell_fixture(root)
            result = subprocess.run(['bash', 'gpu_fact2.sh', '2099-01-01T00:00+08:00'], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            calls = F.rows(root / 'calls.jsonl')
            stages = [r for r in calls if 'prepare' in r['args'] or 'live' in r['args']]
            self.assertEqual([(r['twin'], Path(r['args'][r['args'].index('--work')+1]).name) for r in stages],
                             [('0', 'dev'), ('0', 'hw1'), ('0', 'f2'), ('0', 'live'),
                              ('1', 'dev'), ('1', 'hw1'), ('1', 'f2')])
            self.assertTrue(all(r['reason'] is None and r['device'] == 'cuda' for r in calls if 'preflight' not in r['args']))
            generations = [r for r in calls if 'llm1_host.py' in r['args']]
            self.assertEqual(len(generations), 6)
            self.assertTrue(all(r['args'][r['args'].index('--tier')+1] == '40' and
                                r['args'][r['args'].index('--max-len')+1] == '24576' for r in generations))
            live = next(r for r in calls if 'live' in r['args'])
            self.assertIsNone(live['qfile'])
            self.assertEqual(live['args'][live['args'].index('--port')+1], '8801')
            self.assertEqual(len(F.rows(root / 'stopped.jsonl')), 2)
            snapshots = F.rows(root / 'summaries.jsonl')
            self.assertEqual([len(x) for x in snapshots], list(range(1, 8)))
            self.assertEqual(set(snapshots[-1]), {n + '/COMPLETE' for n in F.STAGES})
            for name in F.STAGES:
                log = root / 'gpu_job/fact2_c1' / name / 'stderr.log'
                self.assertTrue(log.exists())
                if name.endswith('/live'): continue
                diagnostic = log.read_text()
                for command in ('embed.py', 'mvp3_gpu.py', 'llm1_host.py'):
                    for stream in ('stdout', 'stderr'):
                        self.assertIn('PRIVATE_DIAGNOSTIC:' + command + ':' + stream, diagnostic)
                self.assertEqual(diagnostic.count('embed.py:stdout'), 2)  # Both embedding lanes append.
            self.assertNotIn('PRIVATE_DIAGNOSTIC', result.stdout + result.stderr +
                             (root / 'gpu_job/fact2_c1/fact2.log').read_text())
            again = subprocess.run(['bash', 'gpu_fact2.sh', '2099-01-01T00:00+08:00'], cwd=root, env=env,
                                   capture_output=True, text=True, timeout=5)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual(len([r for r in F.rows(root / 'calls.jsonl') if 'prepare' in r['args']]), 6)

    def test_script_live_failure_cleans_up_and_runs_all_twin1_stages(self):
        for failure in ('startup', 'client'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temp:
                root = Path(temp); env = self.shell_fixture(root)
                result = subprocess.run(['bash', 'gpu_fact2.sh', '2099-01-01T00:00+08:00'], cwd=root,
                                        env=dict(env, STUB_FAIL_LIVE=failure),
                                        capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                work = root / 'gpu_job/fact2_c1'
                self.assertFalse((work / 'twin0/live/COMPLETE').exists())
                self.assertTrue(all((work / name / 'COMPLETE').exists()
                                    for name in F.STAGES if name != 'twin0/live'))
                self.assertIn('continuing twin1', result.stdout)
                self.assertEqual(len(F.rows(root / 'summaries.jsonl')[-1]), 6)
                self.assertEqual(len(F.rows(root / 'stopped.jsonl')), 1 if failure == 'startup' else 2)

    def test_script_refuses_active_demo_and_preserves_partial_run(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); env = self.shell_fixture(root)
            for state in ('active', 'activating', ''):
                result = subprocess.run(['bash', 'gpu_fact2.sh', '2099-01-01T00:00+08:00'], cwd=root,
                                        env=dict(env, STUB_DEMO_STATE=state), capture_output=True, text=True, timeout=5)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('sudo systemctl stop dexmart-demo', result.stdout)
                self.assertFalse((root / 'gpu_job').exists())
            result = subprocess.run(['bash', 'gpu_fact2.sh', '2099-01-01T00:00+08:00'], cwd=root,
                                    env=dict(env, STUB_FAIL_STAGE='twin1/hw1'), capture_output=True, text=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(len(F.rows(root / 'summaries.jsonl')[-1]), 5)
            for name in F.STAGES[:5]: self.assertTrue((root / 'gpu_job/fact2_c1' / name / 'answers.jsonl').exists())
            self.assertFalse((root / 'gpu_job/fact2_c1/twin1/hw1/COMPLETE').exists())

    def test_script_deadline_stops_live_and_keeps_official_batch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); env = self.shell_fixture(root)
            env.pop('FACT2_DEADLINE_CHILD')  # Exercise the real process-group timeout.
            env['STUB_HANG_LIVE'] = '1'
            deadline = (F.datetime.datetime.now(F.datetime.timezone.utc) + F.datetime.timedelta(seconds=4)).isoformat()
            result = subprocess.run(['bash', 'gpu_fact2.sh', deadline], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=12)
            self.assertEqual(result.returncode, 124, result.stdout + result.stderr)
            work = root / 'gpu_job/fact2_c1'
            self.assertTrue((work / 'twin0/f2/COMPLETE').exists())
            self.assertTrue((work / 'twin0/live/answers.jsonl').exists())
            self.assertFalse((work / 'twin0/live/COMPLETE').exists())
            self.assertFalse((work / 'twin1').exists())
            self.assertEqual(len(F.rows(root / 'stopped.jsonl')), 2)
            self.assertEqual(len(F.rows(root / 'summaries.jsonl')[-1]), 3)


if __name__ == '__main__': unittest.main()

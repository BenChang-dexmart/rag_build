"""Fact-3 regressions: synthetic evidence and public dev data only."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ['DEXRAG_MVP'] = '3'
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mvp4 as M


class Evidence(unittest.TestCase):
    def setUp(self):
        self.sources = {}
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(M, 'src_lines', side_effect=lambda doc: self.sources[doc]))
        self.stack.enter_context(patch.object(M, 'pages_of', side_effect=self.pages))
        self.stack.enter_context(patch.object(M, 'titles', side_effect=lambda: {d: d for d in self.sources}))
        self.stack.enter_context(patch.object(M, 'rulings', return_value=[]))
        M.table_rows.cache_clear()
        self.addCleanup(M.table_rows.cache_clear)

    def source(self, text, doc='manual'):
        page, lines = 1, []
        for raw in text.splitlines():
            import re
            if match := re.match(r'<!-- page (\d+) -->', raw): page = int(match[1])
            lines.append((page, M.mvp_index.ws(raw), raw))
        self.sources[doc] = lines
        M.table_rows.cache_clear()
        return {'doc_id': doc, 'text': text, 'pages': [1, page], 'chunk_id': doc, 'title': doc}

    def pages(self, doc):
        out = {}
        for p, norm, _ in self.sources[doc]: out[p] = out.get(p, '') + ' ' + norm
        return out

    def check(self, text, quote, chunk, question='', extra=()):
        cl = {'text': text, 'quote': quote, 'passage': 1}
        return M.check(cl, [chunk, *extra], question), cl

    def test_identifier_digits_are_not_numbers(self):
        for word in ('X5', 'CN3', 'K045CQ', 'FC03h', 'X123', 'C3.5'):
            with self.subTest(word=word):
                self.assertEqual(M.NUM_RX.findall(word), [])
                self.assertEqual(M.num_tokens(word), set())
        self.assertEqual(M.NUM_RX.findall('DC24V'), ['24'])
        self.assertEqual(M.num_tokens('DC24V'), {'24V'})
        self.assertEqual(M.num_tokens('48 V 15% 24VDC'), {'48V', '15%', '24VDC'})
        self.assertEqual(M.num_tokens('.5 V'), {'.5V'})
        c = self.source('Power 1 V.')
        self.assertIsInstance(self.check('Use .5 V.', 'Power 1 V.', c)[0], str)

    def test_hex_and_equal_hex_fallback_remain(self):
        c = self.source('Value 80h')
        self.assertEqual(self.check('Value 00000080h', 'Value 80h', c)[0], ('manual', 1, 1))
        self.assertEqual(M.NUM_RX.findall('6040h 03h'), ['6040h', '03h'])
        c = self.source('Value 0x80')
        self.assertEqual(self.check('Value 0x00000080', 'Value 0x80', c)[0], ('manual', 1, 1))
        self.assertIsInstance(self.check('Value 0x90', 'Value 0x80', c)[0], str)
        self.assertIsInstance(self.check('Value 0x80 and decimal 90', 'Value 0x80', c)[0], str)

    def test_dc24v_still_requires_numeric_support(self):
        c = self.source('Power 48 V.')
        self.assertTrue(self.check('Use DC24V.', 'Power 48 V.', c)[0].startswith('numbers'))
        c = self.source('Power 24V.')
        self.assertEqual(self.check('Use DC24V.', 'Power 24V.', c)[0], ('manual', 1, 1))

    def test_missing_source_keeps_ph6_neighbouring_line_behaviour(self):
        c = self.source('| Alpha | safe |\n| Beta | 31 V |')
        with patch.object(M, 'src_lines', side_effect=FileNotFoundError), \
                patch.object(M, 'cite_of', return_value=('manual', 1, 1)):
            self.assertEqual(M.table_rows('manual'), [])
            result, cl = self.check('Use 31 V.', 'Alpha safe', c)
        self.assertEqual(result, ('manual', 1, 1))
        self.assertIn('31 V', cl['quote_extra'])

    def test_same_table_other_row_cannot_supply_number(self):
        c = self.source('| Port | Power |\n|---|---|\n| Alpha | safe |\n| Beta | 31 V |')
        result, cl = self.check('Use 31 V.', 'Alpha safe', c)
        self.assertTrue(result.startswith('numbers not in quote'))
        self.assertNotIn('quote_extra', cl)

    def test_same_table_across_chunks_cannot_supply_number(self):
        c = self.source('| Port | Power |\n|---|---|\n| Alpha | safe |\n| Beta | 31 V |')
        small = c | {'text': '| Alpha | safe |'}
        other = c | {'text': '| Beta | 31 V |'}
        self.assertIsInstance(self.check('Use 31 V.', 'Alpha safe', small, extra=[other])[0], str)

    def test_page_break_repeated_header_continues_table(self):
        c = self.source('| Port | Power |\n|---|---|\n| Alpha | safe |\n\n<!-- page 2 -->\n| Port | Power |\n|---|---|\n| Beta | 31 V |')
        self.assertEqual(len({r[2] for r in M.table_rows('manual')}), 1)
        self.assertIsInstance(self.check('Use 31 V.', 'Alpha safe', c)[0], str)

    def test_same_logical_row_across_pages_is_allowed(self):
        c = self.source('| Port | Mode | Power |\n|---|---|---|\n| Alpha | safe | |\n\n<!-- page 2 -->\n| Port | Mode | Power |\n|---|---|---|\n| Alpha | | 31 V |')
        result, cl = self.check('Use 31 V.', 'Alpha safe', c)
        self.assertEqual(result, ('manual', 1, 2))
        self.assertIn('31 V', cl['quote_extra'])

    def test_different_tables_and_header_rows_stay_allowed(self):
        for sep in ('\n\n', '\n\n## Wiring\n\n'):
            c = self.source('| Alpha | safe |' + sep + '| Beta | 31 V |')
            self.assertEqual(self.check('Use 31 V.', 'Alpha safe', c)[0], ('manual', 1, 1))
        c = self.source('| Port | 31 V |\n|---|---|\n| Alpha | safe |')
        self.assertEqual(self.check('Use 31 V.', 'Alpha safe', c)[0], ('manual', 1, 1))

    def test_prose_quote_can_borrow_other_table_number(self):
        c = self.source('This is safe.\n\n| Wire | 31 V |')
        self.assertEqual(self.check('Use 31 V.', 'This is safe.', c)[0], ('manual', 1, 1))

    def test_x5_does_not_need_other_row_voltage(self):
        c = self.source('| Pin | Power |\n|---|---|\n| X4 | 5VDC |\n| X5 | 24VDC |')
        result, cl = self.check('X5 uses 24VDC.', '24VDC', c)
        self.assertEqual(result, ('manual', 1, 1))
        self.assertNotIn('quote_extra', cl)
        self.assertTrue(self.check('Use 5VDC.', 'X5 24VDC', c)[0].startswith('numbers'))

    def pair(self, pair='dev-com', flagged='', copied=False):
        tag = '[中英版不一致：zh p1 = 32 registers；en p1 = 16 registers]'
        zh = self.source('| Limit | 32 registers ' + tag + ' |', pair + '-zh')
        en = self.source('| Limit | 16 registers ' + tag + flagged + ' |', pair + '-en')
        return [zh, en], [{'text': 'Limit 32 registers.', 'quote': '32 registers' + (tag if copied else ''), 'passage': 1},
                          {'text': 'Limit 16 registers.', 'quote': '16 registers', 'passage': 2}]

    def response(self, chunks, claims):
        return M.answer({'question': 'What is the limit?'}, {'text': json.dumps({'status': 'answer', 'claims': claims})}, chunks)

    def test_revision_removes_only_old_and_keeps_winner_text_with_notice(self):
        chunks, claims = self.pair()
        r = self.response(chunks, claims)
        self.assertEqual([c['text'] for c in r['claims']], [claims[1]['text']])
        self.assertEqual(r['claims'][0]['cite'][0], 'dev-com-en')
        self.assertEqual(len(r['dropped']), 1)
        self.assertIn('the Chinese edition gives', r['reply'])
        self.assertIn('32 registers', r['reply'])

    def test_revision_notice_deduplicates_value_across_wording_and_layout(self):
        chunks, claims = self.pair()
        more = self.source('| Limit | 32 consecutive registers [中英版不一致：zh p1 = 32 consecutive (16 x 32 bits)；en p1 = 16 registers] |', 'dev-com-zh')
        chunks[0] = more | {'text': chunks[0]['text'] + '\n' + more['text']}
        # Both source rows are present in the canonical source too.
        self.source(chunks[0]['text'], 'dev-com-zh')
        claims.append({'text': 'Limit 32 consecutive registers.', 'quote': '32 consecutive registers', 'passage': 1})
        result = self.response(chunks, claims)
        for layout in ('concise', 'detailed'):
            reply = M.render('en', result['claims'], layout)
            self.assertEqual(reply.count('the Chinese edition gives'), 1, reply)
        historical = copy.deepcopy(result['claims'])
        for claim in historical:
            claim['revision_notices'] = [n['text'] for n in claim.get('revision_notices', [])]
        self.assertEqual(M.render('en', historical).count('the Chinese edition gives'), 1)

    def test_old_only_notices_deduplicate_but_keep_distinct_values_and_pairs(self):
        chunks, claims = self.pair()
        extra = self.source('| Limit | 32 consecutive registers [中英版不一致：zh p1 = 32 consecutive (16 x 32 bits)；en p1 = 16 registers] |', 'dev-com-zh')
        self.source(chunks[0]['text'] + '\n' + extra['text'], 'dev-com-zh')
        old = claims[0] | {'cite': ['dev-com-zh', 1, 1]}
        repeated = {'text': 'Limit 32 consecutive registers.', 'quote': '32 consecutive registers', 'cite': ['dev-com-zh', 1, 1]}
        other_chunks, other_claims = self.pair(pair='dev-um')
        other = other_claims[0] | {'cite': ['dev-um-zh', 1, 1]}
        self.source(self.sources['dev-com-zh'][0][2] + '\n' + extra['text'] +
                    '\n| Capacity | 64 registers [中英版不一致：zh p1 = 64 registers；en p1 = 16 registers] |', 'dev-com-zh')
        distinct = {'text': 'Capacity 64 registers.', 'quote': '64 registers', 'cite': ['dev-com-zh', 1, 1]}
        for layout in ('concise', 'detailed'):
            for language in ('en', 'zh'):
                reply = M.render(language, [old, repeated, distinct, other], layout)
                marker = 'do not say which one applies' if language == 'en' else '手冊沒有說明以哪一版為準'
                self.assertEqual(reply.count(marker), 3, reply)

    def test_only_old_side_is_kept_with_existing_notice(self):
        chunks, claims = self.pair()
        r = self.response(chunks, claims[:1])
        self.assertEqual(len(r['claims']), 1)
        self.assertEqual(r['dropped'], [])
        self.assertIn('do not say which one applies', r['reply'])

    def test_copied_bilingual_note_does_not_bypass_revision_rule(self):
        chunks, claims = self.pair(copied=True)
        self.assertEqual(len(self.response(chunks, claims)['claims']), 1)
        older = claims[0] | {'cite': ['dev-com-zh', 1, 1]}
        self.assertTrue(any('do not say which one applies' in n for n in M.notes('en', older)))

    def test_flagged_newer_and_same_edition_pairs_keep_both(self):
        for pair, flagged in (('dev-com', '[手冊疑似錯誤：16 registers]'), ('dev-com', '[待確認：16 registers]'), ('bvp-ss', '')):
            chunks, claims = self.pair(pair=pair, flagged=flagged)
            self.assertEqual(len(self.response(chunks, claims)['claims']), 2)

    def test_other_quantity_newer_claim_does_not_remove_older(self):
        chunks, claims = self.pair()
        chunks[1] = self.source('Speed 5 rpm.', 'dev-com-en')
        claims[1].update(text='Speed 5 rpm.', quote='Speed 5 rpm.')
        self.assertEqual(len(self.response(chunks, claims)['claims']), 2)

    def test_different_document_kinds_are_not_pairs(self):
        chunks, claims = self.pair()
        chunks[1] = self.source(chunks[1]['text'], 'dev-um-en')
        self.assertEqual(len(self.response(chunks, claims)['claims']), 2)

    def test_decision26_ruling_excludes_revision_filter(self):
        chunks, claims = self.pair()
        old = claims[0] | {'cite': ['dev-com-zh', 1, 1]}
        with patch.object(M, 'ruling', return_value={'state': 'VERIFIED_DOCUMENT_FACT'}):
            self.assertEqual(M.revision_pairs(old), [])

    def test_full_recheck_applies_losses_and_equal_count_swap(self):
        c = self.source('Good 31 V.')
        good = {'text': 'Use 31 V.', 'quote': 'Good 31 V.', 'passage': 1}
        bad = {'text': 'Use 99 V.', 'quote': 'Good 31 V.', 'passage': 1, 'cite': ['stale', 9, 9], 'quote_extra': '99 V', 'revision_notices': ['stale']}
        rows = [{'id': 'a', 'status': 'answer', 'reply': 'old-a', 'claims': [bad], 'dropped': [], 'chunk_ids': ['manual']},
                {'id': 'b', 'status': 'answer', 'reply': 'old-b', 'claims': [bad], 'dropped': [good], 'chunk_ids': ['manual']},
                {'id': 'c', 'status': 'clarify', 'reply': M.CLARIFY['en'], 'claims': [], 'dropped': [], 'chunk_ids': None},
                {'id': 'd', 'status': 'abstain', 'reply': M.ABSTAIN['en'], 'claims': [], 'dropped': [], 'chunk_ids': ['manual'], 'parse_failed': True}]
        with tempfile.TemporaryDirectory() as temp, patch.object(M.retrieve, 'load_chunks', return_value=[c]):
            root = Path(temp); src, dst, qfile = (root / n for n in ('in.jsonl', 'out.jsonl', 'q.jsonl'))
            src.write_text(''.join(json.dumps(r) + '\n' for r in rows))
            qfile.write_text(''.join(json.dumps({'id': r['id'], 'question': 'What is it?'}) + '\n' for r in rows))
            output = io.StringIO()
            with contextlib.redirect_stdout(output): M.recheck(src, dst, qfile, full=True)
            got = M.questions(dst)
            self.assertEqual(got[0]['status'], 'abstain')
            self.assertEqual(got[1]['claims'][0]['text'], good['text'])
            self.assertEqual(got[2]['status'], 'clarify')
            self.assertTrue(got[3]['parse_failed'])
            report = json.loads(output.getvalue())
            self.assertEqual(report['gained_ids'], ['b'])
            self.assertEqual(report['lost_ids'], ['a', 'b'])
            self.assertNotIn('quote_extra', got[0]['dropped'][0])
            self.assertNotIn('revision_notices', got[0]['dropped'][0])
            again = root / 'again.jsonl'
            with contextlib.redirect_stdout(io.StringIO()): M.recheck(dst, again, qfile, full=True)
            self.assertEqual(dst.read_bytes(), again.read_bytes())
            legacy = root / 'legacy.jsonl'
            with contextlib.redirect_stdout(io.StringIO()): M.recheck(src, legacy, qfile)
            self.assertEqual(M.questions(legacy), rows)


class PublicRegression(unittest.TestCase):
    def test_dev138_previous_row_is_forbidden_but_correct_row_supports_claim(self):
        rows = M.questions(M.ROOT / 'gpu_job/fact2_recheck/dev_hw1_int4_answers.jsonl')
        row = next(r for r in rows if r['id'] == 'mvp3-138')
        by = {c['chunk_id']: c for c in M.retrieve.load_chunks()}
        chunks = [M.passage(cid, by) for cid in row['chunk_ids']]
        stored = row['claims'][0]
        c = chunks[stored['passage'] - 1]
        self.assertTrue(M.same_table_borrow(c, M.mvp_index.ws(stored['quote']), stored['text'], c, stored['quote_extra']))
        cl = {k: v for k, v in stored.items() if k not in ('cite', 'reason', 'quote_extra')}
        self.assertIsInstance(M.check(cl, chunks), tuple)
        self.assertNotIn('quote_extra', cl)

    def test_operator_approved_cross_table_case(self):
        by = [c for c in M.retrieve.load_chunks() if c['doc_id'] == 'dev-um-zh' and c['pages'] in ([10, 10], [11, 11])]
        spec = next(c for c in by if '增加外部串聯2.4k電阻' in c['text'])
        wire = next(c for c in by if 'XH0+ | 24V' in c['text'])
        claim = {'text': 'XH0+ 連接外部 24V 時需串聯 2.4kΩ 電阻。', 'passage': 1, 'quote': '增加外部串聯2.4k電阻時可使用外部 15 至30 VDC 25mA 。'}
        self.assertEqual(M.check(claim, [spec, wire], 'XH0+'), ('dev-um-zh', 10, 11))

    def test_sealed_output_boundary_precedes_read(self):
        with patch.object(M, '_recheck') as inner:
            with self.assertRaises(SystemExit):
                M.recheck(Path('/data/example-sealed/in.jsonl'), Path('/tmp/out.jsonl'), Path('/tmp/q.jsonl'), True)
            inner.assert_not_called()

    def test_sealed_failure_never_prints_exception_content(self):
        with patch.object(M, '_recheck', side_effect=ValueError('PRIVATE_TEXT')), contextlib.redirect_stdout(io.StringIO()) as stream:
            with self.assertRaises(SystemExit) as caught:
                M.recheck(Path('/data/example-sealed/in.jsonl'), Path('/data/example-sealed/out.jsonl'), Path('/tmp/q.jsonl'), True)
        self.assertNotIn('PRIVATE_TEXT', str(caught.exception))
        self.assertEqual(stream.getvalue(), '')


if __name__ == '__main__': unittest.main()

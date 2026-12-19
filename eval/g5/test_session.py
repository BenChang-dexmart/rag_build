"""eval/g5/session.py on CPU: the drawn files, the environment check and the preflight lines."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as S


class TestSession(unittest.TestCase):
    def test_the_stored_files_are_the_draw(self):
        for name, rows in S.draw().items():
            self.assertEqual(S.jsonl(S.HERE/name), rows)
        ids = [x['id'] for name in ('preflight.jsonl', 'e2e.jsonl') for x in S.jsonl(S.HERE/name)]
        self.assertEqual((len(ids), len(set(ids))), (180, 180))

    def test_parity_finds_a_missing_a_wrong_and_an_extra_setting(self):
        self.assertEqual(len(S.parity({}, True)), 7)  # every switch the service sets
        from deploy.config import SERVICE_MODEL, T48
        import llm1_host
        env = {k: v for k, v in T48['env'].items() if v is not None}
        env |= {'DEMO_MODEL_NAME': SERVICE_MODEL, 'DEMO_LLM_MODEL': llm1_host.MODELS[SERVICE_MODEL]['repo']}
        self.assertEqual(S.parity(env), [])
        for bad in ({k: v for k, v in env.items() if k != 'DEXRAG_EVCTX'}, env | {'DEXRAG_TWIN': '1'}, env | {'DEXRAG_ONESERIES': '1'},
                    env | {'DEMO_MODEL_NAME': 'another-model'}):
            self.assertEqual(len(S.parity(bad)), 1)

    def rows(self, **hits):
        """One reply a question; the first hits[group] of a group are hand-offs (A, B) or answers (C)."""
        left = dict(A=27, B=1, C=4) | hits
        out = []
        for q in S.jsonl(S.HERE/'preflight.jsonl'):
            left[q['type']] -= 1
            hit = left[q['type']] >= 0
            handoff = {'status': 'abstain', 'handoff': {'class': ['dip']}}
            reply = {'status': 'answer' if hit else 'abstain'} if q['type'] == 'C' else handoff if hit else {'status': 'answer'}
            out.append(dict(id=q['id'], step='flow', reply=reply))
        return out

    def test_the_lines_at_their_limits(self):
        qs = S.jsonl(S.HERE/'preflight.jsonl')
        self.assertTrue(S.verdict(qs, self.rows())['passed'])
        for hits in (dict(A=26), dict(B=2), dict(C=3)):
            self.assertFalse(S.verdict(qs, self.rows(**hits))['passed'], hits)

    def test_a_hand_off_is_not_an_answer_of_c(self):
        qs = S.jsonl(S.HERE/'preflight.jsonl')
        ids = [q['id'] for q in qs if q['type'] == 'C']
        for other in ({'status': 'abstain', 'handoff': {'class': ['dip']}}, {'status': 'clarify'}):
            for answers in (0, 3):
                rows = self.rows(C=answers)
                for r in rows:
                    if r['id'] in ids[answers:]:
                        r['reply'] = other
                self.assertFalse(S.verdict(qs, rows)['lines']['C']['ok'])

    def test_a_question_without_a_reply_fails(self):
        qs, rows = S.jsonl(S.HERE/'preflight.jsonl'), self.rows()
        k = next(i for i, q in enumerate(qs) if q['type'] == 'B')
        rows[k] = dict(id=rows[k]['id'], step='flow', error='TimeoutError')
        self.assertFalse(S.verdict(qs, rows)['lines']['B']['ok'])
        self.assertFalse(S.verdict(qs, [])['passed'])


if __name__ == '__main__':
    unittest.main()

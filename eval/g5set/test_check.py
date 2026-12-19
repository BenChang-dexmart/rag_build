import copy
import unittest

from eval.g5set import check as C
from eval.g5set import draw as D
import mvp4


class CheckTest(unittest.TestCase):
    """One right lookup question built from a real table row; every damage must be named."""
    @classmethod
    def setUpClass(cls):
        for t in D.pools()['lookup']:
            rows = mvp4.row_tables(t['doc_id'])[t['table']]['rows']
            for i in rows:
                p,_,raw = mvp4.src_lines(t['doc_id'])[i]
                g = dict(doc_id=t['doc_id'],page=p,quote=raw)
                if len(raw)>40 and C.tables(g)=={(t['doc_id'],t['table'])}:
                    cls.slot = dict(slot='G5f-001',cat='lookup',lang='zh',source=t)
                    cls.row = dict(id='G5f-001',lang='zh',cat='lookup',answer_type='answer',question='這一列的設定值是多少呢測試',
                                   products=[],expected='x',gold=[g],source=t)
                    return

    def codes(self, dev=(), **change):
        return {c.split()[0] for _,c in C.check([copy.deepcopy(self.row)|change],[self.slot],dev,True)}

    def test_right(self):
        self.assertEqual(self.codes(),set())

    def test_damage(self):
        g = self.row['gold'][0]
        self.assertIn('NOT_VERBATIM',self.codes(gold=[g|dict(quote='這句話手冊沒有寫')]))
        self.assertIn('BAD_PAGE',self.codes(gold=[g|dict(page=9999)]))
        self.assertIn('NO_GOLD',self.codes(gold=[]))
        self.assertIn('LANG',self.codes(question='What is the value?'))
        self.assertIn('SLOT',self.codes(cat='prose'))
        self.assertIn('NEAR_DUPLICATE',self.codes(dev=[dict(id='d',question=self.row['question']+'?')]))
        self.assertIn('GOLD_NOT_IN_SOURCE_TABLE',self.codes(source=self.row['source']|dict(table=-1)))

    def test_hr(self):
        t = D.pools()['pdo'][0]
        i = mvp4.row_tables(t['doc_id'])[t['table']]['rows'][1]
        p,_,raw = mvp4.src_lines(t['doc_id'])[i]
        self.assertIn('HR_CLASS_UNWANTED',self.codes(gold=[dict(doc_id=t['doc_id'],page=p,quote=raw)]))

    def test_missing_slot(self):
        self.assertTrue(C.check([],[self.slot],[],True))


if __name__=='__main__':
    unittest.main()

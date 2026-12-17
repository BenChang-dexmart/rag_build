from eval.feas1.measure import rows, keep, absent, role

def sample():
    return list(rows(['# 版本', '### D 版', '|ID|名稱|值|','|---|---|---|','|A|a|1|','||b|2|']))

def test_fill():
    assert sample()[1]['v']==['A','b','2']

def test_title():
    assert all('D 版' in r['title'] and '版本' in r['title'] for r in sample())

def test_series():
    assert keep(['dev'],['dev']) and not keep(['dev'],['bvp'])
    assert keep([],['dev']) and keep(['dev'],[])

def test_absent():
    assert absent('預設值',sample())
    assert not absent('預設值',sample()+[{'h':['Default']}])

def test_literal():
    assert role('Default')=='預設'
    assert not role('Default note')


def test_condition():
    from eval.feas1.measure import compatible
    r = dict(title='參數 12-34 選擇 = 1', h=['Sub-Index'], v=['03h'])
    assert compatible('12-34=1 子索引 03h',r)
    assert not compatible('12-34=0',r)
    assert not compatible('子索引 01h',r)


def test_strict_value():
    from eval.feas1.measure import contains
    assert not contains('10', '0')
    assert not contains('0.1','0')
    assert contains('0 (停止)','0')


def test_no_key():
    from eval.feas1.measure import evaluate
    r=evaluate({'question':'出廠值','answer_value':'1'},[],[],True)
    assert r['label']=='無鍵' and not r['absent']


def test_preserve_note():
    from eval.feas1.measure import record
    r=sample()[0]
    r.update(doc='doc',series=['abc'],v=['A','a','Reserved for X'])
    assert '值=Reserved for X' in record(r)

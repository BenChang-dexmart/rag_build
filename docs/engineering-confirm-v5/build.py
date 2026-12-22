"""Manual errata (2026-12-22, v3 adds the 判讀 column): engineering questions and our own corrections. rows.json holds every reviewed item; each printed text is checked against the PDF before writing."""
import json, re, subprocess, sys, collections
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
H=Path(__file__).resolve().parent; PDF=Path('/data/Dexmart/rag/驅動器手冊2/驅動器手冊')
R=json.load(open(H/'rows.json')); cache={}; pages={}
def raw(f,p):
    if (f,p) not in cache: cache[f,p]=subprocess.run(['pdftotext','-layout','-f',str(p),'-l',str(p),str(PDF/f),'-'],capture_output=True,text=True).stdout
    return cache[f,p]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda k:raw(*k),{(q['file'],q['page']) for r in R.values() for q in r['places']+r['basis']}))
n=img=0; bad=[]
for i,r in R.items():
    for q in r['places']+r['basis']:
        if f'{q["file"]}' not in pages:
            assert (PDF/q['file']).exists(),q['file']; pages[q['file']]=int(re.search(r'Pages:\s+(\d+)',subprocess.run(['pdfinfo',str(PDF/q['file'])],capture_output=True,text=True).stdout)[1])
        if not 1<=q['page']<=pages[q['file']]: bad.append((i,q['file'],q['page'],'no such page')); continue
        if not q.get('check'): img+=1; continue
        n+=1; t=raw(q['file'],q['page'])
        if not (q.get('printed') or '').strip():  # quote the line the check finds
            q['printed']=next((l.strip() for l in re.sub(r'[ \t]+',' ',t).split('\n') if re.search(q['check'],l)),'')
        if not any(re.search(q['check'],x,re.M) for x in (re.sub(r'[ \t]+',' ',t),re.sub(r'\s+',' ',t),re.sub(r'(?m)^ | $','',re.sub(r'[ \t]+',' ',t)))): bad.append((i,q['file'],q['page'],q['check'][:80]))
print('text checks',n,'image only',img,'failed',len(bad)); [print('  ',b) for b in bad]
if bad and '--force' not in sys.argv: sys.exit(1)
ORDER={'高':0,'中':1,'低':2}
key=lambda r:(ORDER[r['importance']],r['series'],r['places'][0]['file'] if r['places'] else '',r['places'][0]['page'] if r['places'] else 0)
A=sorted((r for r in R.values() if r['type']=='A' and r['fix']),key=key); B=sorted((r for r in R.values() if not (r['type']=='A' and r['fix'])),key=key)
for k,L in (('A',A),('B',B)):
    for j,r in enumerate(L,1): r['no']=f'{k}{j:03d}'
def loc(qs,txt=True):
    d=collections.OrderedDict()
    for q in qs:
        k=(q['file'],(q.get('printed') or '').strip()); d.setdefault(k,[]) 
        if q['page'] not in d[k]: d[k].append(q['page'])
    return '\n'.join(f"{f[:-4]} 第 {'、'.join(map(str,sorted(p)))} 頁"+(f'：「{t}」' if t and txt else '') for (f,t),p in d.items())
thin=Side(style='thin',color='BFC5CD'); box=Border(thin,thin,thin,thin); FN='Microsoft JhengHei'
w=lambda s:sum(2 if ord(ch)>255 else 1 for ch in s)
def sheet(ws,title,note,head,widths,rows,imp=None,opts=None,optcol=None):
    ws['A1']=title; ws['A1'].font=Font(name=FN,size=14,bold=True); ws['A2']=note; ws['A2'].font=Font(name=FN,size=10,color='555555')
    for r in (1,2): ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=len(head)); ws.cell(r,1).alignment=Alignment(wrap_text=True,vertical='center')
    ws.row_dimensions[2].height=48
    for i,(h,wd) in enumerate(zip(head,widths),1):
        c=ws.cell(4,i,h); c.font=Font(name=FN,size=10,bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F2D3D'); c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True); c.border=box; ws.column_dimensions[c.column_letter].width=wd
    for j,row in enumerate(rows,5):
        for i,v in enumerate(row,1):
            if isinstance(v,str): v=ILLEGAL_CHARACTERS_RE.sub('',v)
            c=ws.cell(j,i); c.value=v; 
            if isinstance(v,str): c.data_type='s'
            c.font=Font(name=FN,size=10); c.border=box; c.alignment=Alignment(wrap_text=True,vertical='top')
        if imp is not None and row[imp]=='高': ws.cell(j,imp+1).fill=PatternFill('solid',fgColor='F8D7DA')
        ws.row_dimensions[j].height=min(405,15*max(sum(-(-w(l)//max(int(widths[i])-1,1)) or 1 for l in str(v or '').split('\n')) for i,v in enumerate(row))+6)
    if opts:
        dv=DataValidation(type='list',formula1='"'+','.join(opts)+'"',allow_blank=True); ws.add_data_validation(dv); L=ws.cell(4,optcol).column_letter; dv.add(f'{L}5:{L}{4+len(rows)}')
    ws.freeze_panes='D5'; ws.auto_filter.ref=f'A4:{ws.cell(4,len(head)).column_letter}{4+len(rows)}'
    ws.page_setup.orientation='landscape'; ws.page_setup.paperSize=8; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0; ws.sheet_properties.pageSetUpPr.fitToPage=True; ws.print_title_rows='4:4'
def basis(r): return r.get('basis_text') or loc(r['basis']) or '錯字'
def two(r): return '寫法一：'+r['v'][0]+'\n寫法二：'+r['v'][1] if r.get('v') else loc(r['places']+r['basis'])
def intro(wb,lines):
    ws=wb.active; ws.title='使用說明'; ws.column_dimensions['A'].width=120
    for j,l in enumerate(lines,1): c=ws.cell(j,1,l); c.font=Font(name=FN,size=14 if j==1 else 11,bold=j==1); c.alignment=Alignment(wrap_text=True,vertical='top'); ws.row_dimensions[j].height=24 if w(l)<110 else 40
def count(L): c=collections.Counter(r['importance'] for r in L); return f"高 {c['高']}、中 {c['中']}、低 {c['低']}"
D='2026-12-22'
JUDGE={'printed':'AI判讀：手冊他處有印','derived':'AI判讀：依規則或標準推得','image':'AI判讀：看頁面影像','typo':'AI判讀：錯字／亂碼','engineering':'請工程部填寫'}
for k,r in R.items():
    assert r.get('judge') in JUDGE,(k,r.get('judge'))
    assert (r['judge']=='engineering')==(not r['fix']),k
JC=collections.Counter(r['judge'] for r in R.values())
# One table: the correct content is filled in where the manuals prove it, blank where engineering must answer.
ALL=sorted(A+B,key=lambda r:({'engineering':0,'derived':1}.get(r['judge'],2),)+key(r))
for j,r in enumerate(ALL,1): r['no']=j
def blanks(ws,col,rows):
    for j,row in enumerate(rows,5):
        if not row[col]: ws.cell(j,col+1).fill=PatternFill('solid',fgColor='FFF2CC')
        if row[col+1]==JUDGE['derived']: ws.cell(j,col+2).fill=PatternFill('solid',fgColor='FCE4D6')
E_=[]
for r in ALL:
    d=collections.OrderedDict()
    for q in r['places']+([] if r['fix'] else r['basis']): d.setdefault((q['file'],q['page']),[]).append((q.get('printed') or '').strip())
    for (f,p),t in d.items(): E_.append((f[:-4],p,r['no'],r['importance'],r['item'],'\n'.join(dict.fromkeys(x for x in t if x)),r['fix'] or '',JUDGE[r['judge']]))
E_.sort(key=lambda x:(x[0],x[1],ORDER[x[3]]))
wb=Workbook(); intro(wb,[f'驅動器手冊勘誤表　{D}　v3','',
 f'共 {len(ALL)} 項：已填好正確內容 {len(A)} 項（{count(A)}）；留空請工程部填寫 {len(B)} 項（{count(B)}）。',
 '所有比對都是 AI（Claude 與 Codex）逐頁讀手冊 PDF 做的，沒有人工實機確認。「判讀」欄說明每一項正確內容是怎麼來的：',
 f'　AI判讀：手冊他處有印（{JC["printed"]} 項）——同本別頁、另一語言版或同系列規格書印有這個正確值。',
 f'　AI判讀：依規則或標準推得（{JC["derived"]} 項，橘色）——手冊沒有印這個值，由位址規則、同列算術、連續區段或公開標準（Modbus、CiA 301、CiA 402）推得。',
 f'　AI判讀：看頁面影像（{JC["image"]} 項）——關鍵依據只在頁面影像（圖、表格圖片）裡，文字層找不到。',
 f'　AI判讀：錯字／亂碼（{JC["typo"]} 項）——錯字、亂碼、漏譯、數字進位，本身自明。',
 f'　請工程部填寫（{JC["engineering"]} 項，黃色）——手冊自己互相矛盾，查不出哪個對，請工程部填寫。兩種寫法都對時，請寫明各自的條件。',
 '請工程部填寫留空項目，並優先抽查「依規則或標準推得」與「看頁面影像」兩類。',
 '','收錄標準：只列手冊本身能證明的錯誤——同產品手冊兩處印的不同、同一處自己不符、錯字、亂碼、漏譯。',
 '「勘誤表」：留空的排在最前面，其次是依規則或標準推得的，再依重要性排序。「依手冊排序」：同樣的項目，一本一本依頁碼排列。','頁碼是 PDF 頁碼，不是頁尾印的頁碼。'])
rows=[(r['no'],r['series'],r['importance'],r['item'],loc(r['places']) if r['fix'] else two(r),r['why'],r['fix'] or '',JUDGE[r['judge']],basis(r) if r['fix'] else '','') for r in ALL]
ws=wb.create_sheet('勘誤表'); sheet(ws,'勘誤表',f'共 {len(ALL)} 項。黃色空格請工程部填寫（{len(B)} 項）；「判讀」欄橘色為依規則或標準推得（{JC["derived"]} 項）。少數項目位置很多，格子顯示不完時請看「依手冊排序」。',['編號','系列','重要性','項目','手冊目前印的內容（檔名、頁碼）','錯在哪裡','正確內容','判讀','依據','備註'],[7,11,8,28,66,36,42,16,48,16],rows,2); blanks(ws,6,rows)
ws=wb.create_sheet('依手冊排序'); sheet(ws,'依手冊排序',f'共 {len(E_)} 個位置。可篩選單一手冊；同一編號出現在多個位置，每一處都要改。',['手冊','頁碼','編號','重要性','項目','目前印的內容','正確內容','判讀'],[36,7,8,8,34,64,64,16],E_,3); blanks(ws,6,E_)
o=H/f'驅動器手冊勘誤表-{D}-v3.xlsx'; wb.save(o)
print(o,'filled',len(A),count(A),'| blank',len(B),count(B),'| places',len(E_),'| judge',dict(JC))

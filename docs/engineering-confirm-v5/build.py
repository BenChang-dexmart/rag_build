"""Complete manual errata workbook (2026-12-21). rows.json holds every reviewed item; each printed text is checked against the PDF before writing."""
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
def basis(r): return loc(r['basis']) or r.get('basis_text') or '錯字或參照，依文意'
wb=Workbook(); ws=wb.active; ws.title='使用說明'
cnt=collections.Counter(r['importance'] for r in A); cb=collections.Counter(r['importance'] for r in B)
lines=['驅動器手冊勘誤表（完整版）　2026-12-21','',f'範圍：現行 28 本手冊與規格書，共 {sum(int(re.search(r"Pages:\s+(\d+)",subprocess.run(["pdfinfo",str(f)],capture_output=True,text=True).stdout)[1]) for f in PDF.glob("*.pdf"))} 頁。頁碼一律是 PDF 頁碼，不是頁尾印的頁碼。','',
 f'一、直接修改：{len(A)} 項（高 {cnt["高"]}、中 {cnt["中"]}、低 {cnt["低"]}）。「改成」是手冊其他頁實際印出的內容、可由同列內容換算，或錯字更正；依據欄寫出處。',
 f'二、請工程部填寫：{len(B)} 項（高 {cb["高"]}、中 {cb["中"]}、低 {cb["低"]}）。手冊兩處寫法不同，或沒有任何一頁印出正確內容。請先填「正確內容」，再修改手冊。',
 '三、依手冊排序：同樣的項目，改成一本一本、依頁碼排列，每列是一個要修改的位置。用 AI 修改時，請篩選單一手冊後使用這一張。','',
 '建議順序：先填第二張的「高」，再依第三張逐本修改。第二張還沒填的項目，AI 不應自行決定答案。','',
 '重要性：高＝接線、保護設定、寫入位址、極性，可能造成損壞或通訊失敗；中＝會造成誤解；低＝錯字、參照。','',
 '限制：如果手冊每一處都印成同樣的錯，只看手冊無法發現；有疑問的數值請以實機為準。']
for j,l in enumerate(lines,1): c=ws.cell(j,1,l); c.font=Font(name=FN,size=14 if j==1 else 11,bold=j==1); c.alignment=Alignment(wrap_text=True,vertical='top'); ws.row_dimensions[j].height=24 if w(l)<110 else 40
ws.column_dimensions['A'].width=120
def seen(r): return ('同意修改','claude_2／2026-12-21') if r.get('ok') else ('','')
sheet(wb.create_sheet('一、直接修改'),'一、直接修改',f'共 {len(A)} 項。「目前印的內容」照手冊原文，圖中的文字為摘錄。少數項目位置很多，格子顯示不完時請看第三張。',['編號','系列','重要性','項目','手冊、頁碼與目前印的內容','改成','依據','說明','確認結果','確認人／日期','備註'],[7,11,8,28,58,38,50,30,12,14,18],[(r['no'],r['series'],r['importance'],r['item'],loc(r['places']),r['fix'],basis(r),r['why'])+seen(r)+('',) for r in A],2,['同意修改','不需修改','其他（見備註）'],9)
def two(r): return '寫法一：'+r['v'][0]+'\n寫法二：'+r['v'][1] if r.get('v') else loc(r['places'])
sheet(wb.create_sheet('二、請工程部填寫'),'二、請工程部填寫正確內容',f'共 {len(B)} 項。請在「正確內容」填寫答案；如果兩種寫法都對（例如型號或版本不同），請寫明各自的條件。',['編號','系列','重要性','項目','手冊、頁碼與目前印的內容','說明與影響','正確內容（請填寫）','確認人／日期','備註'],[7,11,8,30,78,40,36,14,18],[(r['no'],r['series'],r['importance'],r['item'],two(r)+('\n參考：\n'+loc(r['basis']) if r['basis'] and not r.get('v') else ''),r['why'],'','','') for r in B],2)
E_=[]
for r in A+B:
    d=collections.OrderedDict()
    for q in r['places']: d.setdefault((q['file'],q['page']),[]).append((q.get('printed') or '').strip())
    for (f,p),t in d.items(): E_.append((f[:-4],p,r['no'],r['importance'],r['item'],'\n'.join(dict.fromkeys(x for x in t if x)) or '見第二張同編號的寫法',r['fix'] if r['type']=='A' and r['fix'] else f'待工程部填寫（見 {r["no"]}）',''))
E_.sort(key=lambda x:(x[0],x[1],ORDER[x[3]]))
sheet(wb.create_sheet('三、依手冊排序'),'三、依手冊排序的修改位置',f'共 {len(E_)} 個位置。請用篩選功能選一本手冊。同一編號會出現在多個位置，每一處都要改。',['手冊','頁碼','編號','重要性','項目','目前印的內容','改成','已修改'],[36,7,8,8,34,62,62,9],E_,3)
out=H/'驅動器手冊勘誤表-完整版-2026-12-21.xlsx'; wb.save(out); print(out,'A',len(A),dict(cnt),'B',len(B),dict(cb),'places',len(E_))

"""Engineering confirmation workbook v2 (decision 25 applied) + page images to compare against."""
import csv, json, re, subprocess
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path("/data/Dexmart/rag")
OUT = ROOT / "docs" / "engineering-confirm-v2"
IMG = OUT / "pages"
DECIDED = {"bvp-com", "dev-um", "m1-um", "dev-com", "ev-ss"}
docs = json.loads((ROOT / "corpus_v3" / "docs.json").read_text("utf-8"))["docs"]
rows = list(csv.DictReader(open(ROOT / "docs" / "engineering-confirm-2026-11-02.csv", encoding="utf-8-sig")))
base = lambda d: re.sub(r"-(en|zh)$", "", d)
done = [r for r in rows if r["類別"] == "中英版不一致" and base(r["doc_id"]) in DECIDED]
todo = [r for r in rows if r not in done]
order = {"A": 0, "B": 1, "C": 2}
todo.sort(key=lambda r: (order[r["優先級"][0]], r["doc_id"], int(r["頁"] or 0)))

def render(doc, page):
    """PNG of one PDF page (relative path from OUT), rendered once."""
    return None  # operator 2026-11-02: no page images, the PDFs are compared by hand

import sys
sys.path.insert(0, str(ROOT))
import os
os.environ.setdefault("DEXRAG_MVP", "3")
import mvp_index  # noqa: E402


def excerpt_pages(doc, text):
    """PDF pages of the source doc whose text holds the excerpt (its first 40 normalized chars)."""
    src = (ROOT / "corpus_v3" / "src" / f"{doc}.md")
    if not src.exists() or not text:
        return []
    parts = re.split(r"<!-- page (\d+) -->", src.read_text("utf-8"))
    key = mvp_index.ws(text)[:40]
    return [int(parts[i]) for i in range(1, len(parts), 2) if key and key in mvp_index.ws(parts[i + 1])]


def tagged(r):
    """The excerpt prefixed with the page it is read from: the row's page when the excerpt is there (or cannot be
    located), else the pages that hold it."""
    t = r["原文節錄"]
    if not t or not r["doc_id"] or r["doc_id"] not in docs:
        return t
    ps = excerpt_pages(r["doc_id"], t)
    pg = int(r["頁"]) if r["頁"] else None
    where = [pg] if pg and (pg in ps or not ps) else ps[:5]
    return f"〔p{', '.join(map(str, where))}〕{t}" if where else t


def related(r):
    """First other page named in the issue text: 'zh p9' / 'en p8' -> twin doc, 'p4' -> same doc."""
    for m in re.finditer(r"(?:(zh|en) )?p(\d+)", r["問題"]):
        lang, p = m.group(1), m.group(2)
        d = r["doc_id"] if not lang else re.sub(r"-(en|zh)$", f"-{lang}", r["doc_id"])
        if (d, p) != (r["doc_id"], r["頁"]) and d in docs:
            return d, p
    return None, None

thin = Side(style="thin", color="BBBBBB")
B = Border(left=thin, right=thin, top=thin, bottom=thin)
F = Font(name="Arial", size=10)
H = Font(name="Arial", size=10, bold=True, color="FFFFFF")
HF = PatternFill("solid", fgColor="44546A")
Y = PatternFill("solid", fgColor="FFF2CC")
P = {"A": PatternFill("solid", fgColor="F8CBAD"), "B": PatternFill("solid", fgColor="DDEBF7"), "C": None}
LINK = Font(name="Arial", size=10, color="0563C1", underline="single")
W = Alignment(wrap_text=True, vertical="top")

wb = Workbook()
info = wb.active
info.title = "說明"
cols = ["編號", "優先級", "手冊（PDF 檔名）", "doc_id", "頁", "類別", "問題", "原文節錄（系統讀到的文字）", "對照手冊（PDF 檔名）", "對照頁",
        "工程部回覆", "正確值／說明", "回覆人", "日期"]
lines = [
    ("驅動器手冊確認表 v2（2026-11-02）", True),
    ("", False),
    ("用途：客服 RAG 讀 27 份手冊時，發現手冊本身前後矛盾或疑似印錯。系統目前照原文保留並提醒客戶洽工程部。工程部回覆後，系統就能直接給正確值。", False),
    ("", False),
    ("怎麼比對", True),
    ("1. 在「確認表」分頁逐列看「問題」與「原文節錄」。", False),
    ("2. 打開「手冊（PDF 檔名）」翻到「頁」（PDF 閱讀器顯示的第幾頁）；「對照手冊／對照頁」是問題裡提到的另一頁或另一語言版。", False),
    ("3. 確認系統讀到的文字和 PDF 一致，再判斷哪個值才對。PDF 在 驅動器手冊/驅動器手冊/。", False),
    ("", False),
    ("怎麼填（只填黃色欄）", True),
    ("工程部回覆：下拉選「照手冊」（原文正確）、「改為正確值」（在「正確值／說明」寫出正確值）、「兩者皆對」（不同條件，請在說明寫條件）、「不確定」。", False),
    ("正確值／說明：寫正確值或條件；選「照手冊」可留空。回覆人、日期：填寫的人與日期。", False),
    ("", False),
    ("範例（不在確認表內）：", True),
    ("LC1 規格書 p1 工作溫度 -20 ~ 40 ℃ vs p5 0 ~ 40 ℃ → 工程部回覆：改為正確值；正確值／說明：0 ~ 40 ℃（p1 印錯）；回覆人：王工程師；日期：2026-11-05", False),
    ("", False),
    ("優先順序：先 A（3 項，同一份手冊兩個值互相矛盾），再 B（數值、位址、腳位，客戶會照著設定），C（名稱寫法）有空再回。", False),
    ("", False),
    ("進度", True),
]
for i, (t, bold) in enumerate(lines, 1):
    c = info.cell(row=i, column=1, value=t)
    c.font = Font(name="Arial", size=12 if i == 1 else 10, bold=bold)
    c.alignment = Alignment(wrap_text=True, vertical="top")
n = len(todo)
r0 = len(lines) + 1
for j, (label, formula) in enumerate([
        ("待回覆列數", f"=COUNTA(確認表!A2:A{n + 1})"),
        ("已回覆列數", f"=COUNTA(確認表!K2:K{n + 1})"),
        ("A 已回覆", f'=COUNTIFS(確認表!B2:B{n + 1},"A*",確認表!K2:K{n + 1},"<>")'),
        ("B 已回覆", f'=COUNTIFS(確認表!B2:B{n + 1},"B*",確認表!K2:K{n + 1},"<>")'),
        ("C 已回覆", f'=COUNTIFS(確認表!B2:B{n + 1},"C*",確認表!K2:K{n + 1},"<>")')]):
    info.cell(row=r0 + j, column=1, value=label).font = F
    info.cell(row=r0 + j, column=2, value=formula).font = F
r1 = r0 + 6
info.cell(row=r1, column=1, value=f"已依 COLLABORATION decision 25（較新版次為準）處理、不必回覆的中英版不一致 {len(done)} 列，放在「已處理（較新版為準）」分頁備查。").font = F
info.column_dimensions["A"].width = 120
info.column_dimensions["B"].width = 14

def sheet(title, data, fill_cols):
    ws = wb.create_sheet(title)
    for j, h in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font, c.fill, c.alignment, c.border = H, HF, Alignment(wrap_text=True, vertical="center"), B
    for i, r in enumerate(data, 2):
        img = render(r["doc_id"], r["頁"])
        od, op = related(r)
        oimg = render(od, op) if od else None
        vals = [i - 1, r["優先級"], r["手冊"], r["doc_id"], int(r["頁"]) if r["頁"] else "", r["類別"], r["問題"], tagged(r),
                docs[od]["source_pdf"].split("/")[-1] if od else "", int(op) if od else "", r["工程部回覆"], "", "", ""]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font, c.alignment, c.border = F, W, B
            pf = P.get(r["優先級"][0])
            if pf and j == 2:
                c.fill = pf
            if fill_cols and j >= 11:
                c.fill = Y
        if img:
            ws.cell(row=i, column=9).hyperlink, ws.cell(row=i, column=9).font = img, LINK
        if oimg:
            ws.cell(row=i, column=10).hyperlink, ws.cell(row=i, column=10).font = oimg, LINK
    for j, w in enumerate([6, 14, 30, 11, 5, 12, 42, 52, 13, 13, 14, 30, 10, 11], 1):
        ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = w
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:N{len(data) + 1}"
    if fill_cols:
        dv = DataValidation(type="list", formula1='"照手冊,改為正確值,兩者皆對,不確定"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"K2:K{len(data) + 1}")
    return ws

sheet("確認表", todo, True)
sheet("已處理（較新版為準）", done, False)
from openpyxl.workbook.properties import CalcProperties
wb.calculation = CalcProperties(fullCalcOnLoad=True)
wb.save(OUT / "engineering-confirm-v2.xlsx")
print(len(todo), len(done), len(list(IMG.glob("*.png"))))

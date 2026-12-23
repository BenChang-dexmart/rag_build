#!/usr/bin/env python3
"""Swap in engineering's corrected manuals. Steps, times and what people must judge: docs/MANUAL-SWAP.md.

  swap.py snapshot --work W                     keep the state before the swap, with the results of the existing checks
  swap.py diff     --work W --new DIR           old and new PDFs line by line, page by page, and every errata item
  swap.py impact   --work W                     what quotes a changed or moved page: corpus, registers, tests, answer keys
  swap.py register --work W                     the new PDFs into docs.json and corpus.json
  swap.py gates    --work W                     docling and figure crops of the new PDFs (gen_gates.py)
  swap.py draft    --work W                     src of the changed manuals with whole moved pages renumbered, for the cleaning
  swap.py rebuild  --work W                     corpus, index, lookup, spec, graphs, high-risk table; old and new chunks
  swap.py pin      --work W                     the new index into run_tests.py, which refuses any other
  swap.py verify   --work W                     every check on one page, against the snapshot, and what the lists left undone

W holds what the steps hand to each other. A step refuses to run when what it needs is missing or no longer fits, and can
be run again. diff, impact and draft change nothing outside W; the others write into this checkout and refuse the main one.
Run with .venv/bin/python (pypdfium2, numpy, PIL).
"""
import argparse
import collections
import difflib
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

os.environ["DEXRAG_MVP"] = "3"
HERE = Path(__file__).resolve().parent
RAG = HERE.parent
MAIN = Path("/data/Dexmart/rag")
WRITES = ("snapshot", "register", "gates", "rebuild", "pin", "verify")  # verify.py rewrites the built corpus files
VENV = Path("/data/Dexmart/rag/.venv/bin/python")
ERRATA = Path("/data/Dexmart/rag/docs/engineering-confirm-v5/rows.json")
RUN2 = "/data/Dexmart/rag/gpu_job/run2/out"  # stored replies of the CPU replay
INDEXES = ["index_mvp3/chunks.jsonl", "index_mvp3/blocks.jsonl", "index/lookup_v3.jsonl", "index/spec_v3.jsonl",
           "index/graph1.jsonl", "index/graph_r.jsonl", "index/graph_r2.jsonl", "index/cases.jsonl"]
FIXED, OTHER, SAME, READ = "已照改", "改成別的值", "沒改", "需人判讀"


def stop(msg: str):
    sys.exit(f"停止：{msg}")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text("utf-8"))


def rows(p: Path) -> list:
    return [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()]


def save(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")


def need(work: Path, name: str, step: str):
    if not (work / name).exists():
        stop(f"{work / name} 不存在，先跑 swap.py {step}")
    return load(work / name) if name.endswith(".json") else work / name


def docs() -> dict:
    return load(HERE / "docs.json")["docs"]


# ---------------------------------------------------------------- diff: lines, pages

def key(s: str) -> str:
    """What two printed lines are compared by: no whitespace, no private-use glyphs, no bullet in front. Case and every
    other sign count."""
    return re.sub(r"^[◼■●•]", "", re.sub(r"[\s\ue000-\uf8ff]", "", unicodedata.normalize("NFC", s)))


def tokens(s: str) -> collections.Counter:
    return collections.Counter(re.findall(r"[A-Za-z0-9.]+|[^\sA-Za-z0-9.]", s))


def pdf_lines(pdf: Path) -> tuple[list, list, int]:
    """([(page, line)], running headers and footers, number of pages) of the text layer."""
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    pages = [[" ".join(x.split()) for x in p.split("\n") if x.strip()] for p in text.split("\f")[:-1]]
    mask = lambda s: re.sub(r"\d+", "#", key(s))
    seen = collections.Counter(m for p in pages for m in {mask(x) for x in p[:6] + p[-6:]})
    run = {m for m, n in seen.items() if n >= max(3, len(pages) / 2)}
    edge = lambda p, i: i < 6 or i >= len(p) - 6
    return ([(n, x) for n, p in enumerate(pages, 1) for i, x in enumerate(p) if not (edge(p, i) and mask(x) in run)],
            list(dict.fromkeys(re.sub(r"\d+ (of|/) \d+", r"N \1 N", x) for p in pages for i, x in enumerate(p)
                               if edge(p, i) and mask(x) in run)), len(pages))


def align(old: list, new: list) -> list[dict]:
    """Blocks {op, old: [indexes], new: [indexes]} over all lines of both editions. same: equal text; moved: equal text
    at another place; reflow: the same words in other lines or another order (a swap of two values is one too, so a person
    looks); changed: anything else."""
    a, b = [key(x) for _, x in old], [key(x) for _, x in new]
    out, left, right = [], [], []
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out += [{"op": "same", "old": [i + n], "new": [k + n]} for n in range(j - i)]
        else:
            left.append(list(range(i, j)))
            right.append(list(range(k, l)))
    spare = collections.defaultdict(list)
    for ns in right:
        for n in ns:
            spare[b[n]].append(n)
    gone = {}
    for ms in left:
        for m in ms:
            if len(a[m]) >= 6 and spare[a[m]]:
                gone[m] = spare[a[m]].pop(0)
    out += [{"op": "moved", "old": [m], "new": [n]} for m, n in gone.items()]
    taken = set(gone.values())
    for ms, ns in zip(left, right):
        ms, ns = [m for m in ms if m not in gone], [n for n in ns if n not in taken]
        if ms or ns:
            words = lambda ls, at: sum((tokens(ls[x][1]) for x in at), collections.Counter())
            same = "".join(a[m] for m in ms) == "".join(b[n] for n in ns)
            out.append({"op": "same" if same else "reflow" if words(old, ms) == words(new, ns) else "changed", "old": ms, "new": ns})
    return sorted(out, key=lambda x: (x["new"] or [10**9], x["old"]))


def page_states(blocks: list, old: list, new: list, n_old: int, n_new: int) -> tuple[dict, dict]:
    """({old page: {state, to}}, {new page: {state, from}}). state: same, moved, reflow, changed (the strongest one)."""
    rank = ["same", "moved", "reflow", "changed"]
    op, np = [{"state": "same", "to": collections.Counter()} for _ in range(n_old + 1)], \
             [{"state": "same", "from": collections.Counter()} for _ in range(n_new + 1)]
    up = lambda e, s: e.update(state=max(e["state"], s, key=rank.index))
    for bl in blocks:
        ps, qs = [old[m][0] for m in bl["old"]], [new[n][0] for n in bl["new"]]
        for p in ps:
            up(op[p], bl["op"])
            op[p]["to"].update(qs[:1] if len(ps) != len(qs) else [qs[ps.index(p)]])
        for q in qs:
            up(np[q], bl["op"])
            np[q]["from"].update(ps[:1] if len(ps) != len(qs) else [ps[qs.index(q)]])
    kept = [b for b in blocks if b["old"] and b["new"]]
    for bl in blocks:  # lines taken out or added have no partner: they change the page that stands for theirs, or the pages around it
        if bl["old"] and bl["new"]:
            continue
        a, b, one, two, me, other = ("old", "new", old, new, op, np) if bl["old"] else ("new", "old", new, old, np, op)
        for p in {one[i][0] for i in bl[a]}:
            to = me[p]["to" if bl["old"] else "from"].most_common(1)
            near = [two[x[b][0]][0] for x in kept if abs(x[a][0] - bl[a][0]) <= 3]
            for q in {to[0][0]} if to else set(near):
                up(other[q], "changed")
    for side, link in ((op, "to"), (np, "from")):
        for p, e in enumerate(side):
            if e["state"] == "same" and set(e[link]) - {p}:
                e["state"] = "moved"
            e[link] = [q for q, _ in e[link].most_common()]
    return {str(p): e for p, e in enumerate(op) if p}, {str(p): e for p, e in enumerate(np) if p}


def fit(old: list, new: list):
    """(ax, bx, ay, by) that puts a point of the old page on the new one, from the words both print once; None when too few
    agree. A re-exported manual has another paper size and scale."""
    import numpy as np
    once = lambda ws: {t: w for t, n in collections.Counter(w[0] for w in ws).items() if n == 1 for w in ws if w[0] == t}
    a, b = once(old), once(new)
    pts = np.array([[a[t][1], a[t][2], b[t][1], b[t][2]] for t in a.keys() & b.keys()], dtype=float)
    out = []
    for i in (0, 1):
        p = pts
        for _ in range(4):  # drop the words that moved
            if len(p) < 6 or np.ptp(p[:, i]) < 50:
                return None
            k = np.polyfit(p[:, i], p[:, i + 2], 1)
            off = np.abs(np.polyval(k, p[:, i]) - p[:, i + 2])
            if off.max() < 2:
                break
            p = p[off <= max(1.0, np.median(off) * 2)]
        if off.max() >= 4 or len(p) < len(pts) * 0.4:
            return None
        out += [float(k[0]), float(k[1])]
    return out


def picture_diff(x, y, to: list, crop: list) -> float:
    """The largest difference of one field of about 40 x 40 pt between the old page's body and the new page laid over it
    (0..1): a changed label stands out, a render shift does not."""
    import numpy as np
    from PIL import Image, ImageFilter
    s = 100 / 72
    a, b = (p.render(scale=s, grayscale=True).to_pil() for p in (x, y))
    b = b.transform(a.size, Image.AFFINE, (to[0], 0, to[1] * s, 0, to[2], to[3] * s), Image.BILINEAR, fillcolor=255)
    f = lambda i: np.asarray(i.filter(ImageFilter.GaussianBlur(3)), dtype=float)[int(crop[0] * s):int(crop[1] * s)] / 255
    d, n = np.abs(f(a) - f(b)), 56
    d = d[:d.shape[0] // n * n, :d.shape[1] // n * n]
    return float(d.reshape(d.shape[0] // n, n, d.shape[1] // n, n).mean(axis=(1, 3)).max())


LOOK = 0.03  # only for pages without a picture; calibrated on the 2026-11-22 update, docs/briefs/2026-12-22/swap-rehearsal.md


def bitmaps(page) -> list[str]:
    """The embedded bitmaps of a page, by their stored bytes."""
    import pypdfium2.raw as raw
    return [hashlib.sha256(bytes(o.get_data())).hexdigest() for o in page.get_objects(filter=(raw.FPDF_PAGEOBJ_IMAGE,))]


def pictures(doc) -> set[int]:
    """The pages with a picture of their own, of any size: not a logo that half the pages repeat."""
    at = collections.defaultdict(set)
    for i in range(len(doc)):
        for x in bitmaps(doc[i]):
            at[x].add(i + 1)
    return {p for ps in at.values() if len(ps) < max(3, len(doc) / 2) for p in ps}


def same_picture(x, y, crop: list) -> bool:
    """Nothing to see: the same bitmaps byte for byte, and the body drawn the same dot for dot (lines, masks, overlays)."""
    s = 200 / 72
    if bitmaps(x) != bitmaps(y) or x.get_size() != y.get_size():
        return False
    a, b = (p.render(scale=s).to_pil() for p in (x, y))
    box = (0, int(crop[0] * s), a.width, int(crop[1] * s))
    return a.crop(box).tobytes() == b.crop(box).tobytes()


def look(old_pdf: Path, new_pdf: Path, gates: Path, new_pages: dict) -> None:
    """Marks the new pages a person has to look at: a drawing has no text layer to compare. A page with a figure is marked
    unless its picture is identical, for no threshold tells one pin number (0.0018) from a new export (0.05 to 0.09). One
    without, only when its words are the same and it stands out in its manual or cannot be laid over its old page."""
    import statistics
    import pypdfium2 as pdfium
    import verify
    crop = load(gates / "layout.json")["crop"]
    figs = {int(p) for p, g in load(gates / "figures.json")["pages"].items() if g["figures"]}
    a, b = pdfium.PdfDocument(str(old_pdf)), pdfium.PdfDocument(str(new_pdf))
    images, was, same = pictures(b), pictures(a), set()
    for p, e in new_pages.items():
        q = e["from"] or [int(p)]
        if len(q) == 1 and q[0] <= len(a) and same_picture(a[q[0] - 1], b[int(p) - 1], crop):
            same.add(p)
            e["picture"] = 0.0
        elif e["state"] != "changed" and len(q) == 1 and q[0] <= len(a):
            if to := fit(verify.bbox_words(old_pdf, q[0]), verify.bbox_words(new_pdf, int(p))):
                e["picture"] = round(picture_diff(a[q[0] - 1], b[int(p) - 1], to, crop), 4)
    usual = statistics.median([e["picture"] for e in new_pages.values() if "picture" in e] or [0])
    limit = max(LOOK, 3 * usual) if usual else 0  # most pages identical: not a new export, any difference is an edit
    for p, e in new_pages.items():
        figure = int(p) in images or bool((figs | was) & set(e["from"] or [int(p)]))
        if figure or e["state"] != "changed":
            e["look"] = p not in same and (figure or e.get("picture") is None or e["picture"] >= limit)
    a.close()
    b.close()


def compare(old_pdf: Path, new_pdf: Path, gates: Path) -> dict:
    old, run_a, na = pdf_lines(old_pdf)
    new, run_b, nb = pdf_lines(new_pdf)
    blocks = align(old, new)
    op, np = page_states(blocks, old, new, na, nb)
    look(old_pdf, new_pdf, gates, np)
    for e in np.values():
        for q in e["from"] if e.get("look") else []:
            op[str(q)]["look"] = True
    at = lambda ls, ix: [{"page": ls[i][0], "text": ls[i][1]} for i in ix]
    return {"pages": [na, nb], "old_pages": op, "new_pages": np,
            "running": {"removed": [x for x in run_a if x not in run_b], "added": [x for x in run_b if x not in run_a]},
            "changes": [{"op": x["op"], "old": at(old, x["old"]), "new": at(new, x["new"])} for x in blocks if x["op"] in ("changed", "reflow")],
            "_lines": (old, new, blocks)}


# ---------------------------------------------------------------- diff: errata

def cover(lines: list, page: int, check: str) -> list[int]:
    """Indexes of the lines on `page` that the errata check matches (the check may run over several lines)."""
    at = [i for i, (p, _) in enumerate(lines) if p == page]
    for joint in ("\n", " "):
        text, ends = "", []
        for i in at:
            text += lines[i][1] + joint
            ends.append(len(text))
        if m := re.search(check, text, re.M):
            return [i for i, e, s in zip(at, ends, [0] + ends) if s < m.end() and e > m.start()]
    return []


def wanted(fix: str) -> str | None:
    """The value the errata asks for, when the fix is a value and not a sentence about one."""
    v = re.sub(r"（[^）]*）", "", fix or "").strip()
    return None if not v or len(v) > 40 or re.search(r"[→；。，、／]|改|補|或|刪|移|為|\bor\b", v) else v


def errata_state(old_text: str, new_text: str, check: str, fix: str | None, around: str = "") -> str:
    """One place of an errata item whose old lines were found: what the new edition prints there. FIXED only when the wrong
    text is gone and the asked value is new there; whatever is less clear is for a person. around: the rest of the block."""
    plain = lambda s: re.sub(r"(?<=\d),(?=\d{3})", "", unicodedata.normalize("NFC", s))
    if key(old_text) == key(new_text):
        return SAME
    v = wanted(fix)
    if not v or not new_text.strip():
        return READ
    v = re.escape(re.sub(r"\s", "", plain(v)))
    v = (r"(?<![\d.])" if v[0].isdigit() else "") + v + (r"(?![\d.])" if v[-1].isdigit() else "")
    flat = lambda s: [re.sub(r"\s", "", x) for x in plain(s).split()] + [re.sub(r"\s", "", plain(s))]
    count = lambda s: max(len(re.findall(v, x)) for x in flat(s))
    wrong = bool(re.search(check, " ".join(new_text.split())))
    if tokens(old_text) == tokens(new_text):
        return SAME if wrong else READ
    more = count(new_text) > count(old_text)
    if wrong:
        return READ if more else SAME
    return FIXED if more else READ if count(new_text) or count(around) else OTHER


def nearest(old: list[str], new: list[str]) -> list[str]:
    """The new lines that stand for these old ones inside a changed block, all of them when none is alike."""
    out = []
    for x in old:
        n = max(new, key=lambda y: difflib.SequenceMatcher(None, key(x), key(y), autojunk=False).ratio(), default=None)
        if n is not None and n not in out and difflib.SequenceMatcher(None, key(x), key(n), autojunk=False).ratio() >= 0.5:
            out.append(n)
    return out or new


def errata(items: dict, names: dict, compared: dict) -> list[dict]:
    """names: PDF file name of the errata -> doc_id; compared: doc_id -> compare() of the manuals that came back."""
    out = []
    for name, r in items.items():
        places = []
        for q in r["places"]:
            doc, c = names.get(q["file"]), compared.get(names.get(q["file"]))
            e = {"doc_id": doc, "page": q["page"], "printed": q.get("printed") or ""}
            if not c:
                e["state"], e["why"] = SAME, "這本沒有新版"
            else:
                old, new, blocks = c["_lines"]
                page = c["old_pages"].get(str(q["page"]), {"state": "changed", "to": []})
                hit = cover(old, q["page"], q["check"]) if q.get("check") else []
                if hit:
                    got = [b for b in blocks if set(b["old"]) & set(hit)]
                    now = [n for b in got for n in b["new"]]
                    e["old"] = "\n".join(old[m][1] for m in hit)
                    e["new"] = "\n".join(x for b in got for x in nearest([old[m][1] for m in b["old"] if m in hit], [new[n][1] for n in b["new"]]))
                    e["new_pages"] = sorted({new[n][0] for n in now})
                    e["state"] = errata_state(e["old"], e["new"], q["check"], r.get("fix"), "\n".join(new[n][1] for n in now))
                else:
                    e["state"], e["why"], e["new_pages"] = READ, "文字層找不到這一處，要看頁面影像", page["to"]
            places.append(e)
        s = {e["state"] for e in places}
        state = (READ if READ in s or not s else s.pop() if len(s) == 1 else OTHER if OTHER in s else "部分照改")
        out.append({"key": name, "series": r["series"], "importance": r["importance"], "item": r["item"], "fix": r.get("fix"),
                    "judge": r.get("judge"), "state": state, "places": places})
    return out


def returned(path: Path, items: dict) -> None:
    """The errata workbook as engineering sent it back: its 正確內容 replaces ours, item by item."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    table = [list(r) for r in wb["勘誤表"].iter_rows(min_row=4, values_only=True)]
    wb.close()
    col = {h: i for i, h in enumerate(table[0])}
    names = collections.defaultdict(list)
    for k, r in items.items():
        names[r["series"], r["item"]].append(k)
    lost = []
    for r in table[1:]:
        ks = names.get((r[col["系列"]], r[col["項目"]]), [])
        if len(ks) != 1:
            lost.append(r[col["編號"]])
            continue
        fix = str(r[col["正確內容"]]).strip() if r[col["正確內容"]] is not None else None
        if fix != items[ks[0]].get("fix"):
            items[ks[0]].update(fix=fix, judge="returned")
    if lost:
        print("回傳的勘誤表有對不上的列（系列＋項目找不到或重複），人工核對編號：", lost)


def find_new(doc: str, e: dict, files: dict, pairs: dict) -> Path | None:
    """The new PDF of a manual: named by --pair, the same file name, or the same document number (S0595)."""
    if doc in pairs:
        return pairs[doc]
    name = Path(e["source_pdf"]).name
    if name in files:
        return files[name]
    no = re.search(r"S\d{4}|UM-\d{4}-S", name)
    hit = [p for n, p in files.items() if no and no[0] in n]
    return hit[0] if len(hit) == 1 else None


def new_pdfs(folder: Path) -> dict[str, Path]:
    """{file name: path}. Stops on what would be passed over: another file of the same name, or the ending .PDF."""
    out = {}
    for p in sorted(x for x in folder.rglob("*") if x.suffix.lower() == ".pdf" and x.is_file()):
        if p.suffix != ".pdf":
            stop(f"{p} 的副檔名不是小寫 .pdf，改名後重跑")
        if sha(out.setdefault(p.name, p)) != sha(p):
            stop(f"兩份同名但內容不同的 PDF，只留要用的一份：{out[p.name]}、{p}")
    return out


def pairs_of(given: list[str], known) -> dict[str, Path]:
    """--pair doc_id=PDF. The path stays as given: docs.json must hold the link in this checkout, not where it points."""
    out = {k: Path(os.path.abspath(v)) for k, v in (x.split("=", 1) for x in given)}
    if bad := [f"{k}={p}" for k, p in out.items() if k not in known or not p.is_file()]:
        stop(f"--pair 的手冊代號或檔案不存在：{bad}")
    return out


def step_diff(a) -> None:
    old = need(a.work, "old/state.json", "snapshot")
    reg = load(a.work / "old/docs.json")["docs"]
    files = new_pdfs(a.new)
    if not files:
        stop(f"{a.new} 裡沒有 PDF")
    pairs = pairs_of(a.pair, reg)
    got, out, used = {}, {}, set()
    for d, e in reg.items():
        if a.docs and d not in a.docs:
            continue
        o, n = Path(old["pdf"][d]), find_new(d, e, files, pairs)
        if not n:
            out[d] = {"status": "沒有新版檔案"}
            continue
        used.add(n.name)
        if sha(o) != e["pdf_sha256"]:
            stop(f"{o} 不是 docs.json 登記的那一份")
        if sha(n) == e["pdf_sha256"]:
            out[d] = {"status": "檔案相同", "new_pdf": str(n)}
            continue
        t = time.time()
        got[d] = compare(o, n, a.work / f"old/gates/{d}")
        c = got[d]["new_pages"].values()
        out[d] = {"status": "有新版", "old_pdf": str(o), "new_pdf": str(n), "new_sha256": sha(n), "seconds": round(time.time() - t, 1),
                  "count": dict(collections.Counter(x["state"] for x in c), look=sum(bool(x.get("look")) for x in c)),
                  **{k: v for k, v in got[d].items() if k != "_lines"}}
    items = load(a.errata)
    if a.xlsx:
        returned(a.xlsx, items)
    e = errata(items, {Path(x["source_pdf"]).name: d for d, x in reg.items()}, got)
    save(a.work / "diff.json", {"docs": out, "errata": e, "new_manuals": sorted(set(files) - used) if not a.docs else []})
    save(a.work / "diff.md", diff_page(out, e, sorted(set(files) - used) if not a.docs else []))
    print((a.work / "diff.md").read_text("utf-8").split("\n## 逐頁")[0])
    print(f"→ {a.work / 'diff.md'}")


def diff_page(out: dict, e: list, extra: list) -> str:
    num = lambda c, s: ", ".join(p for p, x in c["new_pages"].items() if x["state"] == s) or "－"
    md = ["# 新舊手冊比對", "", "頁碼是新版 PDF 頁碼。文字與影像都由程式比對，沒有人看過。", "",
          "| 手冊 | 結果 | 頁數 | 改變 | 重排（字相同、行或順序不同） | 搬頁 | 有圖或影像不同，要看圖 |", "|---|---|---|---|---|---|---|"]
    for d, c in out.items():
        if c["status"] != "有新版":
            continue
        md.append(f"| {d} | 有新版 | {c['pages'][0]}→{c['pages'][1]} | {num(c, 'changed')} | {num(c, 'reflow')} | {num(c, 'moved')} | "
                  f"{', '.join(p for p, x in c['new_pages'].items() if x.get('look')) or '－'} |")
    for s in ("檔案相同", "沒有新版檔案"):
        if ds := [d for d, c in out.items() if c["status"] == s]:
            md += ["", f"{s}（{len(ds)}）：{'、'.join(ds)}"]
    if extra:
        md += ["", f"清單上沒有的 PDF（{len(extra)}，新手冊或檔名改了，用 --pair doc_id=檔案 指定）：{'、'.join(extra)}"]
    n = collections.Counter(x["state"] for x in e)
    md += ["", "## 勘誤表", "", "、".join(f"{s} {n[s]}" for s in (FIXED, OTHER, "部分照改", SAME, READ)) + f"；共 {len(e)} 項"]
    for s in (OTHER, READ, "部分照改", FIXED):
        if n[s]:
            md += ["", f"### {s}（{n[s]}）", "", "| 項目 | 勘誤表的正確內容 | 手冊、頁 | 舊版印 | 新版印 |", "|---|---|---|---|---|"]
            cell = lambda t: re.sub(r"\s*\n\s*", " ⏎ ", (t or "").replace("|", "\\|"))[:200]
            md += [f"| {x['series']} {cell(x['item'])} | {cell(x['fix']) or '（留空，請工程部填）'} | {p['doc_id']} p{p['page']}→"
                   f"{','.join(map(str, p.get('new_pages', []))) or '?'}（{p['state']}） | {cell(p.get('old') or p['printed'])} | {cell(p.get('new') or p.get('why'))} |"
                   for x in e if x["state"] == s for p in x["places"] if p.get("why") != "這本沒有新版"]
    md += ["", "## 逐頁", ""]
    for d, c in out.items():
        if c["status"] == "有新版":
            md += [f"### {d}", "", *(f"- 頁首頁尾{k}：{x}" for k, xs in (("拿掉", c["running"]["removed"]), ("新增", c["running"]["added"])) for x in xs), ""]
            for x in c["changes"]:
                md += [f"- {'重排' if x['op'] == 'reflow' else '改變'}", *(f"  - 舊 p{l['page']}：{l['text']}" for l in x["old"]),
                       *(f"  - 新 p{l['page']}：{l['text']}" for l in x["new"])]
            md.append("")
    return "\n".join(md) + "\n"


# ---------------------------------------------------------------- impact

def cites(x, path=""):
    """Every {doc_id, page | pages} inside a JSON value: (path, doc_id, [pages], quote)."""
    if isinstance(x, dict):
        d, p = x.get("doc_id") or x.get("doc"), x.get("page", x.get("pages"))
        if isinstance(d, str) and p is not None:
            ps = [int(n) for n in re.findall(r"\d+", str(p))]
            ps = list(range(ps[0], ps[-1] + 1)) if isinstance(p, list) and len(ps) == 2 else ps
            yield path.strip("."), d, ps, x.get("quote") or x.get("text") or x.get("excerpt") or ""
        for k, v in x.items():
            yield from cites(v, f"{path}.{k}")
    elif isinstance(x, list):
        for v in x:
            yield from cites(v, path)


def bare_quotes(x) -> list[str]:
    """Quotations that name no manual or page."""
    if isinstance(x, dict):
        own = [x["quote"]] if isinstance(x.get("quote"), str) and not (x.get("doc_id") or x.get("doc")) else []
        return own + [q for v in x.values() for q in bare_quotes(v)]
    return [q for v in x for q in bare_quotes(v)] if isinstance(x, list) else []


def src_pages(text: str) -> dict[int, str]:
    parts = re.split(r"(?m)^<!-- page (\d+) -->\n?", text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def printed_on(quote: str, page: str | None) -> bool:
    """The rule of the answer-key check (mvp_index.matches): notes, cell bars and line breaks do not count."""
    sys.path.insert(0, str(RAG)) if str(RAG) not in sys.path else None
    import mvp_index
    return bool(page) and mvp_index.ws(quote) in plain_page(page)


@functools.lru_cache(4096)
def plain_page(page: str) -> str:
    import mvp_index
    import retrieve
    return mvp_index.ws(retrieve.with_printed(page))


def touched(states: dict, doc: str, pages: list[int]) -> list[str]:
    """Why a reference to these old pages may no longer hold, [] when it does."""
    if doc not in states:
        return []
    out = []
    for p in pages:
        e = states[doc].get(str(p))
        if not e:
            out.append(f"p{p} 舊版沒有這頁")
        elif e["state"] in ("changed", "reflow"):
            out.append(f"p{p} {'內容改變' if e['state'] == 'changed' else '重排'}" + (f"→p{e['to'][0]}" if e["to"] and e["to"] != [p] else ""))
        elif e["to"] and e["to"] != [p]:
            out.append(f"p{p} 搬到 p{'、'.join(map(str, e['to']))}")
        if e and e.get("look"):
            out.append(f"p{p} 有圖或影像不同，要看圖")
    return out


def answer_keys(questions: list, states: dict, products: set, old_src: dict, new_src: dict) -> list[dict]:
    """questions: [(set, row)]. Every question with evidence of any field on a touched page, or whose quotation left its
    page; and the questions that say the manual holds no answer, for the products of the manuals that changed."""
    out = []
    for name, q in questions:
        why = []
        for path, d, ps, quote in cites(q):
            if d not in states:
                continue
            reasons = touched(states, d, ps)
            if quote and new_src.get(d) != old_src.get(d) and any(printed_on(quote, old_src[d].get(p)) for p in ps):
                now = [p for p, t in new_src[d].items() if printed_on(quote, t)]
                if not now:
                    reasons.append("新語料找不到引文")
                elif not set(ps) & set(now):
                    reasons.append(f"引文現在在 p{'、'.join(map(str, now))}")
            if reasons:
                why.append({"field": path, "doc_id": d, "pages": ps, "why": reasons, "quote": quote[:160]})
        for quote in bare_quotes(q):
            for d in states:
                at = [p for p, t in old_src[d].items() if printed_on(quote, t)]
                if reasons := touched(states, d, at) + ["新語料找不到引文"] * bool(at and not any(printed_on(quote, t) for t in new_src[d].values())):
                    why.append({"field": "只有引文", "doc_id": d, "pages": at, "why": reasons, "quote": quote[:160]})
        named = q.get("products") or (q.get("entities") or {}).get("products") or [q.get("product") or ""]
        ps = {str(p).casefold() for p in named if p}
        gate = (q.get("expected_gate") or q.get("expected_behavior") or "").upper()
        if why:
            out.append({"set": name, "id": q.get("id"), "kind": "page", "why": why})
        elif gate in ("ABSTAIN", "CLARIFY") and (not ps or ps & products):
            out.append({"set": name, "id": q.get("id"), "kind": "silent", "why": [
                {"field": gate, "doc_id": "", "pages": [], "why": ["原本是手冊沒寫或要反問，新版可能補上答案"], "quote": ""}]})
        elif not any(True for _ in cites(q)) and not bare_quotes(q):
            out.append({"set": name, "id": q.get("id"), "kind": "blind", "why": []})
    return out


def question_sets() -> list:
    """Development questions only: the sealed sets and holdout_* belong to sealed-judge and are never opened here."""
    fs = sorted({*(RAG / "eval").rglob("dev_*.jsonl"), RAG / "eval/mvp3_dev.jsonl", *(RAG / "eval/reason1").glob("*_dev.jsonl")})
    return [(str(f.relative_to(RAG)), q) for f in fs if "holdout" not in f.name for q in rows(f) if "question" in q]


def data_files() -> list[Path]:
    """Hand-kept files that point at manual pages (built files are rebuilt, stored runs are history)."""
    fs = [HERE / "ai_rulings.json", HERE / "page_conflicts.json", RAG / "hr_registry.json", *(RAG / "docs").glob("manual-fixes-*.json")]
    for d in ("eval/reason1/spec_parts", "eval/graph1/parts", "eval/graph1/parts_r2", "corpus_v3/dimlabels"):
        fs += sorted(p for p in (RAG / d).rglob("*.json*") if p.is_file())
    return [f for f in fs if f.exists()]


def step_impact(a) -> None:
    diff, old = need(a.work, "diff.json", "diff"), a.work / "old"
    new = {d: c for d, c in diff["docs"].items() if c["status"] == "有新版"}
    states = {d: c["old_pages"] for d, c in new.items()}
    reg = load(old / "docs.json")["docs"]
    touched_docs = {d for d in new if any(x["state"] != "same" or x.get("look") for x in states[d].values())}
    products = {reg[d]["product_id"].casefold() for d in touched_docs}
    text = lambda root, d: (root / f"src/{d}.md").read_text("utf-8")
    old_src, new_src = ({d: src_pages(text(r, d)) for d in new} for r in (old, HERE))

    corpus, notes = {}, []
    for d in new:
        lines, page = collections.Counter(), 0
        for i, ln in enumerate(text(old, d).split("\n"), 1):
            if m := re.match(r"<!-- page (\d+) -->", ln):
                page = int(m[1])
            elif ln.strip():
                lines[page] += bool(why := touched(states, d, [page]))
                notes += [{"doc_id": d, "page": page, "line": i, "note": n, "why": why} for n in NOTE.findall(ln) if why]
        corpus[d] = {p: n for p, n in lines.items() if n}
    for d in reg:  # a note that leans on another edition or manual falls with it
        for i, ln in enumerate(text(old, d).split("\n"), 1):
            notes += [{"doc_id": d, "line": i, "note": n, "why": [f"依據可能在改版的 {'、'.join(k)}"]}
                      for n in NOTE.findall(ln) if (k := [x for x in sorted(touched_docs - {d}) if leans(n, d, x, reg)])]
    waivers = [{"doc_id": d, "page": w.get("page"), "check": w["check"], "match": w["match"], "why": why} for d in new
               if (old / f"waivers/{d}.json").exists() for w in load(old / f"waivers/{d}.json")
               if (why := touched(states, d, [w["page"]]) if w.get("page") else ["整本的 waiver"])]

    data = {}
    for f in data_files():
        hits = [{"doc_id": d, "pages": ps, "why": why, "quote": q[:120]} for _, d, ps, q in cites(rows(f) if f.suffix == ".jsonl" else load(f))
                if (why := touched(states, d, ps))]
        if hits:
            data[str(f.relative_to(RAG))] = hits

    pins = {v[:12]: k for k, v in old_pins(a.work, new).items()}
    code = collections.defaultdict(list)
    for f in sorted(RAG.rglob("*")):
        rel = f.relative_to(RAG)
        if (f.suffix not in (".py", ".sh", ".json") or not f.is_file() or f.is_symlink() or f.stat().st_size > 3_000_000 or "holdout" in f.name
                or rel.parts[0] in ("archive", "index", "index_mvp3", "docs", "gpu_job", "sources", ".venv", "驅動器手冊2") or f == Path(__file__)
                or rel.parts[:2] in (("corpus_v3", "gates"), ("corpus_v3", "figs"), ("corpus_v3", "gates_bak_2026-11-22"))):
            continue
        for i, ln in enumerate(f.read_text("utf-8", errors="replace").split("\n"), 1):
            why = [f"寫死的指紋：{n}" for s, n in pins.items() if s in ln]
            if not why and f.suffix == ".py" and re.search(r"_SHA\w*\s*=.*[0-9a-f]{64}", ln):
                why = ["寫死的指紋，不是換版前的索引：確認它指什麼"]
            if f.suffix == ".py":
                why += [f"寫死 {d}" for d in sorted(touched_docs) if re.search(rf"(?<![\w-]){re.escape(d)}(?![\w-])", ln)]
            if why:
                code["測試" if f.name.startswith("test_") else "程式與設定"].append({"file": str(rel), "line": i, "why": why, "text": ln.strip()[:160]})

    keys = answer_keys(question_sets(), states, products, old_src, new_src)
    out = {"docs": sorted(new), "corpus_lines": corpus, "notes": notes, "waivers": waivers, "data": data, "code": code, "answer_keys": keys,
           "errata": [x["key"] for x in diff["errata"] if x["state"] != SAME]}
    save(a.work / "impact.json", out)
    save(a.work / "impact.md", impact_page(out))
    print((a.work / "impact.md").read_text("utf-8").split("\n## 註記")[0])
    print(f"→ {a.work / 'impact.md'}")


def leans(note: str, d: str, other: str, reg: dict) -> bool:
    """Whether a note in manual d rests on the manual other: by its name, as the other language of d, or as its series."""
    if other in note.casefold() or Path(reg[other]["source_pdf"]).stem in note:
        return True
    twin = lambda x: re.sub(r"-(zh|en)$", "", x)
    if twin(d) == twin(other):
        return bool(re.match(r"\[中英版不一致", note) or re.search(r"[中英]文版|新版", note))
    series = reg[other]["product_id"]
    return "手冊" in note and series.upper() in note or "規格書" in note and series == reg[d]["product_id"]


NOTE = re.compile(r"\[(?:(?:待確認|來源遮擋|手冊不一致|手冊疑似錯誤|中英版不一致)[:：]|原印 |截圖印 |依新版規格書 )[^\]]*\]")


def old_pins(work: Path, new: dict) -> dict:
    """Fingerprints of the old state that code or data may hold."""
    st = load(work / "old/state.json")
    return {**{f: s for f, s in st["index_sha256"].items() if f.endswith(("chunks.jsonl", "lookup_v3.jsonl", "spec_v3.jsonl"))},
            **{f"{d} PDF": load(work / "old/docs.json")["docs"][d]["pdf_sha256"] for d in new},
            **{f"{d} src": sha(work / f"old/src/{d}.md") for d in new}, "hr_registry.json": st["index_sha256"]["hr_registry.json"]}


def impact_page(o: dict) -> str:
    cell = lambda t: str(t).replace("|", "\\|").replace("\n", " ")[:180]
    page, silent, blind = ([q for q in o["answer_keys"] if q["kind"] == k] for k in ("page", "silent", "blind"))
    md = ["# 換手冊影響清單", "", f"改版的手冊：{'、'.join(o['docs']) or '無'}。封存題不在這裡，由 sealed-judge 處理。", "",
          "| 類別 | 數量 |", "|---|---|",
          f"| 語料行（在改變或搬動的頁上） | {sum(sum(c.values()) for c in o['corpus_lines'].values())} |",
          f"| 修正與不一致註記 | {len(o['notes'])} |", f"| 檢查豁免（waiver） | {len(o['waivers'])} |",
          *(f"| {f} | {len(h)} |" for f, h in o["data"].items()),
          *(f"| {k}寫死的地方 | {len(v)} 行，{len({x['file'] for x in v})} 檔 |" for k, v in o["code"].items()),
          f"| 開發題答案鍵：引用的頁或引文有變 | {len(page)} 題 |", f"| 開發題：原本拒答或反問，要重看 | {len(silent)} 題 |",
          f"| 開發題：答案鍵沒寫手冊與頁碼，程式對不到 | {len(blind)} 題（{'、'.join(f'{k} {n}' for k, n in collections.Counter(q['set'] for q in blind).items()) or '無'}） |", f"| 勘誤表有變的項目 | {len(o['errata'])} |", "",
          "## 註記（人判讀：依據還在不在、要不要拿掉）", ""]
    md += [f"- {n['doc_id']} 行 {n['line']}：{cell(n['note'])} — {'；'.join(n['why'])}" for n in o["notes"]]
    md += ["", "## 檢查豁免", ""] + [f"- {w['doc_id']} p{w['page']} {w['check']} `{cell(w['match'])}` — {'；'.join(w['why'])}" for w in o["waivers"]]
    for f, hits in o["data"].items():
        md += ["", f"## {f}", ""] + [f"- {h['doc_id']} p{h['pages']}：{'；'.join(h['why'])} {cell(h['quote'])}" for h in hits]
    for k, v in o["code"].items():
        md += ["", f"## {k}", ""] + [f"- {x['file']}:{x['line']} {'；'.join(x['why'])} `{cell(x['text'])}`" for x in v]
    md += ["", "## 開發題答案鍵", "", "| 題組 | 題號 | 欄位 | 手冊、頁 | 原因 |", "|---|---|---|---|---|"]
    md += [f"| {q['set']} | {q['id']} | {w['field']} | {w['doc_id']} {w['pages'] or ''} | {'；'.join(w['why'])} |" for q in page for w in q["why"]]
    md += ["", "## 原本拒答或反問的題（新版可能補上答案）", ""]
    md += [f"- {f}：{'、'.join(q['id'] for q in silent if q['set'] == f)}" for f in dict.fromkeys(q["set"] for q in silent)]
    return "\n".join(md) + "\n"


# ---------------------------------------------------------------- the steps that write

def table_prints() -> list[dict]:
    """Every engine table with what identifies it (title, header, rows) and its source lines."""
    sys.path.insert(0, str(RAG)) if str(RAG) not in sys.path else None
    import build_hr
    import mvp4
    out = []
    for e, t in build_hr.locate(rows(build_hr.CHUNKS)):
        sl = mvp4.src_lines(e["doc_id"])
        out.append({"doc_id": e["doc_id"], "table": e["table"], "pages": e["pages"], "title": e["title"], "header": e["header"],
                    "rows": [[i, sl[i][2]] for i in t["rows"]]})
    return out


def carry(entries: list, old: list, new: list, answers: list) -> tuple[list, list, list, list]:
    """hr_list entries on the new corpus: (carried, entries whose table is gone or changed and nobody confirmed, new tables
    nobody judged, answers that cannot be used). Only a table with the same title, header and rows keeps its class; the
    rest are for people. An answer names its table and rows by their text too: numbers move with every edit of src."""
    mark = lambda t: (t["doc_id"], t["title"], t["header"], tuple(x for _, x in t["rows"]))
    places = collections.defaultdict(list)
    for t in new:
        places[mark(t)].append(t)
    to = {}
    for t in old:
        if places[mark(t)]:
            to[t["doc_id"], t["table"]] = (t, places[mark(t)].pop(0))
    kept, lost = [], []
    for x in entries:
        k = x["doc_id"], x["table"]
        if k not in to:
            lost.append(x)
            continue
        a, b = to[k]
        line = {i: j for (i, _), (j, _) in zip(a["rows"], b["rows"])}
        kept.append({**x, "table": b["table"], "dip": x["dip"] if x["dip"] == "all" else [{**r, "line": line[r["line"]]} for r in x["dip"]]})
    said, gone, wrong = collections.defaultdict(list), [], []
    for x in answers:
        k, dip = (x["doc_id"], x.get("title"), x.get("header"), tuple(x.get("rows", []))), x.get("dip") or []
        if not x.get("why"):
            wrong.append({"answer": x, "why": "沒有寫理由"})
        elif x.get("gone"):  # by its number before the swap, which no edit moves
            hit = [e for e in lost if (e["doc_id"], e["table"], e["title"]) == (x["doc_id"], x.get("table"), x.get("title"))]
            gone += hit
            wrong += [] if hit else [{"answer": x, "why": "舊登記裡沒有這張消失的表"}]
        elif not places.get(k):
            wrong.append({"answer": x, "why": "沒有標題、表頭、各列文字都相同的待判讀表格"})
        elif bool(x.get("none")) == bool(dip or x.get("pdo") or x.get("note")):
            wrong.append({"answer": x, "why": "要寫 none，或 dip、pdo、note 其中之一"})
        elif dip != "all" and not set(dip) <= set(k[3]):
            wrong.append({"answer": x, "why": "dip 要照抄這張表的列文字"})
        else:
            said[k].append(x)
    for k, xs in list(said.items()):
        if len(xs) != len(places[k]):
            wrong += [{"answer": x, "why": f"內容相同的表格有 {len(places[k])} 張，要依序各寫一筆"} for x in said.pop(k)]
    todo = []
    for k, ts in places.items():
        todo += [] if k in said else ts
        for t, x in zip(ts, said.get(k, [])):
            if not x.get("none"):
                dip = x.get("dip") or []
                kept.append({"doc_id": t["doc_id"], "table": t["table"], "title": t["title"], "header": t["header"], "pdo": bool(x.get("pdo")),
                             "note": bool(x.get("note")), "note_at": x.get("note_at", []), "by": "swap", "why": x["why"],
                             "dip": "all" if dip == "all" else [{"line": i, "text": r} for i, r in t["rows"] if r in dip]})
    return sorted(kept, key=lambda x: (x["doc_id"], x["table"])), [x for x in lost if x not in gone], todo, wrong


def inputs(work: Path) -> dict[str, str]:
    """The fingerprints of the hand-kept files rebuild reads."""
    fs = [*(HERE / "src").glob("*.md"), *(HERE / f for f in ("corpus.json", "docs.json", "product_registry.json")), work / "hr_answers.json",
          RAG / "eval/reason1/sheet_dev.jsonl",
          *(f for d in ("eval/reason1/spec_parts", "eval/graph1/parts", "eval/graph1/parts_r2") for f in (RAG / d).glob("*.jsonl"))]
    return {f.relative_to(RAG).as_posix() if f.is_relative_to(RAG) else f.name: sha(f) for f in sorted(fs) if f.exists()}


def rebuilt(work: Path) -> dict:
    """rebuild.json, when neither the index nor what it was built from changed since."""
    built = need(work, "rebuild.json", "rebuild")
    if stale := [f for f in INDEXES if sha(RAG / f) != built["sha256"][f]]:
        stop(f"索引在 rebuild 之後變了：{stale}")
    now, was = inputs(work), built.get("inputs", {})
    if stale := sorted(f for f in now.keys() | was.keys() if now.get(f) != was.get(f)):
        stop(f"這些檔案在 rebuild 之後改過，索引是舊的，重跑 swap.py rebuild：{stale}")
    return built


def step_snapshot(a) -> None:
    old = a.work / "old"
    if (old / "state.json").exists():
        stop(f"{old} 已有換版前的狀態；要重來就換一個 --work")
    git = subprocess.run(["git", "status", "--porcelain", "-uno", "--", "corpus_v3", "hr_list.json", "hr_registry.json"], cwd=RAG, capture_output=True, text=True)
    if git.returncode or git.stdout.strip():
        stop(f"換版前的語料有還沒提交的修改，或這裡不是 git checkout：{git.stdout.strip() or git.stderr.strip()}")
    if missing := [f for f in INDEXES if not (RAG / f).exists()]:
        stop(f"索引不完整：{missing}")
    pdf = {d: str((HERE / e["source_pdf"]).resolve()) for d, e in docs().items()}
    if bad := [d for d, e in docs().items() if not Path(pdf[d]).exists() or sha(Path(pdf[d])) != e["pdf_sha256"]]:
        stop(f"這些手冊的 PDF 不在或與 docs.json 不同：{bad}")
    for d in ("src", "gates", "waivers"):
        shutil.copytree(HERE / d, old / d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("docling.json"))
    for f in (HERE / "docs.json", HERE / "corpus.json", RAG / "hr_list.json", RAG / "hr_registry.json"):
        shutil.copy(f, old / f.name)
    for f in INDEXES:
        (old / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAG / f, old / f)
    save(old / "tables.json", table_prints())
    save(old / "checks.json", checks(a.work / "logs/before", skip=a.skip))
    save(old / "state.json", {"pdf": pdf, "index_sha256": {**{f: sha(RAG / f) for f in INDEXES}, "hr_registry.json": sha(RAG / "hr_registry.json")}})
    print(f"換版前狀態 → {old}")


def step_register(a) -> None:
    diff = need(a.work, "diff.json", "diff")
    book, man = load(HERE / "docs.json"), load(HERE / "corpus.json")
    for d, c in diff["docs"].items():
        if c["status"] != "有新版":
            continue
        n = Path(c["new_pdf"])
        if sha(n) != c["new_sha256"]:
            stop(f"{n} 在比對之後變了，重跑 diff")
        if os.path.relpath(n, RAG).startswith(".."):
            stop(f"{n} 不在這個 checkout 裡，合併後路徑會失效；照準備第 3 步建連結，用連結的路徑重跑 diff")
        path = Path(os.path.relpath(n, HERE)).as_posix()
        book["docs"][d].update(source_pdf=path, pdf_sha256=c["new_sha256"], pages=c["pages"][1])
        e = next(x for x in man["documents"] if x["doc_id"] == d)
        e.update(source_pdf=path, pdf_sha256=c["new_sha256"])
        print(f"{d}: 已登記 {n.name}。corpus.json 的 version 現在是 {e['version']}，對照新版頁尾與修訂紀錄，要改就手動改"
              f"（改了會換掉這本全部的 chunk id）：{'｜'.join(c['running']['added'][:3]) or '頁首頁尾沒變'}")
    save(HERE / "docs.json", book)
    save(HERE / "corpus.json", man)


def changed_docs(work: Path) -> list[str]:
    return [d for d, c in need(work, "diff.json", "diff")["docs"].items() if c["status"] == "有新版"]


def step_gates(a) -> None:
    ds = a.docs or changed_docs(a.work)
    for d in ds:  # one at a time: docling needs about 2 GB
        r = subprocess.run([str(VENV), "corpus_v3/gen_gates.py", d], cwd=RAG, env=env(), capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode or "SKIP" in r.stdout:  # gen_gates exits 0 on a PDF it does not know
            stop(f"{d} 的版面檔沒有重建：{r.stderr[-400:]}")
        figs = lambda root: {f["id"]: (int(p), f["raster"], [round(x) for x in f["bbox"]]) for p, g in
                             load(root / f"gates/{d}/figures.json")["pages"].items() for f in g["figures"]}
        x, y = figs(a.work / "old"), figs(HERE)
        print(f"  圖：不變 {sum(x.get(k) == v for k, v in y.items())}，新增 {sorted(y.keys() - x.keys())}，消失 {sorted(x.keys() - y.keys())}，"
              f"框或類型改變 {sorted(k for k in x.keys() & y.keys() if x[k] != y[k])}（圖區塊與 read2 要重對）")


def draft(text: str, new_pages: dict) -> tuple[str, dict]:
    """The old source with its pages in the new order: whole moved pages renumbered, a page made of several old ones left
    with the main one. todo: what the cleaning has to do per page."""
    old, out, todo = src_pages(text), [], {}
    for p, e in new_pages.items():
        q = (e["from"] or [None])[0]
        body = old.get(q, "\n")
        out.append(f"<!-- page {p} -->\n" + re.sub(rf"(<!-- fig doc_id=\S+ page=){q} id=p{q}-", rf"\g<1>{p} id=p{p}-", body))
        why = {"changed": "內容改變，照新版重寫", "reflow": "字相同但行或順序不同，對照頁面"}.get(e["state"], "")
        why += "；內容來自舊 p" + "、".join(map(str, e["from"])) if len(e["from"]) > 1 else ""
        why += "；看圖：影像不是逐點相同，圖裡的字不在文字層" if e.get("look") else ""
        if why:
            todo[p] = why.strip("；")
    return "".join(out), todo


def to_do(work: Path, d: str, c: dict) -> tuple[str, dict]:
    """draft() of one manual, with the running lines."""
    text, todo = draft((work / f"old/src/{d}.md").read_text("utf-8"), c["new_pages"])
    if c["running"]["added"]:
        todo["1"] = "；".join(filter(None, [todo.get("1"), "頁首頁尾變了，改 src 開頭的版次與日期"]))
    return text, todo


def step_draft(a) -> None:
    diff = need(a.work, "diff.json", "diff")
    todo = {}
    for d in a.docs or changed_docs(a.work):
        text, todo[d] = to_do(a.work, d, diff["docs"][d])
        save(a.work / f"draft/{d}.md", text)
        print(f"{d} → {a.work / f'draft/{d}.md'}；要處理 {len(todo[d])} 頁：", todo[d])
    save(a.work / "draft/todo.json", todo)


def unfinished(work: Path) -> dict:
    """What diff and draft left to a person and src shows no trace of: a page that still reads as the draft (a page to look
    at: whose figure blocks do), and every errata item no program can judge. A line names the PDF, so that a look at one
    edition does not answer for the next. pages_seen.json settles a line with a reason."""
    now, was = docs(), load(work / "old/docs.json")["docs"]
    diff = load(work / "diff.json") if (work / "diff.json").exists() else {"docs": {}, "errata": []}
    new = {d: c for d, c in diff["docs"].items() if c["status"] == "有新版"}
    tag = lambda d: f"{d}@{new[d]['new_sha256'][:8]}" if d in new else str(d)
    bad = [f"{d}: PDF 換了，但 diff.json 沒有這本的比對" for d, e in now.items() if d not in new and e["pdf_sha256"] != was.get(d, {}).get("pdf_sha256")]
    flat = lambda t: "".join(t.split())
    figs = lambda t: [flat(x) for x in re.findall(r"<!-- fig .*?<!-- /fig -->", t, re.S)]
    for d, c in new.items():
        if now[d]["pdf_sha256"] != c["new_sha256"]:
            bad.append(f"{tag(d)}: 登記的 PDF 不是比對的這一份")
            continue
        text, todo = to_do(work, d, c)
        x, y = src_pages(text), src_pages((HERE / f"src/{d}.md").read_text("utf-8"))
        for p, why in todo.items():
            old, src = x[int(p)], y.get(int(p), "")
            if flat(old) == flat(src) or c["new_pages"][p].get("look") and figs(old) == figs(src):
                bad.append(f"{tag(d)} p{p}: {why}")
    for x in diff["errata"]:
        if x["state"] == READ:
            at = "、".join(f"{tag(q['doc_id'])} p{q['page']}" for q in x["places"] if q.get("state", READ) == READ)
            bad.append(f"勘誤 {x['key']}（{at}）{x['item']}: 需人判讀")
    save(work / "pages_todo.json", [{"line": b, "why": ""} for b in bad])
    return {"exit": 0, "bad": bad, "said": f"列出要人看、src 沒有動過的 {len(bad)} 處", "seconds": 0}


def env() -> dict:
    return {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"DEXRAG_MVP": "3", "HF_HUB_OFFLINE": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def run(name: str, args: list, log: Path) -> dict:
    t = time.time()
    r = subprocess.run([str(x) for x in args], cwd=RAG, env=env(), capture_output=True, text=True)
    save(log / f"{name}.txt", r.stdout + r.stderr)
    return {"exit": r.returncode, "seconds": round(time.time() - t, 1), "out": r.stdout, "err": r.stderr[-600:]}


def chunk_changes(old: list, new: list) -> dict:
    """By chunk id and, because an id holds the version and the section number, by text."""
    a, b = {c["chunk_id"]: c for c in old}, {c["chunk_id"]: c for c in new}
    texts = {(c["doc_id"], c["text"]) for c in old}
    return {"added": sorted(b.keys() - a.keys()), "removed": sorted(a.keys() - b.keys()),
            "changed": sorted(k for k in a.keys() & b.keys() if a[k]["text"] != b[k]["text"]),
            "other_fields": sorted(k for k in a.keys() & b.keys() if a[k]["text"] == b[k]["text"] and
                                   {**a[k], "source_sha256": 0} != {**b[k], "source_sha256": 0}),
            "encode": [c["chunk_id"] for c in new if (c["doc_id"], c["text"]) not in texts], "total": [len(old), len(new)]}


TYPO = """import json, build_typo as b
data = json.loads(b.OUT.read_text("utf-8"))
data["words"] = " ".join(b.words())
b.OUT.write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\\n", "utf-8")"""


def step_rebuild(a) -> None:
    old, log, py = a.work / "old", a.work / "logs/rebuild", sys.executable
    need(a.work, "old/state.json", "snapshot")
    for d in ("index", "index_mvp3"):
        if (RAG / d).is_symlink():
            stop(f"{d} 是 symlink，重建會寫到別人的索引；先換成實體目錄")
    for d, e in docs().items():
        pdf = HERE / e["source_pdf"]
        if not pdf.exists() or sha(pdf) != e["pdf_sha256"]:
            stop(f"{d} 的 PDF 不在或與 docs.json 不同，先跑 swap.py register")
        if load(HERE / f"gates/{d}/layout.json")["pdf_sha256"] != e["pdf_sha256"]:
            stop(f"{d} 的版面檔是舊 PDF 的，先跑 swap.py gates")
        if len(src_pages((HERE / f"src/{d}.md").read_text("utf-8"))) != e["pages"]:
            stop(f"{d} 的 src 頁數不是 {e['pages']}，清理還沒做完")
    done, given = {}, inputs(a.work)
    for name, args in (("build", ["corpus_v3/build.py"]), ("ingest", ["ingest.py", "--manifest", "corpus_v3/corpus.json", "--out", "index_mvp3"]),
                       ("lookup", ["lookup_v3.py", "--build"]), ("spec", ["spec_v3.py", "--build"]), ("graph1", ["graph1.py", "--build"]),
                       ("graph_r", ["graph_r.py", "--build"]), ("graph_r2", ["graph_r2.py", "--build"]), ("cases", ["cases.py", "--build"])):
        done[name] = run(name, [py, *args], log)
        if done[name]["exit"]:
            stop(f"{name} 失敗：{done[name]['err']}（{log / f'{name}.txt'}）")
    if (RAG / "build_typo.py").exists() and (RAG / "typo.json").exists():  # its words come from the manuals, its sounds do not
        done["typo"] = run("typo", [py, "-c", TYPO], log)
        if done["typo"]["exit"]:
            stop(f"typo.json 沒有重建：{done['typo']['err']}")
    t = time.time()
    same_src = all(sha(p) == sha(HERE / "src" / p.name) for p in (old / "src").glob("*.md"))
    chunks = chunk_changes(rows(old / INDEXES[0]), rows(RAG / INDEXES[0]))
    answers = load(a.work / "hr_answers.json") if (a.work / "hr_answers.json").exists() else []
    tables = table_prints()
    before = load(old / "tables.json")
    data = load(old / "hr_list.json")
    data["entries"], lost, todo, wrong = carry(data["entries"], before, tables, answers)
    layout = [k for k in layout_keys() if k[0] in changed_docs(a.work)] if (a.work / "diff.json").exists() else []
    save(a.work / "hr_todo.json", {"wrong_answers": wrong, "lost": lost, "new_tables": [{**t, "rows": [x for _, x in t["rows"]]} for t in todo], "layout": layout})
    if not (todo or lost or wrong):
        data.update(chunks_sha256=sha(RAG / INDEXES[0]), src_sha256={p.stem: sha(p) for p in sorted((HERE / "src").glob("*.md"))},
                    pdf_sha256={d: x["pdf_sha256"] for d, x in sorted(docs().items())})
        (RAG / "hr_list.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
        done["hr"] = run("hr", [py, "build_hr.py"], log)
    size = lambda root, f: len(rows(root / f))
    out = {"src_unchanged": same_src, "chunks": chunks, "rows": {f: [size(old, f), size(RAG, f)] for f in INDEXES},
           "dropped_spec": len(rows(RAG / "index/spec_v3.dropped.jsonl")),
           "dropped_graph1": (re.findall(r"dropped (\d+)", done["graph1"]["out"]) or ["?"])[-1],
           "sha256": {f: sha(RAG / f) for f in INDEXES}, "inputs": given, "old_sha256": load(old / "state.json")["index_sha256"],
           "hr": {"ok": "hr" in done and not done["hr"]["exit"], "carried": len(data["entries"]), "lost": len(lost), "to_judge": len(todo), "wrong_answers": len(wrong), "layout": layout},
           "seconds": {**{k: v["seconds"] for k, v in done.items()}, "compare": round(time.time() - t, 1)}}
    save(a.work / "rebuild.json", out)
    md = ["# 重建結果", "", "| 檔案 | 舊筆數 | 新筆數 | sha256 |", "|---|---|---|---|",
          *(f"| {f} | {x} | {y} | {out['sha256'][f][:12]}{'（與換版前相同）' if out['sha256'][f] == out['old_sha256'][f] else ''} |" for f, (x, y) in out["rows"].items()),
          "", "錯字表 typo.json：" + ("已重建" if "typo" in done else "這個 checkout 沒有，略過"),
          "", f"丟棄（引文對不上新語料）：規格 {out['dropped_spec']}、圖譜 {out['dropped_graph1']}。",
          f"高風險附表：沿用 {len(data['entries'])} 筆，原表改變或消失、等人確認 {len(lost)} 筆，等人判讀的新表 {len(todo)} 張，不能用的答案 {len(wrong)} 筆"
          + (f"（`{a.work / 'hr_todo.json'}`，答案寫進 `hr_answers.json` 再跑一次 rebuild；在那之前 hr_registry.json 是舊的，服務會拒絕啟動）" if todo or lost or wrong else "，已重建") + "。",
          *(f"- 不能用的答案：{w['answer'].get('doc_id')} {w['answer'].get('title')}：{w['why']}" for w in wrong),
          *([f"hr.py 的 LAYOUT 寫死了改版手冊的表號與行號，人工核對：{layout}"] if layout else []),
          "", f"要重新編碼的段落：{len(chunks['encode'])}（全部 {chunks['total'][1]}）", "",
          *(x for k, zh in (("added", "新增"), ("removed", "刪除"), ("changed", "內容改變"), ("other_fields", "只有頁碼等欄位改變"))
            for x in [f"## {zh}（{len(chunks[k])}）", "", *(f"- {c}" for c in chunks[k]), ""])]
    save(a.work / "rebuild.md", "\n".join(md) + "\n")
    print("\n".join(md).split("\n## ")[0], "\n秒：", out["seconds"], f"\n→ {a.work / 'rebuild.md'}")
    if not out["hr"]["ok"]:
        sys.exit(2)


def step_pin(a) -> None:
    """What rebuild made, written where the test runner names its index. The GPU launcher's proof is written after the
    commit, by eval/flow1/data1_index_check.py --write."""
    built = rebuilt(a.work)
    if not built["hr"]["ok"]:
        stop("高風險附表還沒重建，先填 hr_answers.json 再跑 rebuild")
    text = (RAG / "run_tests.py").read_text("utf-8")
    new, n = re.subn(r'("(index(?:_mvp3)?/[\w.]+)":\s*)"[0-9a-f]{64}"', lambda m: f'{m[1]}"{sha(RAG / m[2])}"', text)
    if n != 2:
        stop(f"run_tests.py 的 INDEX_SHA 應有 2 筆，找到 {n} 筆；程式改過，手動更新")
    (RAG / "run_tests.py").write_text(new, "utf-8")
    print(f"run_tests.py 的 INDEX_SHA：{'沒變' if new == text else '已更新'}")


def layout_keys() -> list:
    sys.path.insert(0, str(RAG)) if str(RAG) not in sys.path else None
    import hr
    return [list(k) for k in hr.LAYOUT]


# ---------------------------------------------------------------- verify

def key_quotes() -> dict:
    """Quotations of the development questions that are not on their page of the source now. Some never were word for
    word (quoted from the PDF): only what the snapshot did not list is new."""
    pages, bad, n = {}, [], 0
    for name, q in question_sets():
        for path, d, ps, quote in cites(q):
            if quote and (HERE / f"src/{d}.md").exists():
                n += 1
                pages.setdefault(d, src_pages((HERE / f"src/{d}.md").read_text("utf-8")))
                if not any(printed_on(quote, pages[d].get(p)) for p in ps):
                    bad.append(f"{name} {q.get('id')} {path} {d} p{ps}: {quote[:80]}")
    return {"exit": 0, "bad": sorted(set(bad)), "said": f"引文 {n} 條，不在原頁 {len(bad)} 條"}


NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?!\w)|(?<![\w.])\d+(?:\.\d+)?(?=[A-Za-zΩ°℃µ%]+(?!\w))")


def number_gaps(page: str, running: str, src: str, raster: set[str]) -> str:
    """Whole numbers the PDF page prints more often than the source page, and those only the source has. verify.py's C4
    and C9 look for a number inside the page's text run together: 96 passes because the telephone number holds 9656."""
    count = lambda t: collections.Counter(NUMBER.findall(t))
    clean = re.sub(r"<!--(?!.*fig).*?-->", "", NOTE.sub("", src).replace("<br>", " "))
    figs = re.compile(r"<!-- fig .*? id=(\S+).*?-->\n(.*?)<!-- /fig -->", re.S)
    all_, body = figs.sub(r"\2", clean), figs.sub(lambda m: "" if m[1] in raster else m[2], clean)
    less, extra = count(page) - count(all_), sorted(count(body).keys() - count(page + "\n" + running).keys())
    show = lambda c: "、".join(f"{x}×{n}" for x, n in sorted(c.items()))
    return "；".join(filter(None, [less and f"頁面有、語料少 {show(less)}", extra and f"語料有、頁面沒有 {'、'.join(extra)}"]))


def numbers() -> dict:
    t, bad = time.time(), []
    for d, e in docs().items():
        lines, running, n = pdf_lines(HERE / e["source_pdf"])
        pages, src = collections.defaultdict(list), src_pages((HERE / f"src/{d}.md").read_text("utf-8"))
        for p, x in lines:
            pages[p].append(x)
        figs = load(HERE / f"gates/{d}/figures.json")["pages"]
        for p in range(1, n + 1):
            raster = {f["id"] for f in figs.get(str(p), {}).get("figures", []) if f["raster"]}
            if gap := number_gaps("\n".join(pages[p]), "\n".join(map(str, running)), src.get(p, ""), raster):
                bad.append(f"{d} p{p}: {gap}")
    return {"exit": 0, "bad": bad, "said": f"數字次數與頁面不同 {len(bad)} 頁", "seconds": round(time.time() - t, 1)}


def checks(log: Path, skip: list = ()) -> dict:
    """{name: {exit, seconds, said, bad: [failure lines]}} of the existing checks."""
    ds, py = list(docs()), sys.executable
    todo = {"verify": [py, "corpus_v3/verify.py"], "figcheck": [py, "corpus_v3/figcheck.py", *ds], "manual_fixes": [py, "corpus_v3/check_manual_fixes.py"],
            "page_conflicts": [py, "-m", "eval.fixround.conflicts", "check"], "lookup": [py, "lookup_v3.py"], "spec": [py, "spec_v3.py", "--test"],
            "high_risk": [py, "-c", "import hr; print(len(hr.load()['tabs']), 'tables')"]}
    out = {}
    for name, args in todo.items():
        if name in skip:
            out[name] = {"exit": None, "said": "未執行（--skip）", "bad": [], "seconds": 0}
            continue
        r = run(name, args, log)
        lines = r["out"].splitlines()
        if name == "verify":  # the C6 warnings fail it at all times: compare the lines, not the exit code
            bad, doc = [], ""
            for x in lines:
                doc = x.split(":")[0].removeprefix("FAIL ") if x.startswith(("FAIL", "PASS")) else doc
                if re.match(r"  C\d+ ", x):
                    bad.append(f"{doc}: {x.strip()}")
            said = f"PASS {sum(x.startswith('PASS') for x in lines)}、FAIL {sum(x.startswith('FAIL') for x in lines)}"
        else:
            bad = lines if name == "figcheck" else [x for x in lines if x.startswith(("MISS", "EXTRA"))]
            said = (lines or [""])[-1]
        if r["exit"] and not bad:  # it stopped without a failure line of its own
            bad = ((r["out"] + r["err"]).strip().splitlines() or [f"exit {r['exit']}"])[-1:]
        out[name] = {"exit": r["exit"], "seconds": r["seconds"], "said": said[:160], "bad": bad}
        print(f"  {name}: exit {r['exit']}，{r['seconds']} 秒，{said[:100]}", flush=True)
    t = time.time()
    out["answer_keys"] = {**key_quotes(), "seconds": round(time.time() - t, 1)}
    print("  answer_keys:", out["answer_keys"]["said"], flush=True)
    out["numbers"] = numbers()
    print("  numbers:", out["numbers"]["said"], flush=True)
    if "replay" not in skip:
        out["replay"] = replay(log)
        print("  replay:", out["replay"]["said"], flush=True)
    return out


def replay(log: Path) -> dict:
    """Stored model replies of GPU run 2 through today's code and THIS index (the script's own default is cand3)."""
    ms, dest = sorted(Path(RUN2).glob("*/matrix.jsonl")), log / "replay"
    if not ms:
        return {"exit": None, "said": f"未執行：{RUN2} 沒有存檔", "bad": [], "seconds": 0}
    shutil.rmtree(dest, ignore_errors=True)
    r = run("replay", [VENV, "-m", "eval.replay.replay", "--matrix", *ms, "--think", "off", "--dry-check", "--index-root", RAG, "--out", dest], log)
    issues = rows(dest / "issues.jsonl") if (dest / "issues.jsonl").exists() else []
    bad = sorted({f"{x.get('id')}: {x.get('reason') or x.get('kind') or x.get('status') or ''}"[:160] for x in issues})
    n = sum(len(rows(m)) for m in ms)
    return {"exit": r["exit"], "seconds": r["seconds"], "said": f"{n} 題，與存檔不一致 {len(bad)} 題", "bad": bad or ([r["err"][-200:]] if r["exit"] and not issues else [])}


def tests(log: Path, lock: Path | None = None) -> dict:
    """The full test runner (run_tests.py --compare, docs/testing/README.md); it belongs to another piece of work."""
    if not (RAG / "run_tests.py").exists():
        return {"exit": None, "said": "未執行：run_tests.py 不在這個 checkout", "bad": [], "seconds": 0}
    r = run("tests", [VENV, "run_tests.py", "--compare", "docs/testing/baseline.json", *(["--lock", lock] if lock else [])], log)
    if r["exit"] == 2:
        return {"exit": None, "said": "未執行：run_tests.py 不認得這份索引，先跑 swap.py pin", "bad": [], "seconds": r["seconds"]}
    return {"exit": r["exit"], "seconds": r["seconds"], "said": next((x for x in r["out"].splitlines() if x.startswith("{'passed'")), "")[:160], "bad": r["out"].split("與基準比對")[-1].splitlines()[1:] or [r["err"]] if r["exit"] else []}


def step_verify(a) -> None:
    built = rebuilt(a.work)
    before = load(a.work / "old/checks.json")
    now = checks(a.work / "logs/after", skip=a.skip)
    now["tests"] = tests(a.work / "logs/after", a.lock) if "tests" not in a.skip else {"exit": None, "said": "未執行（--skip）", "bad": [], "seconds": 0}
    now["pages"] = unfinished(a.work)
    for k in ("numbers", "pages"):
        f = a.work / f"{k}_seen.json"
        seen = {x["line"] for x in load(f) if x.get("why")} if f.exists() else set()
        now[k]["seen"] = [b for b in now[k]["bad"] if b in seen]
        now[k]["bad"] = [b for b in now[k]["bad"] if b not in seen]
    page, code = verdict(before, now, built["hr"]["ok"])
    save(a.work / "verify.json", now)
    save(a.work / "verify.md", page)
    print(page, f"\n→ {a.work / 'verify.md'}")
    sys.exit(code)


def verdict(before: dict, now: dict, hr_ok: bool) -> tuple[str, int]:
    """(page, exit code): 1 when a check fails in a way it did not before the swap, 3 when none does but one did not run."""
    md, more, red = ["# 換版驗證", "", "| 檢查 | 結果 | 換版前就有的問題 | 新增的問題 | 秒 |", "|---|---|---|---|---|"], [], not hr_ok
    for k, x in now.items():
        was = before.get(k, {})
        fresh = [b for b in x["bad"] if b not in was.get("bad", [])]
        if x["exit"] and k in before and was["exit"] == 0 and not fresh:
            fresh = [f"換版前 exit 0，現在 exit {x['exit']}"]
        red = red or bool(fresh)
        x["said"] += f"，人看過 {len(x['seen'])} 處" if x.get("seen") else ""
        md.append(f"| {k} | {x['said'].replace('|', '/')} | {len(set(x['bad']) & set(was.get('bad', [])))} | {len(fresh) if x['exit'] is not None else '未執行'} | {x['seconds']} |")
        more += [f"\n## {k}：新增的問題", "", *(f"- {b}" for b in fresh)] if fresh else []
    out = [k for k, x in now.items() if x["exit"] is None]
    md += ["", "結論：" + ("有新增問題，不能換上" if red else "驗證不完整" if out else "沒有新增問題") + ("；高風險附表還沒重建" if not hr_ok else "")
           + (f"；未執行 {'、'.join(out)}" if out else "") + "。", "這些檢查只在本機跑，不含 GPU 上的檢索與回答。"]
    return "\n".join(md + more) + "\n", 1 if red else 3 if out else 0


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["snapshot", "diff", "impact", "register", "gates", "draft", "rebuild", "pin", "verify"])
    p.add_argument("docs", nargs="*", help="diff, gates, draft: only these doc_ids")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--new", type=Path, help="diff: folder with the new PDFs")
    p.add_argument("--pair", action="append", default=[], metavar="DOC_ID=PDF", help="diff: a new file whose name does not tell")
    p.add_argument("--errata", type=Path, default=ERRATA, help="diff: rows.json of the errata workbook")
    p.add_argument("--xlsx", type=Path, help="diff: the errata workbook engineering sent back")
    p.add_argument("--skip", action="append", default=[], help="snapshot, verify: leave out one check")
    p.add_argument("--lock", type=Path, help="verify: flock file for the test files that load a model, on a machine with other work")
    a = p.parse_args()
    a.work = a.work.resolve()
    if a.step in WRITES and RAG.resolve() == MAIN.resolve():
        stop(f"{RAG} 是正式目錄，{a.step} 會改寫語料與索引；照 docs/MANUAL-SWAP.md 開 worktree 做")
    if a.step == "diff" and not a.new:
        p.error("diff needs --new")
    t = time.time()
    try:
        globals()[f"step_{a.step}"](a)
    finally:
        print(f"[{a.step} {time.time() - t:.1f} 秒]")


if __name__ == "__main__":
    main()

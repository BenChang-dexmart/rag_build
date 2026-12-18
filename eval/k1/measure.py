"""DEXRAG_MVP=3 python -m eval.k1.measure --work NEW_DIR [--pytest BEFORE AFTER]
Replays the stored e1 run with the K1 switch off and on (CPU only) and writes result.json and result.md."""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

os.environ.update(DEXRAG_EVCTX="1", DEXRAG_TWIN="0", DEXRAG_HR="0", DEXRAG_EVQUOTE="1")
import hr
import infer_scope
import mvp4
import scope
from eval.run2 import assemble

OUT = Path(__file__).parent
STORED = Path("/data/Dexmart/rag/gpu_job/e1/e1/replay/matrix.jsonl")
CHANGED = {"dc-004", "dn-024", "dsc-004", "dt-028", "mvp3-231", "g3d-021", "g4d-023"}
CELL = "number from an unquoted cell"

NOTES = """另外兩種同樣來自既有核對、對回後也適用的弱點（讀程式得知，沒有另外跑例子）：
- 沒有數字的錯句（把「不支援」寫成「支援」）：核對只看數字，對回後會保留。
- 句子的數字不在該列、但印在同手冊鄰近的行：對回後照原有流程（PH-6）仍可能保留。

## 實作選擇與修正

- 規格規則 5 只寫「欄名=值」段。實作更嚴：沒有欄名的格（例如列首的鍵）也算沒引用；欄名與表頭裡的數字也不算依據，
  除非題目寫過或被引的值裡有。全索引 1,053 個有綁定的列都套用，22 句沒有一句因此被刪。代價是正確句子若提到列首鍵的數字也會被刪。
- 帳跑出來之後修過一次（停止規則 1 允許的一輪）：全索引掃描找到 `DF14A-3P-1.25H` 的 1.25 被讀成十六進位 25H 而漏擋，
  已改並加測試。修改前後 K-1 至 K-6 的數字相同。
- 只有 `evidence_tables()` 綁定的表會對回；表頭正常的表（含 Lookup 列自己的「欄名=值」行）不對回，照舊刪。
- K-7 的測試：實作前 8 failed、13 passed。先失敗的是 (a)、(b)、(c) 的表頭列版本、(f)、(h)；(c) 的欄名版本、(d)、(e)、(g)、(i)
  實作前就會過，因為舊程式把所有「欄名=值」引文都刪掉。實作後改了表頭列的測試資料與 (f) 的一段，(c) 改成斷言刪除原因是格級規則，
  並加 4 個測試（十六進位、1.25H、表頭正常的表、同一段對到內容不同的兩列）。
- K-8 的基準：規格寫 63 failed、24 errors；今天改動前實跑是 64、20。少的 4 個 error 是 `eval/run3/test_probe.py`，原因沒有查；
  `test_fact2_gpu.py` 的 deadline 測試改動前失敗、改動後通過，K1 沒有碰它。
- 伺服器的 `trace.dropped` 不記 `quote_shown`（`demo/server.py` 不在本單範圍）；原引文仍可從 `trace.llm_raw` 查到。"""


def read(path):
    return {x["id"]: x for x in map(json.loads, path.open(encoding="utf-8"))}


def replay(out, switch):
    env = os.environ | {"DEXRAG_MVP": "3", "DEXRAG_EVQUOTE": switch}
    subprocess.run([sys.executable, "-m", "eval.replay.replay", "--matrix", str(STORED), "--think", "off", "--dry-check",
                    "--index-root", ".", "--out", str(out)], env=env, check=True, stdout=subprocess.DEVNULL)
    return read(out / "matrix.jsonl"), json.loads((out / "summary.json").read_text())["ALL"]


def checked(row, question):
    """The stored raw reply through mvp4.answer: unlike the server's reply, its claims keep passage and quote_shown."""
    trace = row["fact"]["trace"]
    passages = hr.passages(trace["chunk_ids"])
    route = "s1" if "s1" in trace else "fact"
    return mvp4.answer({"question": question}, {"text": trace["llm_raw"]}, passages, route=route), passages, route


def sentences(stored, qs):
    """Every stored sentence dropped as "quote not in passage" whose quote has a 欄名=值 piece, and what it is now."""
    out, resolved = [], 0
    for i, row in stored.items():
        if "llm_raw" not in row["fact"]["trace"]:
            continue
        ans, _, route = checked(row, qs[i])
        now = ans["claims"] + ans["dropped"]
        resolved += sum("quote_shown" in x for x in now)
        for d in row["fact"]["trace"]["dropped"]:
            if d["reason"] != "quote not in passage" or "=" not in d["quote"]:
                continue
            x = next(x for x in now if x["text"] == d["text"] and x["passage"] == d["passage"]
                     and x.get("quote_shown", x["quote"]) == d["quote"])
            out.append(dict(id=i, route=route, text=d["text"], quote=d["quote"], cite=x.get("cite"),
                            source_row=x["quote"] if "quote_shown" in x else None, outcome=x.get("reason", "kept")))
    return out, resolved


def live_gate(row, question):
    """The replay compares S1 groups by sentence (run2_values); the server compares what the quoted rows print."""
    ans, passages, _ = checked(row, question)
    groups = list(dict.fromkeys(scope.passage_scope(p) for p in passages))
    return infer_scope.s1_reply(question, row["fact"]["trace"]["llm_raw"], ans, passages, groups)[1]


def probe():
    """Every bound row of the index, one cell quoted at a time, against a sentence with a number printed only in another
    cell of the row or in the header lines. 2 = 0002h is one value, so such a pair is left out."""
    n, through = Counter(), []
    value = lambda t: int(t[:-1], 16) if t[-1].lower() == "h" else t
    for c in hr.load()["chunks"].values():
        lines = c["text"].split("\n")
        for start, _, rows, bindings in mvp4.evidence_tables(lines):
            for k, (source, pairs) in bindings.items():
                for piece in filter(None, (x.strip() for x in mvp4.mvp_index.ws(pairs).split("；"))):
                    cells = [w for w in map(mvp4.mvp_index.ws, rows[k]) if piece.endswith("=" + w)]
                    mine = {value(t) for t in mvp4.NUM_RX.findall(" ".join(cells))}
                    for v in {*rows[k], lines[start], lines[source]}:
                        for t in set(mvp4.NUM_RX.findall(mvp4.mvp_index.ws(v))):
                            if value(t) in mine:
                                continue
                            claim = dict(passage=1, quote=piece, text=f"值為 {t}")
                            got = mvp4.check(claim, [c], "", route="fact")
                            n["resolved" if "quote_shown" in claim else "in_several_rows"] += 1
                            if not isinstance(got, str):
                                through.append([c["chunk_id"], piece, t])
    return dict(n, let_through=through)


def known_gaps():
    """Wrong sentences K1 keeps and the switch off drops; check() keeps each when the model quotes the row itself."""
    c = next(c for c in hr.load()["chunks"].values()
             if c["doc_id"] == "oms2-ss" and "| 45 for 10 sec | 60 for 5 sec |" in c["text"])
    raw = "| Maximum output current (rms) | A | 45 for 10 sec | 60 for 5 sec |"
    name = "OMS2C-N015RE<br>OMS2E-N015RE"
    out = []
    for what, shown, text in (
            ("型號（欄名）寫錯", name + "=45 for 10 sec", "OMS2C-N030RE 的最大輸出電流為 45 A，持續 10 秒"),
            ("引了兩格，值對調", name + "=45 for 10 sec；" + name.replace("015", "030") + "=60 for 5 sec",
             "OMS2C-N015RE 的最大輸出電流為 60 A，持續 5 秒"),
            ("項目或單位寫錯", name + "=45 for 10 sec", "OMS2C-N015RE 的額定電壓為 45 V")):
        result = {}
        for key, quote in (("shown", shown), ("raw", raw)):
            got = mvp4.check(dict(passage=1, quote=quote, text=text), [c], "", route="fact")
            result[key] = got if isinstance(got, str) else "kept"
        with patch.dict(os.environ, DEXRAG_EVQUOTE="0"):
            got = mvp4.check(dict(passage=1, quote=shown, text=text), [c], "", route="fact")
            result["off"] = got if isinstance(got, str) else "kept"
        out.append(dict(kind=what, quote=shown, text=text, **result))
    return out


def own_tests():
    """The last line of this directory's test run, e.g. "25 passed in 0.9s"."""
    env = os.environ | {"DEXRAG_MVP": "3", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONPATH": "/usr/lib/python3/dist-packages"}
    got = subprocess.run([sys.executable, "-m", "pytest", "eval/k1", "-q", "--tb=no"], env=env, capture_output=True, text=True)
    return got.stdout.strip().splitlines()[-1], got.returncode == 0


def failures(path):
    return {re.sub(r" - .*", "", x) for x in path.read_text("utf-8").splitlines() if x.startswith(("FAILED ", "ERROR "))}


def report(r):
    k, show = r["acceptance"], lambda x: json.dumps(x, ensure_ascii=False)
    cell = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
    lines = ["# K1 引文對回原列：結果", "",
             "全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果。開關 `DEXRAG_EVQUOTE`，預設關。", "",
             "## 驗收", "", "| # | 結果 | 量到 | 登記 |", "|---|---|---|---|"]
    lines += [f"| {n} | {'過' if v['ok'] else '不過'} | {cell(show(v['measured']))} | {cell(show(v['registered']))} |"
              for n, v in sorted(k.items())]
    lines += ["", "K-4 的 `live_gate` 是用伺服器現行的 `s1_values`（比對引文列印出的值）重算；重放程式用的是 run2 的舊比法。", "",
              "## 存檔 22 句", "", "| 題號 | 路徑 | 句子 | 模型原引文 | 來源列 | 結果 |", "|---|---|---|---|---|---|"]
    lines += ["| " + " | ".join(cell(x) for x in (
        x["id"], x["route"], x["text"], x["quote"], x["source_row"] or "沒有對回",
        "保留，" + x["cite"][0] + " p" + str(x["cite"][1]) if x["outcome"] == "kept" else "刪：" + x["outcome"])) + " |"
        for x in r["sentences"]]
    n = r["probe"]
    lines += ["", "被格級規則刪掉的句子：" + ("；".join(x["text"] for x in r["sentences"] if x["outcome"] == CELL) or "0 句") + "。", "",
              "## 找漏洞", "",
              f"全索引掃描：每個有「欄名=值」行的列，一次只引一格，句子寫同列其他格或表頭才有的數字。對回 {n['resolved']} 次，"
              f"放行 {len(n['let_through'])} 次；另有 {n['in_several_rows']} 次同一段印在內容不同的多列，不對回，照舊刪。", "",
              "「放行 0 次」只算純數字。含數字的代號（例如 X15、Y1）不在格級規則內：審查者另外量到，句子寫同列沒引用的格裡的代號，"
              "1,320 次放行 1,065 次；直接引原列時現行 `check()` 也放行。這兩個數字是審查者量的，本腳本沒有重算。", "",
              "**K1 新增的放行**（下表都實際跑過）：開關關時這三種錯句都被刪，開了就會送到客戶。模型直接引原列時，現行 `check()` 也放行，"
              "所以這是把既有弱點擴到「欄名=值」引文。規格沒有要求擋，我沒有自行加規則；第二種（兩格的值對調）最需要 PM 在 `h1-freeze` "
              "前決定，要擋得核對「哪個值屬於哪個欄名」。存檔 22 句都沒有這種錯，盲評這 22 句測不到它。", "",
              "| 類型 | 引文 | 錯句 | 開關關 | K1 | 直接引原列 |", "|---|---|---|---|---|---|"]
    lines += [f"| {x['kind']} | {cell(x['quote'])} | {x['text']} | {x['off']} | {x['shown']} | {x['raw']} |" for x in r["known_gaps"]]
    lines += ["", NOTES, "", "## 7 題新舊回覆", ""]
    for i, x in r["replies"].items():
        lines += [f"### {i}", "", "問題：" + x["question"], "", "舊：", "", "```", x["old"], "```", "", "新：", "", "```", x["new"], "```", ""]
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--pytest", type=Path, nargs=2)
    args = parser.parse_args()
    stored = read(STORED)
    qs = assemble.questions([assemble.ROOT / p for p in assemble.QUESTION_FILES])
    off, off_sum = replay(args.work / "off", "0")
    on, on_sum = replay(args.work / "on", "1")
    claims = lambda x: [(c["text"], c["quote"], tuple(c["pages"])) for c in x["fact"]["claims"]]
    changed = {i for i in stored if on[i]["reply"]["reply"] != off[i]["reply"]["reply"] or claims(on[i]) != claims(off[i])
               or on[i]["reply"]["status"] != off[i]["reply"]["status"]}
    lost = [i for i in stored if Counter(claims(off[i])) - Counter(claims(on[i]))]
    status = {i: [off[i]["reply"]["status"], on[i]["reply"]["status"]] for i in sorted(stored)
              if off[i]["reply"]["status"] != on[i]["reply"]["status"]}
    s1 = {i: dict(gate=on[i]["fact"]["trace"]["gate"], live_gate=live_gate(stored[i], qs[i]),
                  claims=[len(claims(off[i])), len(claims(on[i]))]) for i in ("dn-024", "dsc-004")}
    hashed = [i for i, x in stored.items() if "llm_raw" in x["fact"]["trace"]]
    same_prompt = sum(on[i]["prompt_sha256"] == stored[i]["prompt_sha256"] for i in hashed)
    rows, resolved = sentences(stored, qs)
    routes = Counter(x["route"] for x in rows if x["source_row"])
    cell = [x for x in rows if x["outcome"] == CELL]
    kept = sum(x["outcome"] == "kept" for x in rows if x["source_row"])
    k = {
        "K-1": dict(measured={m: off_sum[m] for m in ("exact", "fact_exact")}, registered=dict(exact=728, fact_exact=716)),
        "K-2": dict(measured=dict(resolved=resolved, **routes, unresolved=sum(not x["source_row"] for x in rows)),
                    registered=dict(resolved=22, fact=10, s1=12, unresolved=0)),
        "K-3": dict(measured=sorted(changed), registered=sorted(CHANGED)),
        "K-4": dict(measured=dict(questions_losing_a_sentence=lost, status=status, s1=s1),
                    registered="只增不減；拒答→作答 5 題；dn-024、dsc-004 皆 s1_same、各 9 句"),
        "K-5": dict(measured=f"{same_prompt}/{len(hashed)}", registered="716/716"),
        "K-6": dict(measured=dict(kept=kept, dropped_by_cell_rule=len(cell)), registered="保留 22（線 ≥20）"),
    }
    k["K-1"]["ok"] = k["K-1"]["measured"] == k["K-1"]["registered"]
    k["K-2"]["ok"] = resolved >= 20 and len(rows) == 22
    k["K-3"]["ok"] = changed == CHANGED
    k["K-4"]["ok"] = (not lost and set(status) == CHANGED - set(s1) and all(v == ["abstain", "answer"] for v in status.values())
                      and all(x["gate"] == "s1_same" and x["claims"][1] == 9 for x in s1.values()))
    k["K-5"]["ok"] = same_prompt == len(hashed) == 716
    k["K-6"]["ok"] = kept >= 20
    tests, passed = own_tests()
    k["K-7"] = dict(measured=tests, registered="先寫會失敗的測試，(a)–(i) 全過", ok=passed)
    if args.pytest:
        before, after = map(failures, args.pytest)
        tail = [p.read_text("utf-8").strip().splitlines()[-1] for p in args.pytest]
        k["K-8"] = dict(measured=dict(before=tail[0], after=tail[1], new=sorted(after - before), gone=sorted(before - after),
                        new_against_h1_record=sorted(after - failures(OUT.parent / "h1/result.md"))),
                        registered="失敗清單不增加（規格寫 63 failed、24 errors）", ok=not after - before)
    result = dict(acceptance=k, sentences=rows, probe=probe(), known_gaps=known_gaps(),
                  replies={i: dict(question=qs[i], old=off[i]["reply"]["reply"], new=on[i]["reply"]["reply"]) for i in sorted(CHANGED)})
    (OUT / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "result.md").write_text(report(result), encoding="utf-8")
    print(json.dumps({n: (v["ok"], v["measured"]) for n, v in k.items()}, ensure_ascii=False, indent=1))
    print(json.dumps(dict(probe=result["probe"], known_gaps=result["known_gaps"]), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

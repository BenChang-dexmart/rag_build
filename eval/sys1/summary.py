#!/usr/bin/env python3
"""The report of one eval/sys1 session.   python3 eval/sys1/summary.py OUT      -> OUT/summary.json, OUT/summary.md, stdout

Exit 0 when all six groups have at least 40 answers and the stop was measured with 4 running and 4 waiting, else 1.
It states numbers; only what the brief fixes is marked as not met (mix-ups, internal errors, stop within 300 s, nothing lost)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from deploy.load import pct  # noqa: E402

GROUPS = ("c1_u1", "c1_u4", "c1_u8", "c4_u1", "c4_u4", "c4_u8")
# the brief's comparison; then the same against no concurrency at all (two runs, one question at a time)
PAIRS = (("c4_u1", "c4_u4"), ("c4_u1", "c4_u8"), ("c4_u1", "c1_u1"))
NEED = 40


def rows(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()] if p.exists() else []


def load(p: Path) -> dict:
    return json.loads(p.read_text("utf-8")) if p.exists() else {}


def group(rs: list[dict]) -> dict:
    ok = [r for r in rs if r["code"] == 200]
    wall = [r["wall_s"] for r in ok]
    internal = [r for r in rs if r["status"] == "error_internal" or r["code"] == 500]
    return {"asked": len(rs), "answered": len(ok), "p50_s": pct(wall, .5), "p95_s": pct(wall, .95), "max_s": max(wall, default=None),
            "p95_with_busy_retries_s": pct([r["with_retries_s"] for r in ok], .95),
            "mixups": sum(r["mixup"] for r in rs), "error_internal": len(internal),
            "other_failures": {r["id"]: r["status"] for r in rs if r["code"] != 200 and r not in internal},
            "rejected_busy": sum(r["busy"] for r in rs)}


def compare(a: list[dict], b: list[dict]) -> dict:
    """Word for word: what the asker reads (reply, claims with their quotes and pages). Another evidence list means the
    retrieval gave something else; the same evidence with other words means the model did."""
    a, b = ({r["id"]: r for r in x if r["code"] == 200} for x in (a, b))
    both = sorted(a.keys() & b.keys())
    text = lambda r: (r["status"], r["reply"], r["claims"])  # noqa: E731
    known = [i for i in both if a[i].get("chunk_ids") is not None and b[i].get("chunk_ids") is not None]
    evidence = [i for i in known if a[i]["chunk_ids"] != b[i]["chunk_ids"]]
    return {"compared": len(both), "different": [i for i in both if text(a[i]) != text(b[i])],
            "different_evidence": evidence, "evidence_unknown": sorted(set(both) - set(known))}


def gpu_peak(p: Path) -> dict:
    out = {}
    for line in p.read_text().splitlines() if p.exists() else []:
        x = line.split(",")
        if len(x) == 3 and x[2].isdigit():
            out[x[1]] = max(out.get(x[1], 0), int(x[2]))
    return {"peak_mib": max(out.values(), default=None), "by_phase": out}


def summarise(out: Path) -> dict:
    data = {g: rows(out / "groups" / f"{g}.jsonl") for g in GROUPS}
    s = {"session": load(out / "session.json"), "groups": {g: group(r) for g, r in data.items() if r},
         "pairs": {f"{a} / {b}": compare(data[a], data[b]) for a, b in PAIRS if data[a] and data[b]},
         "gpu": gpu_peak(out / "gpumem.csv"), "stop": load(out / "stop" / "result.json")}
    stop, bad, gaps = s["stop"], [], []
    for g in GROUPS:
        x = s["groups"].get(g)
        if not x or x["answered"] < NEED:
            gaps.append(f"{g}：完成 {x['answered'] if x else 0} 題，少於 {NEED}")
        if died := load(out / g / "result.json").get("users_died"):
            gaps.append(f"{g}：有 {len(died)} 位使用者中途中斷")
        if x and (x["mixups"] or x["error_internal"]):
            bad.append(f"{g}：混題 {x['mixups']}、內部錯誤 {x['error_internal']}")
    first = " / ".join(PAIRS[0])
    if first not in s["pairs"]:
        gaps.append("單人與 4 人同時的回覆沒有比對")
    elif s["pairs"][first]["different_evidence"]:
        bad.append(f"單人與 4 人同時的檢索證據不同：{'、'.join(s['pairs'][first]['different_evidence'])}")
    if not stop or stop["unfinished_at_stop"] != 8 or stop["queued_at_stop"] != 4:
        gaps.append("停止服務沒有在「4 題執行、4 題排隊」時量到")
    if stop and (stop["stop_s"] > 300 or stop["lost"] or stop["without_log_record"] or stop["unit_result"] != "success"):
        bad.append(f"停止服務：{stop['stop_s']} 秒、遺失 {stop['lost']} 題、缺紀錄 {stop['without_log_record']} 題、systemd 結果 {stop['unit_result']}")
    return s | {"not_met": bad, "not_measured": gaps}


def markdown(s: dict) -> str:
    num = lambda v: "—" if v is None else f"{v:.1f}"  # noqa: E731
    md = [f"# 同時回答 4 題：真主機結果（commit {str(s['session'].get('commit'))[:7]}）", "",
          "| 同時數 | 人數 | 完成 | p50 秒 | p95 秒 | 最長秒 | 含忙線重試 p95 | 混題 | 內部錯誤 | 其他失敗 | 忙線次數 |", "|" + "---|" * 11]
    for g, x in s["groups"].items():
        md.append(f"| {g[1]} | {g[4:]} | {x['answered']}/{x['asked']} | {num(x['p50_s'])} | {num(x['p95_s'])} | {num(x['max_s'])} | "
                  f"{num(x['p95_with_busy_retries_s'])} | {x['mixups']} | {x['error_internal']} | {len(x['other_failures'])} | {x['rejected_busy']} |")
    md += ["", "| 逐字比對 | 比對題數 | 不同題數 | 題號 | 其中檢索證據不同 |", "|---|---|---|---|---|"]
    for k, x in s["pairs"].items():
        md.append(f"| {k} | {x['compared']} | {len(x['different'])} | {'、'.join(x['different']) or '—'} | "
                  f"{'、'.join(x['different_evidence']) or '—'}{'（證據未知 ' + str(len(x['evidence_unknown'])) + ' 題）' if x['evidence_unknown'] else ''} |")
    st = s["stop"]
    md += ["", "`c4_u1`＝同時數 4、單人逐題；`c4_u1 / c1_u1` 兩邊都沒有同時作答，是模型自己的差異。", "",
           f"- 顯存尖峰：{s['gpu']['peak_mib']} MiB（每秒取樣）；各階段 {json.dumps(s['gpu']['by_phase'])}",
           f"- 停止服務：{st['stop_s']} 秒，停止時未完成 {st['unfinished_at_stop']} 題（排隊 {st['queued_at_stop']}），答完 {st['answered']}，"
           f"遺失 {st['lost']}，缺紀錄 {st['without_log_record']}，systemd 結果 {st['unit_result']}" if st else "- 停止服務：沒有量到",
           f"- 不符合：{'；'.join(s['not_met']) or '無'}", f"- 沒量到：{'；'.join(s['not_measured']) or '無'}", "",
           "| 階段 | 狀態 | 分鐘 |", "|---|---|---|"]
    md += [f"| {k} | {v['state']} | {v.get('minutes', '—')} |" for k, v in s["session"].get("phases", {}).items()]
    return "\n".join(md) + "\n"


def main() -> int:
    out = Path(sys.argv[1])
    s = summarise(out)
    (out / "summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (out / "summary.md").write_text(markdown(s), "utf-8")
    print(markdown(s))
    return 1 if s["not_measured"] else 0


if __name__ == "__main__":
    sys.exit(main())

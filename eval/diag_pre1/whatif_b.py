"""What-if, in memory only (no product file is changed): would the three B-class candidate rules keep the recorded
dropped claims? Each rule is simulated by rewriting the claim text the way the rule would read it, then calling the
unchanged mvp4.check:
  heading+question : a heading quote passes when every claim number is a heading number OR a number the question states
                     (simulated: digit runs the question prints are removed from the claim text before check)
  formula-paren    : 'R (a + b)' is read as the formula 'R = a + b' (simulated by inserting '=')
  hex-count        : a bare decimal n is supported by a hex literal of value n in the quote (02h -> 2)
                     (simulated: the decimal is rewritten as the quote's hex spelling)
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_b.py"""
import re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
from repro_b import passages, mvp4
from extract import outs, qs

def run(i, k, quote, text):
    ps = passages(i)
    p = outs[i]["fact"]["trace"]["dropped"][k]["passage"]
    return mvp4.check({"text": text, "passage": p, "quote": quote}, ps, qs[i]["question"])

def strip_q(i, text):
    qn = set(mvp4.DIGIT_RUN_RX.findall(qs[i]["question"]))
    return mvp4.DIGIT_RUN_RX.sub(lambda m: " " if m[0] in qn else m[0], text)

T = lambda i, k: outs[i]["fact"]["trace"]["dropped"][k]["text"]
print("heading+question")
for i, q in [("dp-062", "## 6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse"),
             ("dl-007", "## 3.8.2 設定點序列模式 (Change set immediately = 0) (目前僅支援兩個 Set-Points)")]:
    print(" ", i, "now:", run(i, 0, q, T(i, 0)), "| rule:", run(i, 0, q, strip_q(i, T(i, 0))),
          "| claim numbers", sorted(set(mvp4.DIGIT_RUN_RX.findall(T(i, 0)))), "heading numbers", sorted(mvp4.heading_numbers(q)))
print("formula-paren")
for k, q in [(0, "| 201h~27Fh<br>(200h+Node ID) | CiA301 | RPDO1 | Yes |"), (1, "| 081h~0FFh<br>(080h+Node ID) | CiA301 | Emergency 緊急報文 | Yes |")]:
    t = T("g3d-022", k)
    t2 = re.sub(r"(0x[0-9a-fA-F]+)\s*\((0x[0-9a-fA-F]+\s*\+\s*0x[0-9a-fA-F]+)\)", r"\1 = \2", t)
    print("  g3d-022", k, "now:", run("g3d-022", k, q, t), "| rule:", run("g3d-022", k, q, t2), "|", t2)
print("hex-count")
for i, k, q, sub in [("dl-003", 0, "| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |", ("map 2 個", "map 02h 個")),
                     ("dp-026", 0, "| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |", ("Subindex 1 ", "Subindex 01h ")),
                     ("dn-008", 0, "| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |", ("為 4 個", "為 04h 個")),
                     ("dn-008", 1, "| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |", ("為 2 個", "為 02h 個"))]:
    t = T(i, k)
    print(" ", i, k, "now:", run(i, k, q, t), "| rule:", run(i, k, q, t.replace(*sub)))

print("formula-paren precision spot check (mutated results / operands, '=' form as the rule would read them)")
q = "| 081h~0FFh<br>(080h+Node ID) | CiA301 | Emergency 緊急報文 | Yes |"
for t in ["Emergency (EMCY) 的 CAN-ID 為 0x086 = 0x080 + 0x05。", "Emergency (EMCY) 的 CAN-ID 為 0x095 = 0x090 + 0x05。",
          "Emergency (EMCY) 的 CAN-ID 為 0x085 = 0x080 + 0x05。"]:
    print("  ", t, "->", run("g3d-022", 1, q, "當 Node ID 為 0x05 時，" + t))

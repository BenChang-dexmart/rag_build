"""mvp3-098: which quote shapes of the cited Lookup row (passage 3, L04390) pass mvp4.check. The model's own quote is
not recorded; this shows that a verbatim row or cell passes and that the 欄名=值 pair line the prompt adds (mvp4.block,
model-only, prompt rule 8) or an English rendering of the zh row fails with the recorded reason.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/repro_mvp3_098.py"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
from repro_b import passages, mvp4
from extract import qs
ps = passages("mvp3-098")
claim = "On DEV, parameter 02-25 value 2 corresponds to the Wig-wag throttle type."
for q in ["2: Wig-wag", "| 02-25 | 油門類型 | 0218h | 3E18h | 0: Single-ended<br>1: Single-ended reverse<br>2: Wig-wag<br>3: Wig-wag reverse<br>4: Unipolar | 0 | C | S/D |",
          "描述=0: Single-ended<br>1: Single-ended reverse<br>2: Wig-wag<br>3: Wig-wag reverse<br>4: Unipolar",
          "02-25 Throttle type 2: Wig-wag", "| 02-25 | Throttle Type | 0218h | 3E18h |"]:
    print(repr(q[:70]), "->", mvp4.check({"text": claim, "passage": 3, "quote": q}, ps, qs["mvp3-098"]["question"]))
print("passage 3 block as the model saw it:\n" + mvp4.block(3, ps[2]))

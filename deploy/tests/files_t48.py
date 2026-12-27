"""The repository files a running t48 service opens: the real DemoEngine on CPU behind T48Pipeline, with a stand-in
encoder and reranker and engine_t48's schema-shaped LLM, asked through every route. Not collected by discover; test_pins
runs it in its own process (retrieve picks its index from DEXRAG_MVP at import). Synthetic questions.

  DEXRAG_MVP=3 <python with torch and the deploy packages> -m deploy.tests.files_t48
Prints one line: T48-FILES {"files": [...], "routes": [...]}"""
from __future__ import annotations

import json
import os
import sys

from deploy.config import REPO, T48, apply_env

OPENED: set[str] = set()
QUESTIONS = (("M1 的額定電流是多少？", None), ("EC550 的 CAN 鮑率怎麼設定？", None), ("站號怎麼設定？", None),
             ("M1 alarm 21 怎麼處理？", None), ("負載 10 kg 臂長 0.3 m 該選哪一顆？", None), ("這台馬達抖動怎麼辦", None),
             ("報價多少", None), ("What is the PDO mapping of EC550?", None),
             ("M1", {"pending": "額定轉矩是多少？", "candidates": ["m1"], "inferred": True}),
             ("EC550", {"pending": "過電流保護怎麼設定？", "inferred": False}))
CHAT = {"rows": [["Customer", "M1 的額定電流是多少？"], ["Service", "合成回覆"]], "latest": "合成回覆",
        "said": [["M1 的額定電流是多少？"] * 2], "last": "M1 的額定電流是多少？", "state": None, "asks": False, "open": 0}  # DEXRAG_TURN, as turn.chat makes it


def note(event: str, args: tuple) -> None:
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.path.abspath(os.fsdecode(args[0]))
        if p.startswith(f"{REPO}/") and "__pycache__" not in p:
            OPENED.add(p[len(str(REPO)) + 1:])


def main() -> None:
    sys.addaudithook(note)
    from deploy.tests.engine_t48 import StubLLM  # applies its own environment: the release's comes after it
    apply_env(T48["env"] | {"DEXRAG_DEVICE": "cpu"})
    import torch
    from deploy.worker import T48Pipeline
    from demo.server import DemoEngine

    def enc(text: str):
        g = torch.Generator().manual_seed(len(text))
        return torch.rand(1024, generator=g).tolist(), torch.rand(3, 1024, generator=g).half()
    stub, routes = StubLLM(), []
    try:
        engine = DemoEngine(device="cpu", enc=enc, sc=lambda pairs: [(float(len(d) % 97), 0.0) for _, d in pairs], llm_url=stub.url)
        pipe = T48Pipeline(engine, hr=True)
        for q, state, more in (*((q, state, {}) for q, state in QUESTIONS), ("那保護功能呢？", {"last": CHAT["last"]}, {"chat": CHAT}),
                               ("那保護功能呢？", {"last": CHAT["last"]}, {"chat": CHAT | {"whole": {"before": [[CHAT["last"], CHAT["latest"]]], "latest": "那保護功能呢？"}}})):  # DEXRAG_CHATWRITE
            out = pipe.run_request({"question": q, "state": state} | more)
            reply = out.get("reply") or {}
            routes.append([out.get("error_class"), reply.get("route"), reply.get("status"), (reply.get("flow") or {}).get("next")])
    finally:
        stub.close()
    print("T48-FILES " + json.dumps({"files": sorted(OPENED), "routes": routes}), flush=True)


if __name__ == "__main__":
    main()

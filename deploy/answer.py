"""Deploy-1 item 5 (contract only in 1a): answer mode through package.build -> a Generation-1 generator -> answer check.

Deploy-1 adds no retrieval, Gate, prompt or generation logic. Answer mode is enabled only when the release manifest names
a Generation-1 configuration whose MILESTONES Result says 「claude_2 ACCEPTED（待最終驗收）」 or PASSED, the device class
matches, and every flag that is on is ADOPTED (PIPELINE 追加 6). Otherwise the worker serves search mode with a banner.
Package-1 guards 3(a)-(d) run at worker start; a failure keeps answer mode off and every request is `refused_guard`.
"""
from __future__ import annotations

import json
import os
import platform
import re
from pathlib import Path

from deploy.config import REPO, write_private

MILESTONES = REPO / "docs" / "MILESTONES.md"
ACCEPT_MARKS = ("claude_2 ACCEPTED（待最終驗收）", "PASSED")
# PIPELINE 追加 6: a flag may be on only when its feature is ADOPTED. Gate-2 is DEV CANDIDATE (§八 2); Lookup-1 is not
# adopted. A release that adopts one must change this table (a new release, item 28).
ADOPTED = {"gate2": False, "lookup": False}
FALLBACK_BANNER = "回答模式未啟用（{reason}）；目前為搜尋模式"


def generation_status(config_name: str, text: str | None = None) -> str | None:
    """The acceptance mark of a Generation-1 configuration in MILESTONES: the mark must appear in the Generation-1
    section's Result together with the configuration name. None when absent."""
    text = MILESTONES.read_text("utf-8") if text is None else text
    m = re.search(r"^## Generation-1.*?$(.*?)(?=^## )", text, re.S | re.M)
    if not m:
        return None
    sec = m.group(1)
    res = re.search(r"^### Result\s*$(.*)", sec, re.S | re.M)
    if not res:
        return None
    # exact form only: a Result line "- `<config>`: <mark>" (backticked name, the mark right after the colon), so a
    # line that merely mentions the name and the mark ("not yet claude_2 ACCEPTED…") does not count
    for ln in res.group(1).splitlines():
        for mark in ACCEPT_MARKS:
            if re.fullmatch(r"\s*[-*]\s+`" + re.escape(config_name) + r"`\s*[:：]\s*" + re.escape(mark) + r"\s*(\(.*\)|（.*）)?\s*", ln):
                return mark
    return None


def device_class() -> str:
    """CPU model / RAM class / Intel iGPU presence. Answer mode refuses a release pinned to another device class."""
    cpu = "unknown"
    try:
        cpu = next(x.split(":", 1)[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name"))
    except (OSError, StopIteration):
        pass
    ram = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3)
    return f"{platform.machine()}|{cpu}|ram{ram}g|igpu:{'yes' if Path('/dev/dri/renderD128').exists() else 'no'}"


def answer_allowed(manifest: dict, dev_class: str | None = None, milestones_text: str | None = None) -> tuple[bool, str | None]:
    ans = manifest.get("answer")
    if manifest.get("mode") != "answer" or not ans:
        return False, "no_generation_config"
    for f, on in (manifest.get("flags") or {}).items():
        if on and not ADOPTED.get(f, False):
            return False, f"flag_not_adopted:{f}"
    if generation_status(ans["generation_config"], milestones_text) is None:
        return False, "generation_not_accepted"
    if ans.get("device_class") != (dev_class or device_class()):
        return False, "device_class_mismatch"
    return True, None


def guard_id(msg: str) -> str:
    m = re.search(r"\((3[a-d])\)", msg)
    return f"guard_{m[1]}" if m else "guard"


def run_guards(manifest: dict) -> dict:
    """Package-1 guards 3(a)-(d) on the inputs the manifest lists (item 28). Raises SystemExit on failure."""
    import package
    g = (manifest.get("answer") or {}).get("guard_inputs") or {}
    return package.guard(*(Path(g[k]) if g.get(k) else None for k in ("freeze", "result", "outputs")))


def stub_generator(view: dict) -> dict:
    """Test stub for 30(c): cites exactly the evidence it was given; no model, no text from outside answer_view."""
    return {"answer": "（stub）" + " ".join(f"[{c}]" for c in view["citations"]), "citations": list(view["citations"]),
            "model": "stub"}


class AnswerPipeline:
    mode = "answer"

    def __init__(self, backend, generator, gate2: bool, packages_dir: Path, classifier=None, amap: dict | None = None):
        self.backend, self.generator, self.gate2 = backend, generator, gate2
        self.packages, self.classifier, self.amap = packages_dir, classifier, amap or {}

    def warmup(self) -> None:
        pass

    def run(self, question: str, user_level: str) -> dict:
        import package
        from deploy import tiers
        p = package.build(question, self.backend, gate2=self.gate2)
        view = p["answer_view"]
        gen = self.generator(view)
        check = {"citations_subset": set(gen["citations"]) <= set(view["citations"])}  # D9 is Generation-1's; this is the id check
        if not check["citations_subset"]:
            raise ValueError("answer check: a citation outside the evidence")
        pid = p["trace"]["binding_sha256"]
        self.packages.mkdir(parents=True, exist_ok=True)
        write_private(self.packages / f"{pid}.json", json.dumps(p, ensure_ascii=False, sort_keys=True).encode())
        ev_levels = [tiers.doc_level(self.amap, e["doc_id"]) for e in view["evidence"]]
        rl = self.classifier.record_level(question, user_level, ev_levels) if self.classifier else max([user_level, *ev_levels])
        display = [{"rank": e["rank"], "title": e["title"], "section_path": e["section_path"], "pages": e["pages"],
                    "text": e["text"], "citation": e["chunk_id"]} for e in view["evidence"]]
        log = {"package_id": pid, "schema_version": p["schema_version"], "decision": view["decision"],
               "answer": gen["answer"], "citations": gen["citations"], "answer_check": check, "warnings": view["warnings"],
               "models": {"generator": gen.get("model"), "backend": self.backend.config()},
               "hits": [{"rank": e["rank"], "chunk_id": e["chunk_id"], "doc_id": e["doc_id"], "version": e["version"],
                         "pages": e["pages"], "section_key": (p["provenance"].get(e["chunk_id"]) or {}).get("section_key"),
                         "product_id": e["product_id"]} for e in view["evidence"]],
               "answer_products": view["products"], "route": p["trace"]["filtered"], "candidates": p["trace"]["filters"],
               "query_tokens": p["trace"]["normalized"]["query_tokens"]}
        return {"display": display, "answer": gen["answer"], "citations": gen["citations"], "log": log, "record_level": rl}


def rebind(record: dict, chunks_by_id: dict) -> str:
    """33(f): rebuild binding_sha256 from a logged request (question, route products, evidence ids) and the corpus."""
    import package
    ev = [{k: chunks_by_id[h["chunk_id"]].get(k) for k in package.BINDING_KEYS} for h in record["hits"]]
    return package.binding(record["question"], record["answer_products"], ev)

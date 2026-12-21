"""How a customer's spelling is read (asked.py), audit 2026-12-21 items 5, 9-17: the audit's inputs and the spellings
that must stay as they were."""
import json
import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("DEXRAG_MVP", "3")
import asked
import hr
import lookup_v3
import mvp4
import reason
import retrieve
import scope
import series_check
from demo import server

RULE = retrieve.Analyzer(retrieve.DEFAULT)
CHUNKS = {c["chunk_id"]: c for c in retrieve.load_chunks()}
ENGINE = SimpleNamespace(rule=RULE)


def exact(question):
    return mvp4.exact(question, RULE.route(question), [], CHUNKS)


# --- item 14 ---


# --- item 10 ---


# --- item 11 ---


# --- item 12 ---


# --- item 13 ---


# --- item 15 ---


# --- item 17 ---


# --- item 5 ---


# --- item 16 ---


# --- item 9 ---


if __name__ == "__main__":
    unittest.main()

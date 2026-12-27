"""Deploy-1 configuration: state root and fixed paths (items 2, 10, 16, 21b, 27, 28), defaults K9, service window (26)."""
from __future__ import annotations

import dataclasses
import datetime as dt
import errno
import hashlib
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent  # rag/
DEPLOY = REPO / "deploy"
ACCESS_LEVELS = DEPLOY / "access_levels.json"
TZ = ZoneInfo("Asia/Taipei")
LEVELS = ("L0", "L1", "L2", "L3", "L4")  # item 11: names are a proposal; only the order is used
STATUSES = ("ok", "error", "rejected_busy", "rejected_rate", "rejected_input", "refused_guard", "outside_hours",
            "refused_level")  # item 17; refused_level: Prod-1 item 4 (t48 serves L3 only)
# rejected_rate: per-user rate limit (item 6), HTTP 429; counted apart from rejected_busy (decision 16)
SEALED = ("holdout_v3", "holdout_v4", "holdout_v6", "holdout_v7", "gpu-sealed", "dexmart-rag-sealed")  # 30(g); Benchmark-8 = holdout_v7_* + the sealed dir; package.SEALED lacks holdout_v7 (reported, not edited)


# Prod-1 backend `t48` (items 2, 3, 6, 7, 8). The release pins these (deploy.release build --backend t48); a release
# field "t48" overrides them key by key, the tables `budget_s` and `env` too.
ENGINE_ENV_ABSENT = ("DEXRAG_REASON", "DEXRAG_REASON_THINK", "DEXRAG_GRAPH", "DEXRAG_GRAPH2", "DEXRAG_GRAPH2_FACT",
                     "DEXRAG_SIBLING", "DEXRAG_LOOKUP", "DEXRAG_FACT4_HEADING", "DEXRAG_FACT4_IDENTIFIER", "DEXRAG_QFILE",
                     "DEXRAG_SEALED_DIR", "DEXRAG_S1", "DEXRAG_ONESERIES", "DEXRAG_ROWNUM",
                     "DEXRAG_RRONCE", "DEXRAG_CASES", "DEXRAG_DETAIL", "DEXRAG_TURN", "DEXRAG_CHATWRITE", "DEXRAG_OWNWORDS", "DEXRAG_DOOR",
                     "DEXRAG_HRANSWER", "DEXRAG_AGAIN", "DEXRAG_STRICT", "DEXRAG_PAGELINE",
                     "DEXRAG_LOOKAGAIN", "DEXRAG_COMPLETE", "DEXRAG_SHOWROW", "DEXRAG_BEARING", "DEXRAG_SAYCOND", "DEXRAG_HELD",
                     "DEXRAG_READSEARCH", "DEXRAG_BACKCHECK", "DEXRAG_NOWABOUT", "DEXRAG_LANG", "DEXRAG_SHOWLINE", "DEXRAG_KEEP")  # item 8: every DEXRAG_* the
# engine reads, pinned absent unless set below (DEXRAG_S1 absent = the S1 gate on, the shipped setting since S4,
# 2026-12-09; mvp4.s1_on; DEXRAG_ONESERIES absent = W2 on, the shipped setting since Gate-4 prep, 2026-12-16,
# infer_scope.one_series_on; DEXRAG_ROWNUM absent = C row numbers off until GPU run 3 measures them, mvp4.rownum_on;
# DEXRAG_RRONCE absent = one rerank per search until the GPU host shows equal scores, infer_scope.rronce_on;
# DEXRAG_CASES absent = A2 off until eval/a2 is run and passed, mvp4.cases_on;
# DEXRAG_DETAIL absent = a question that is not found is not asked back for a detail or a mistyped word, off until the host has measured it, flow.needs_detail,
# demo/server.py ask_word;
# DEXRAG_TURN absent = what a further message asks is decided by the rules (demo/server.py _resolve), not by the model that reads the
# chat (turn.py), off until the host has measured it; read by the web process, turn_on;
# DEXRAG_CHATWRITE absent = an answer to a further message is written from the question DEXRAG_TURN makes of the chat, not from the chat
# itself, off until the host has measured it; read by the web process, chatwrite_on; without DEXRAG_TURN it does nothing;
# DEXRAG_OWNWORDS absent = a further message is searched with the model's question only and the writing step is not told which message of the
# customer it goes on from, off until the host has measured it, turn.own_on, demo/server.py own_passages; needs DEXRAG_CHATWRITE;
# DEXRAG_DOOR absent = what a message is, an accident, a wish for a person or a question for the manuals, is decided by the rules (desk.front), not
# by the model that reads the chat (door.py), off until the host has measured it; read by the web process, door_on;
# DEXRAG_HRANSWER absent = an answer on a DIP-switch, PDO-mapping or note table is replaced by the table and a person, off until the host has measured it, hr.answers;
# DEXRAG_AGAIN absent = a sentence whose number its quote does not print is left out for good, off until the host has measured the one
# call that lets the model write it again for the same quote, mvp4.again_on;
# DEXRAG_STRICT absent = a checked sentence is not compared with the connector over its row, a symbol's digits and the labels of
# its cell, off until the host has measured it, mvp4.checked_twice;
# DEXRAG_PAGELINE absent = an answer about voltage, current or wiring has no line that sends the reader to the page of the manual; read
# by the web process, pageline_on, desk.page_line;
# DEXRAG_LOOKAGAIN absent = a reply that says the passages have no answer stands, off until the host has measured the call that reads
# them again in another form and the short one that asks whether its sentences answer the question, look_again.py;
# DEXRAG_COMPLETE absent = a sentence stays as the model wrote it: no name beside a parameter number, no unit of a description, and with
# DEXRAG_CHATWRITE the earlier form of the reply, off until the host has measured it, mvp4.complete_on;
# DEXRAG_SHOWROW absent = an answer of which the check took every sentence away is "not found", off until the recorded replies have been
# judged; on, the reply is the row or line of the manual those sentences quote, show_row.py;
# DEXRAG_BEARING absent = the writing step is not told that a printed limit, value, setting or warning answers a may-I, same-or-not or
# what-happens question, off until the host has measured it, mvp4.bearing_on;
# DEXRAG_SAYCOND absent = the writing step is not told to say the condition its own quote prints, off until the host has measured it, mvp4.saycond_on;
# DEXRAG_LANG absent = each step tells the language of the reply from the question it has; on, it is decided once, reply_language.py, and
# the page and its forms follow it; off until the host has measured it; read by the web process, lang_on, which gives it to the worker with the request;
# DEXRAG_HELD absent = the steps behind the understanding step may decide otherwise than it did (the language of the reply, the question or the ask-back
# that waits, the product, a person), off until the host has measured it; read by the web process, held_on, turn.held; without DEXRAG_TURN it does little;
# DEXRAG_READSEARCH, DEXRAG_BACKCHECK, DEXRAG_NOWABOUT absent = the same step without the three trials of followups-spec.md, part 乙, each by itself: the writing step is told that
# our reading is only what was searched with; the model reads once more where its question goes back to an older product, axis or number; it is told what is spoken of;
# DEXRAG_SHOWLINE absent = nothing under an answer says what the place it quotes prints and the answer leaves out, off until the host has measured it, show_line.py;
# DEXRAG_KEEP absent = a message that goes on has only what its own search finds, and no protocol manual named before; a number is borrowed from the line that prints the
# quote; the series are asked for over an object only our reading has typed; off until the host has measured it; read by the web process too, keep_on, turn.keep)
# The one place that names the answer model of the service and of every GPU run: a key of llm1_host.MODELS (repo, revision,
# engine arguments). gpu_prod1.py, eval/run2/s5.py, gpu_flow1.sh, gpu_demo.sh and cloudtrial/pack.py read it; the rollback
# to "qwen3.8-27b-fp8" is this line only.
SERVICE_MODEL = "qwen3.8-27b-int4"
# The tier (llm1_host.tier_util) sizes vLLM's pool beside bge-m3 and the reranker on the 48 GB L40S; it belongs to the model's
# weights. The arithmetic is in eval/g5/README.md section 3. fp8: 45 left 1.65 GiB of KV cache, one full request needs 1.82.
TIER_GB = {"qwen3.8-27b-int4": 40, "qwen3.8-27b-fp8": 45.5, "qwen3.6-27b-int4": 40}
SERVICE_TIER_GB = TIER_GB[SERVICE_MODEL]
MAX_MODEL_LEN, MAX_NUM_SEQS = 24576, 8


def serve_flags(engine: dict) -> dict[str, str]:
    """The `engine` arguments of a llm1_host.MODELS entry as `vllm serve` flags; True is a flag without a value."""
    return {"--" + k.replace("_", "-"): "" if v is True else str(v) for k, v in engine.items()}


def vllm_args(revision: str, util: str, engine: dict) -> dict[str, str]:
    """`vllm_args` of a t48 configuration (install.sh writes them into the unit)."""
    return {"--revision": revision, "--tokenizer-revision": revision, "--seed": "0", "--generation-config": "vllm",
            "--max-model-len": str(MAX_MODEL_LEN), "--max-num-seqs": str(MAX_NUM_SEQS), "--gpu-memory-utilization": util,
            **serve_flags(engine)}


# Flow-1 item 7: no mode = auto (the engine picks the flow; it may escalate, so it gets the think budget);
# general / think stay as evaluation switches that force a path.
T48_MODES = ("auto", "general", "think")
T48 = {"queue_depth": 4, "concurrency": 1,  # concurrency: requests the worker runs at once; more wait in the queue
       "budget_s": {"auto": 240, "general": 60, "think": 240}, "max_chars": 500,  # 500 = demo/server.py MAX_QUESTION_CHARS
       # what a customer who wants a person may be told; None = not confirmed, not shown (desk.py)
       "contact": {"phone": None, "email": None, "hours": None, "reply_time": None},
       "state_max_bytes": 2048, "device": "cuda", "llm_model": None, "model_name": None,  # both required in a t48 release (manifest_t48)
       # item 8: the DEMO / Fact-4 baseline environment (gpu_demo.sh:6, demo_switch.py:197, test_fact4_gpu.py:143);
       # None = must be absent (the worker removes it)
       "env": {"DEXRAG_MVP": "3", "DEXRAG_TWIN": "0", "DEXRAG_ROUTE": "rule", "DEXRAG_DEVICE": "cuda",
               "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "VLLM_NO_USAGE_STATS": "1", "DO_NOT_TRACK": "1",
               "HF_HUB_DISABLE_TELEMETRY": "1",
               # H1 (fable-h1c.md section 4): evidence context, hand-off to a person, quotes traced to their evidence
               "DEXRAG_EVCTX": "1", "DEXRAG_HR": "1", "DEXRAG_EVQUOTE": "1",
               "DEXRAG_DESK": None,  # "1": the service desk in the web process (desk.py); None = off
               "DEXRAG_HUMAN_MAIL": None}  # "1", with the desk: a case goes to the company by mail (deploy/mail.py); None = off
              | dict.fromkeys(ENGINE_ENV_ABSENT)}


def t48_conf(release: dict) -> dict:
    """The release's t48 values over the defaults (nested tables merged key by key); refuses a table the service
    cannot run with (a mode without a budget, an engine not on index_mvp3)."""
    over = release.get("t48") or {}
    conf = T48 | over | {k: T48[k] | (over.get(k) or {}) for k in ("budget_s", "env", "contact")}
    bad = [m for m in T48_MODES if not (isinstance(conf["budget_s"].get(m), (int, float)) and conf["budget_s"][m] > 0)]
    if bad:
        raise SystemExit(f"t48 release: no budget for mode(s) {bad}; refusing to start")
    if conf["env"].get("DEXRAG_MVP") != "3":
        raise SystemExit("t48 release: DEXRAG_MVP must be 3 (the engine's index_mvp3); refusing to start")
    if type(conf["concurrency"]) is not int or conf["concurrency"] < 1:
        raise SystemExit("t48 release: concurrency must be a whole number of at least 1; refusing to start")
    if human_mail_on(conf) and not desk_on(conf):  # a case carries the conversation, which only the desk keeps
        raise SystemExit("t48 release: DEXRAG_HUMAN_MAIL needs DEXRAG_DESK=1; refusing to start")
    if turn_on(conf) and not desk_on(conf):  # the chat it reads is the desk's too
        raise SystemExit("t48 release: DEXRAG_TURN needs DEXRAG_DESK=1; refusing to start")
    if door_on(conf) and not desk_on(conf):  # its replies are the desk's
        raise SystemExit("t48 release: DEXRAG_DOOR needs DEXRAG_DESK=1; refusing to start")
    if chatwrite_on(conf) and (beside := [k for k in ("DEXRAG_CASES", "DEXRAG_AGAIN", "DEXRAG_ROWNUM") if conf["env"].get(k) == "1"]):
        raise SystemExit(f"t48 release: {', '.join(beside)} still read the question, not the chat of DEXRAG_CHATWRITE; refusing to start")
    if conf["env"].get("DEXRAG_OWNWORDS") == "1" and not chatwrite_on(conf):  # it adds to the chat the answer is written from
        raise SystemExit("t48 release: DEXRAG_OWNWORDS needs DEXRAG_TURN=1 and DEXRAG_CHATWRITE=1; refusing to start")
    if lang_on(conf) and not desk_on(conf):  # the replies it is decided for are laid out by the desk
        raise SystemExit("t48 release: DEXRAG_LANG needs DEXRAG_DESK=1; refusing to start")
    if pageline_on(conf) and not desk_on(conf):  # the line stands in the desk's layout
        raise SystemExit("t48 release: DEXRAG_PAGELINE needs DEXRAG_DESK=1; refusing to start")
    return conf


def hr_on(conf: dict) -> bool:
    """H1: this t48 release refers questions to a person (hr.py). The hand-off is in the flow entry only, so such a
    release accepts mode auto and nothing else."""
    return conf["env"].get("DEXRAG_HR") == "1"


def desk_on(conf: dict) -> bool:
    """The service desk (desk.py): the front door and the four-section layout."""
    return conf["env"].get("DEXRAG_DESK") == "1"


def human_mail_on(conf: dict) -> bool:
    """A question handed to a person is mailed to the company (deploy/mail.py) instead of waiting in the ticket queue."""
    return conf["env"].get("DEXRAG_HUMAN_MAIL") == "1"


def turn_on(conf: dict) -> bool:
    """What a further message asks is read from the whole chat by the model (turn.py)."""
    return conf["env"].get("DEXRAG_TURN") == "1"


def chatwrite_on(conf: dict) -> bool:
    """An answer to a further message is written from the whole chat, with what turn.py makes of it as our reading beside it (turn.Talk)."""
    return turn_on(conf) and conf["env"].get("DEXRAG_CHATWRITE") == "1"


def held_on(conf: dict) -> bool:
    """What the understanding step made of the chat holds in every step behind it (docs/briefs/2026-12-26/followups-spec.md, part 甲)."""
    return conf["env"].get("DEXRAG_HELD") == "1"


def nowabout_on(conf: dict) -> bool:
    """The understanding step is told what the chat is about now, by its own newest reading (followups-spec.md, part 乙, 3)."""
    return conf["env"].get("DEXRAG_NOWABOUT") == "1"


def keep_on(conf: dict) -> bool:
    """A message that goes on keeps what the last answer was cited from and the protocol manual the customer named (swarm15-spec.md, K; turn.keep)."""
    return conf["env"].get("DEXRAG_KEEP") == "1"


def door_on(conf: dict) -> bool:
    """What a message is, an accident, a wish for a person or a question for the manuals, is read from the whole chat by the model (door.py)."""
    return conf["env"].get("DEXRAG_DOOR") == "1"


def lang_on(conf: dict) -> bool:
    """The language of the whole reply is decided once, from what the customer typed and wished for (reply_language.py, wish.py); the page follows it."""
    return conf["env"].get("DEXRAG_LANG") == "1"


def pageline_on(conf: dict) -> bool:
    """An answer about voltage, current or wiring is followed by one line that names the page to compare with (desk.page_line)."""
    return conf["env"].get("DEXRAG_PAGELINE") == "1"


def apply_env(env: dict) -> None:
    """Set the pinned engine environment; a None value removes the variable."""
    for k, v in env.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def level_rank(level: str) -> int:
    return LEVELS.index(level)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256_obj(obj) -> str:
    return hashlib.sha256(canon(obj)).hexdigest()


class StateRootRefused(SystemExit):
    pass


def inside_git_tree(path: Path) -> Path | None:
    """The work tree that contains `path` (an existing `.git` dir or file in it or any parent), else None."""
    p = path.resolve()
    for d in (p, *p.parents):
        if (d / ".git").exists():
            return d
    return None


def check_state_root(path: Path) -> Path:
    """Item 10 / 30(i): refuse a state root that resolves inside any git work tree."""
    tree = inside_git_tree(path)
    if tree is not None:
        raise StateRootRefused(f"state root {path} resolves inside the git work tree {tree}; refusing to start")
    return path.resolve()


@dataclasses.dataclass
class Config:
    state: Path = Path("/var/lib/dexmart-rag")  # item 10
    handoff: Path = Path("/var/lib/dexmart-rag-handoff")  # item 16
    anchor: Path = Path("/var/lib/dexmart-rag-anchor")  # item 16
    export: Path = Path("/var/lib/dexmart-rag-export/ai")  # item 21b
    backup: Path = Path("/data/backup/dexmart-rag")  # item 27
    releases: Path = Path("/opt/dexmart-rag/releases")  # item 28
    hf_cache: Path = Path(os.path.expanduser("~/.cache/huggingface/hub"))
    mail_config: Path = Path("/etc/dexmart-rag/mail.json")  # deploy/mail.py; read only with DEXRAG_HUMAN_MAIL=1
    window_days: tuple = (0, 1, 2, 3, 4)  # item 26: weekdays
    window_start: str = "09:00"
    window_stop: str = "22:30"
    window_kill: str = "22:40"
    queue_depth: int = 8  # K9
    rate_per_min: int = 20
    rate_per_day: int = 300
    max_chars: int = 1000  # item 6
    rr_token_cap: int = 256  # strictly fewer than this many gte-rr tokens (R7)
    session_idle_s: int = 8 * 3600  # item 10
    session_abs_s: int = 12 * 3600
    lock_after: int = 5
    lock_s: int = 15 * 60
    password_min: int = 12
    backup_keep_days: int = 35
    host: str = "0.0.0.0"
    port: int = 8443

    @classmethod
    def from_env(cls, **over) -> "Config":
        env = {"state": "DEXRAG_STATE", "handoff": "DEXRAG_HANDOFF", "anchor": "DEXRAG_ANCHOR", "export": "DEXRAG_EXPORT",
               "backup": "DEXRAG_BACKUP", "releases": "DEXRAG_RELEASES", "hf_cache": "DEXRAG_HF_CACHE",
               "mail_config": "DEXRAG_MAIL_CONFIG"}
        kw = {k: Path(os.environ[v]) for k, v in env.items() if os.environ.get(v)}
        if os.environ.get("DEXRAG_PORT"):  # Prod-1 host fix 5: install.sh writes it on t48
            kw["port"] = int(os.environ["DEXRAG_PORT"])
        return cls(**(kw | over))

    # --- paths under the state root ---
    @property
    def logs(self) -> Path:
        return self.state / "logs"

    @property
    def tiers(self) -> Path:
        return self.state / "tiers"

    @property
    def packages(self) -> Path:
        return self.state / "packages"

    @property
    def curation(self) -> Path:
        return self.state / "curation"

    @property
    def reports(self) -> Path:
        return self.state / "reports"

    @property
    def rd(self) -> Path:
        return self.state / "reports" / "rd"

    @property
    def run(self) -> Path:
        return self.state / "run"

    @property
    def outbox(self) -> Path:
        """Cases waiting for the sender (deploy/mail.py); on a host a link to a folder that both processes can use."""
        return self.state / "outbox"

    def socket(self, level: str) -> Path:
        return self.run / f"worker-{level}.sock"

    def ensure(self) -> None:
        """Create the state tree (dirs 0700, item 2). Refuses a state root inside a git work tree (item 10)."""
        check_state_root(self.state)
        os.umask(0o077)
        for d in (self.state, self.logs, self.tiers, self.packages, self.curation, self.reports, self.rd, self.run,
                  self.state / "secret", self.state / "tls"):
            d.mkdir(parents=True, exist_ok=True)
            os.chmod(d, 0o700)

    # --- service window (item 26) ---
    def _hm(self, s: str) -> dt.time:
        h, m = map(int, s.split(":"))
        return dt.time(h, m)

    def in_window(self, now: dt.datetime) -> bool:
        t = now.astimezone(TZ)
        return t.weekday() in self.window_days and self._hm(self.window_start) <= t.time() < self._hm(self.window_stop)

    def past_kill(self, now: dt.datetime) -> bool:
        t = now.astimezone(TZ)
        return t.time() >= self._hm(self.window_kill) or t.time() < self._hm(self.window_start)


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def write_whole(fd: int, data: bytes) -> None:
    """All of `data`, on the disk, or OSError. A full disk takes a part and says so in the count only: that part is taken
    back, so a file that lines are appended to never keeps half a line."""
    at = os.fstat(fd).st_size
    try:
        if os.write(fd, data) != len(data):
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
        os.fsync(fd)
    except OSError:
        os.ftruncate(fd, at)
        raise


def write_private(p: Path, data: bytes, mode: int = 0o600) -> None:
    """Atomic write, file mode 0600 (item 2)."""
    tmp = p.with_name(p.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        write_whole(fd, data)
    finally:
        os.close(fd)
    os.chmod(tmp, mode)
    os.replace(tmp, p)

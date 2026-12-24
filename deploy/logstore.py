"""Deploy-1 item 16: append-only, hash-chained request log; digest handoff; crash-recoverable day closure; verifier;
redaction (never whole-day deletion). The web process is the single writer (one LogStore per process, one lock).

Files under <state>/logs/ (one logical segment per file; the segment id is in the file's checkpoint record):
  req-YYYY-MM-DD.jsonl                 open segment of the day (local date, Asia/Taipei)
  req-YYYY-MM-DD.s<k>.closed.jsonl     segment closed out of cycle (before a redaction of the open day)
  req-YYYY-MM-DD.closed.jsonl          the day's last segment, closed at the window stop
  ….r<n>.closed.jsonl                  redacted copy of a closed segment (replaces it once anchored)
  ….unclosed.jsonl                     a segment that could not be completed (reported; the next file references the
                                       last anchored hash)
Every record: seq (0 = checkpoint), prev_sha256, sha256 = sha256(canonical JSON without sha256 / redacted_by /
content_sha256). The chain runs across files: a checkpoint's prev_sha256 is the previous segment's final hash.
"""
from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import hashlib
import itertools
import json
import os
import re
import secrets
import threading
import uuid
from pathlib import Path

from deploy.config import TZ, Config, canon, iso, sha256_file, utcnow, write_whole

GENESIS = "0" * 64
EXCLUDE = ("sha256", "redacted_by", "content_sha256")
REDACTED = "[redacted]"
STEPS = (1, 2, 3, 4, 5)  # day closure (item 16)


# Text fields a redaction may replace (item 16 approved list + question-derived fields, items 16 / 20, and `package_id`,
# the binding hash over the question). Every record also carries a random `nonce` inside its hash; a redaction replaces
# the nonce too, so neither the kept original sha256 nor content_sha256 lets a guessed name or question be confirmed by
# hashing (decision 16). A redacted record carries only `redacted_by` and `content_sha256` (item 16 step 3); it no longer
# reproduces its sha256 and is accepted through its redaction record and the earlier anchored digest.
REDACTABLE = ("question", "question_nfkc", "user.display_name", "correction_text", "answer", "query_tokens", "identifiers",
              "hit_terms", "package_id", "reason",
              "question_asked", "state", "reply", "claims", "flow",  # Prod-1 item 5: the t48 (schema 2) text fields; Flow-1: flow (3)
              "trace", "ticket_note", "ticket_answer",  # Cloud-Trial-1: the engine trace (record only) and ticket texts
              "view",  # the reply as it was shown (conversations.py)
              "contact_name", "contact_email", "case_details")  # a case sent by mail (deploy/tickets.py)
NONCE = "nonce"


def rec_hash(rec: dict) -> str:
    """sha256 of the canonical record without sha256 / redacted_by / content_sha256."""
    return hashlib.sha256(canon({k: v for k, v in rec.items() if k not in EXCLUDE})).hexdigest()


plain_hash = rec_hash  # content_sha256 of a redacted record: the hash of its current content


def line(rec: dict) -> bytes:
    return canon(rec) + b"\n"


def chained(rec: dict, seq: int, prev: str) -> dict:
    rec = dict(rec, seq=seq, prev_sha256=prev)
    rec.setdefault(NONCE, secrets.token_hex(16))
    rec["sha256"] = rec_hash(rec)
    return rec


def parse_name(name: str) -> dict | None:
    m = re.match(r"^req-(\d{4}-\d{2}-\d{2})(\.s(\d+))?(\.r(\d+))?(\.(closed|unclosed))?\.jsonl$", name)
    if not m:
        return None
    return {"date": m[1], "s": int(m[3]) if m[3] else None, "r": int(m[5]) if m[5] else 0, "state": m[7] or "open"}


def read_records(p: Path) -> tuple[list[dict], bool]:
    """(records, ok). ok is False when a line is partial or not JSON: the last one (a crash mid-write), or one that a full
    disk cut and the next records followed (before write_whole). Such a line is not returned; the ones after it are."""
    return parse(p.read_bytes())


def parse(raw: bytes) -> tuple[list[dict], bool]:
    ok = not raw or raw.endswith(b"\n")
    parts = raw.split(b"\n")
    parts.pop()  # "" after the final newline, or the partial last line
    out = []
    for x in parts:
        try:
            out.append(json.loads(x))
        except ValueError:
            ok = False
    return out, ok


def fsync_dir(d: Path) -> None:
    if os.name == "nt":  # Windows has no directory fsync.
        return
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class CrashInjected(BaseException):
    """Test-only: raised by a crash hook to simulate a process death between closure steps (33(d2))."""


def write_handoff(handoff: Path, digest: dict, clock=utcnow) -> Path:
    """Item 16: one new digest file in the handoff directory, mode 0440. It gets its name once it is whole: half a digest
    would stop the anchor, and the web process at its next start."""
    handoff.mkdir(parents=True, exist_ok=True)
    t = clock()
    name = f"{t.strftime('%Y%m%dT%H%M%S%f')}-{digest['kind']}-{uuid.uuid4().hex[:8]}.json"
    p = handoff / name
    tmp = p.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)
    try:
        write_whole(fd, line(digest | {"time": iso(t)}))
    finally:
        os.close(fd)
    os.chmod(tmp, 0o440)
    os.rename(tmp, p)
    return p


def read_anchors(anchor_file: Path) -> list[dict]:
    if not anchor_file.exists():
        return []
    return [json.loads(x) for x in anchor_file.read_text("utf-8").splitlines() if x.strip()]


def read_handoff(handoff: Path) -> list[dict]:
    if not handoff.exists():
        return []
    out = []
    for p in sorted(handoff.glob("*.json")):
        out += [json.loads(x) | {"handoff": p.name} for x in p.read_text("utf-8").splitlines() if x.strip()]
    return out


@dataclasses.dataclass
class Segment:
    path: Path
    date: str
    s: int | None
    r: int
    state: str

    @property
    def order(self) -> tuple:
        return (self.date, self.s if self.s is not None else 10 ** 6, self.r)


def segments(logs: Path) -> list[Segment]:
    """Files in chain order; for one segment only the newest redacted copy (highest r) is kept."""
    found: dict[tuple, Segment] = {}
    for p in logs.glob("req-*.jsonl"):
        n = parse_name(p.name)
        if n is None:
            continue
        sg = Segment(p, n["date"], n["s"], n["r"], n["state"])
        key = (sg.date, sg.s if sg.s is not None else 10 ** 6, sg.state)
        if key not in found or found[key].r < sg.r:
            found[key] = sg
    rank = {"unclosed": 0, "closed": 1, "open": 2}
    return sorted(found.values(), key=lambda x: (x.date, x.s if x.s is not None else 10 ** 6, rank[x.state]))


def superseded_files(logs: Path) -> list[tuple[Path, Path]]:
    """(lower-r file, the highest-r file of the same segment and state) for every redacted copy that a newer copy has
    replaced but that is still on disk (a redaction paused before its anchor leaves one: item 16 step 5 deletes the old
    file only after the new one is anchored)."""
    groups: dict[tuple, list[tuple[int, Path]]] = {}
    for p in logs.glob("req-*.jsonl"):
        n = parse_name(p.name)
        if n is not None:
            groups.setdefault((n["date"], n["s"], n["state"]), []).append((n["r"], p))
    out = []
    for g in groups.values():
        g.sort()
        out += [(p, g[-1][1]) for _, p in g[:-1]]
    return out


class LogStore:
    """Single writer. `clock` returns an aware UTC datetime; `hooks` = {"crash_after": step} for 33(d2) tests."""

    def __init__(self, cfg: Config, clock=utcnow, hooks: dict | None = None, recover: bool = True):
        self.cfg, self.clock, self.hooks = cfg, clock, hooks or {}
        self.dir = cfg.logs
        self.dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.accepting = True
        self.recovery: list[dict] = []
        self.fd: int | None = None
        self.torn: int | None = None  # where the last write began, while it is not known to be whole
        self.unfiled: list[tuple[Path, Path, dict]] = []  # ended days: (open file, its closed name, the day_close record)
        self.active: Path | None = None
        if recover:
            self.recovery = self.recover()
        self._open_tail()

    # --- helpers ---
    def local_date(self, t: dt.datetime | None = None) -> str:
        return (t or self.clock()).astimezone(TZ).date().isoformat()

    def _crash(self, step: int) -> None:
        if self.hooks.get("crash_after") == step:
            raise CrashInjected(f"crash injected after step {step}")

    def _last_hash(self) -> tuple[str, str | None]:
        """(final hash, segment id) of the last segment in chain order, GENESIS when there is none."""
        for sg in reversed(segments(self.dir)):
            if sg.state != "closed":
                continue
            recs, _ = read_records(sg.path)
            if recs:
                return recs[-1]["sha256"], recs[0].get("segment")
        return GENESIS, None

    def _open_tail(self) -> None:
        """Continue the latest open segment dated today or later, or start one with a checkpoint (prev = previous
        segment's final hash). The log day is the service day: after the window-stop closure of day D, records (e.g.
        outside-hours submissions that evening) go to the segment of D+1, so req-D.closed.jsonl is written once."""
        today = self.local_date()
        for sg in reversed(segments(self.dir)):
            if sg.state == "open" and sg.date >= today:
                recs, ok = read_records(sg.path)
                if ok and recs and recs[-1].get("kind") != "day_close":
                    self.active, self.seq, self.prev, self.segment = sg.path, recs[-1]["seq"] + 1, recs[-1]["sha256"], recs[0]["segment"]
                    self.count = len(recs)
                    self.fd = os.open(sg.path, os.O_WRONLY | os.O_APPEND)
                    return
        self._new_segment(self._next_date(today))

    def _next_date(self, date: str) -> str:
        """`date`, or the next day when `date`'s final segment is already closed."""
        d = dt.date.fromisoformat(date)
        while (self.dir / f"req-{d.isoformat()}.closed.jsonl").exists() or any(
                p.name.startswith(f"req-{d.isoformat()}.r") for p in self.dir.glob(f"req-{d.isoformat()}.r*.closed.jsonl")):
            d += dt.timedelta(days=1)
        return d.isoformat()

    def _new_segment(self, date: str, prev: str | None = None, prev_seg: str | None = None, note: str | None = None) -> None:
        if prev is None:
            prev, prev_seg = self._last_hash()
        vars(self).update(self._start(date, prev, prev_seg, note))

    def _start(self, date: str, prev: str, prev_seg: str | None, note: str | None = None) -> dict:
        """The file of a new segment with its checkpoint, whole or not there; what the store needs to go on in it."""
        k = 1 + sum(1 for sg in segments(self.dir) if sg.date == date and sg.state != "open")
        seg, p = f"{date}.s{k}", self.dir / f"req-{date}.jsonl"
        fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            rec = chained({"kind": "checkpoint", "segment": seg, "prev_segment": prev_seg, "prev_final_sha256": prev,
                           "ts": iso(self.clock())} | ({"note": note} if note else {}), 0, prev)
            write_whole(fd, line(rec))
            fsync_dir(self.dir)
        except Exception:
            os.close(fd)
            p.unlink()
            raise
        return {"fd": fd, "active": p, "segment": seg, "seq": 1, "prev": rec["sha256"], "count": 1}

    def _write(self, rec: dict) -> dict:
        rec = chained(rec, self.seq, self.prev)
        if self.torn is None:
            self.torn = os.fstat(self.fd).st_size
        else:  # the last write failed, and perhaps its half line could not be taken back either
            os.ftruncate(self.fd, self.torn)
        write_whole(self.fd, line(rec))  # O_APPEND, one write per record
        self.torn = None
        self.seq, self.prev, self.count = self.seq + 1, rec["sha256"], self.count + 1
        return rec

    # --- public API ---
    def append(self, rec: dict) -> dict:
        with self.lock:
            if self.local_date() > self.active.name[4:14]:  # a new local day: close the earlier day first
                with contextlib.suppress(Exception):  # said in the service log; the record goes on in the earlier day's file
                    self.close_day()
            return self._write(rec)

    def records_today(self) -> list[dict]:
        with self.lock:
            return read_records(self.active)[0]

    def read_at(self, at: list[tuple[str, int]]) -> list[dict]:
        """The records at (segment, seq). A record's seq is its line number, so only the wanted lines are parsed."""
        want: dict[str, set[int]] = {}
        for seg, seq in at:
            want.setdefault(seg, set()).add(seq)
        dates = {seg.split(".")[0] for seg in want}
        files, out = [], []
        try:
            with self.lock:  # opened under the lock: a day closure renames the file
                for sg in segments(self.dir):
                    if sg.date in dates:
                        files.append(open(sg.path, "rb"))
            for f in files:
                try:
                    seqs = want.get(json.loads(f.readline())["segment"], set())
                except ValueError:  # a crash before the checkpoint left it empty: no record in it; verify() reports the break
                    continue
                f.seek(0)
                try:
                    got = [json.loads(x) for i, x in enumerate(itertools.islice(f, max(seqs, default=-1) + 1)) if i in seqs]
                except ValueError:
                    got = []
                if {x["seq"] for x in got} != seqs:  # after a damaged line (read_records) a record is not on the line of its seq
                    f.seek(0)
                    got = [x for x in parse(f.read())[0] if x["seq"] in seqs]
                out += got
        finally:
            for f in files:
                f.close()
        return out

    def digest(self, kind: str = "hourly") -> Path:
        """Item 16: (file, seq, sha256, count, time) of the open segment's last record to the handoff directory."""
        with self.lock:
            return write_handoff(self.cfg.handoff, {"kind": kind, "segment": self.segment, "file": self.active.name,
                                                    "seq": self.seq - 1, "sha256": self.prev, "count": self.count}, self.clock)

    def close_if_before(self, date: str) -> dict | None:
        """Close the active segment when its day is before `date` (ISO), checked under the lock: an append that rolled
        the day over first leaves nothing to close."""
        with self.lock:
            if self.active is not None and self.active.name[4:14] < date:
                return self.close_day()
            return None

    def close_day(self, out_of_cycle: bool = False) -> dict:
        """Item 16 steps 1-5 on the open segment (out_of_cycle: into .s<k>.closed.jsonl, then a new segment of the same day;
        redact() only, with the web process stopped). At a day change the next day's file is whole before anything of the
        ended day changes, and the ended day is renamed only after the store has moved on: a failure leaves the store in one
        file or in the other, never in none."""
        with self.lock:
            date, seg, old = self.active.name[4:14], self.segment, self.active
            try:
                closed = self.dir / (f"req-{date}.{seg.split('.')[1]}.closed.jsonl" if out_of_cycle else f"req-{date}.closed.jsonl")
                if closed.exists():
                    closed = self.dir / f"req-{date}.{seg.split('.')[1]}.closed.jsonl"
                if closed.exists():
                    raise RuntimeError(f"{closed.name} exists; refusing to overwrite a closed segment (nothing written)")
                self.accepting = False  # 1
                self._crash(1)
                end = chained({"kind": "day_close", "segment": seg, "count": self.count, "final_sha256": self.prev,
                               "ts": iso(self.clock())}, self.seq, self.prev)
                after = (dt.date.fromisoformat(date) + dt.timedelta(days=1)).isoformat()
                new = None if out_of_cycle else self._start(self._next_date(max(self.local_date(), after)), end["sha256"], seg)
                try:
                    self._write(end)  # 2
                except Exception:
                    if new:
                        os.close(new["fd"])
                        new["active"].unlink()
                    raise
                self.unfiled.append((old, closed, end))
                done, self.fd = self.fd, None
                vars(self).update(new or {})
                os.close(done)
                self._crash(2)
                if out_of_cycle:
                    self._file()
                    self._new_segment(date, end["sha256"], seg)
            except Exception as e:
                print(f"log: the day {date} could not be closed ({type(e).__name__}); its file stays in use", flush=True)
                raise
            finally:
                self.accepting = True  # outside the window the web process records only minimal outside_hours records
            try:
                self._file()
            except OSError as e:
                print(f"log: the ended day {date} could not be filed ({type(e).__name__}); tried again at the next day change", flush=True)
            return {"segment": seg, "file": closed.name, "final_sha256": end["sha256"]}

    def _file(self) -> None:
        """Steps 3-5 for the ended days that wait for them; recover() does the same at a start."""
        while self.unfiled:
            old, closed, end = self.unfiled[0]
            if not closed.exists():
                os.rename(old, closed)  # 3
            self._crash(3)
            os.chmod(closed, 0o400)  # 4
            fsync_dir(self.dir)
            self._crash(4)
            write_handoff(self.cfg.handoff, {"kind": "day_close", "segment": end["segment"], "file": closed.name, "seq": end["seq"],
                                             "sha256": end["sha256"], "count": end["count"] + 1,
                                             "file_sha256": sha256_file(closed)}, self.clock)  # 5 (the anchor follows)
            self.unfiled.pop(0)
            self._crash(5)

    def close(self) -> None:
        with self.lock:
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None

    # --- recovery (33(d2)) ---
    def recover(self) -> list[dict]:
        """Finish an interrupted day closure for every open segment of an earlier day, or of today when its last record
        is a day_close; a segment whose tail is broken is renamed .unclosed and reported."""
        today = self.local_date()
        out, anchors = [], {(a.get("segment"), a.get("sha256")) for a in read_anchors(self.cfg.anchor / "anchors.jsonl")}
        handoff = {(h.get("segment"), h.get("kind"), h.get("sha256")) for h in read_handoff(self.cfg.handoff)}
        opened = [sg.path for sg in segments(self.dir) if sg.state == "open"]
        for p in opened[1:]:  # a day change that died before it ended the earlier day: a checkpoint at most, on a day_close never written
            if len(p.read_bytes().splitlines()) <= 1 and (read_records(opened[0])[0] or [{}])[-1].get("kind") != "day_close":
                p.unlink()
        for sg in segments(self.dir):
            if sg.state == "unclosed":
                continue
            recs, ok = read_records(sg.path)
            if sg.state == "open" and sg.date >= today and ok and recs and recs[-1].get("kind") != "day_close":
                continue  # today's open segment: continued by _open_tail
            if sg.state == "closed":
                last = recs[-1] if recs else None
                if last and last.get("kind") == "day_close":
                    done = []
                    if sg.path.stat().st_mode & 0o777 != 0o400:
                        os.chmod(sg.path, 0o400)
                        fsync_dir(self.dir)
                        done.append(4)
                    if (last["segment"], "day_close", last["sha256"]) not in handoff:
                        write_handoff(self.cfg.handoff, {"kind": "day_close", "segment": last["segment"], "file": sg.path.name,
                                                         "seq": last["seq"], "sha256": last["sha256"], "count": len(recs),
                                                         "file_sha256": sha256_file(sg.path)}, self.clock)
                        done.append(5)
                    if done:
                        out.append({"segment": last["segment"], "status": "recovered", "steps": done,
                                    "anchored": (last["segment"], last["sha256"]) in anchors})
                continue
            # an open segment of an earlier day (or today's, already day_closed)
            if not ok or not recs or not chain_ok(recs):
                bad = sg.path.with_name(sg.path.name.replace(".jsonl", ".unclosed.jsonl"))
                os.rename(sg.path, bad)
                os.chmod(bad, 0o400)
                fsync_dir(self.dir)
                seg = recs[0].get("segment") if recs else None
                last_anch = [a for a in read_anchors(self.cfg.anchor / "anchors.jsonl") if a.get("segment") == seg]
                out.append({"segment": seg, "status": "unclosed", "file": bad.name,
                            "last_anchored_sha256": last_anch[-1]["sha256"] if last_anch else None})
                self._unclosed_ref = (last_anch[-1]["sha256"] if last_anch else GENESIS, seg)
                continue
            done = []
            seg = recs[0]["segment"]
            if recs[-1].get("kind") != "day_close":
                last = recs[-1]
                rec = {"kind": "day_close", "segment": seg, "count": len(recs), "final_sha256": last["sha256"],
                       "ts": iso(self.clock()), "seq": last["seq"] + 1, "prev_sha256": last["sha256"]}
                rec["sha256"] = rec_hash(rec)
                fd = os.open(sg.path, os.O_WRONLY | os.O_APPEND)
                try:
                    write_whole(fd, line(rec))
                finally:
                    os.close(fd)
                recs.append(rec)
                done.append(2)
            closed = sg.path.with_name(f"req-{sg.date}.closed.jsonl")
            if closed.exists():  # an interrupted out-of-cycle closure, or a later segment of a closed day
                closed = sg.path.with_name(f"req-{sg.date}.{seg.split('.')[1]}.closed.jsonl")
            if closed.exists():
                out.append({"segment": seg, "status": "unclosed", "file": sg.path.name, "error": f"{closed.name} exists"})
                continue
            os.rename(sg.path, closed)
            done.append(3)
            os.chmod(closed, 0o400)
            fsync_dir(self.dir)
            done.append(4)
            last = recs[-1]
            if (seg, "day_close", last["sha256"]) not in handoff:
                write_handoff(self.cfg.handoff, {"kind": "day_close", "segment": seg, "file": closed.name, "seq": last["seq"],
                                                 "sha256": last["sha256"], "count": len(recs), "file_sha256": sha256_file(closed)},
                              self.clock)
                done.append(5)
            out.append({"segment": seg, "status": "recovered", "steps": done, "anchored": (seg, last["sha256"]) in anchors})
        if getattr(self, "_unclosed_ref", None) and not any(
                sg.state == "open" and sg.date >= today for sg in segments(self.dir)):
            prev, seg = self._unclosed_ref
            self._new_segment(self._next_date(today), prev, seg,
                              note="previous segment unclosed; chain continues from its last anchored hash")
        return out


class RedactionCtx:
    """What a redacted record is checked against (item 16): the `redaction` records naming it and the anchors, in order.
    One rule for the verifier and for the old-file check of a later redaction (record_check); built from every file."""

    def __init__(self, anchors: list[dict], records):
        self.anchors = anchors
        self.reds: dict = {}  # (segment, seq) -> the last redaction record target naming it
        for _, x in records:
            if x.get("kind") == "redaction":
                for t in x["targets"]:
                    self.reds[(t["segment"], t["seq"])] = t | {"redaction_id": x["redaction_id"]}
        self.red_pos: dict[str, int] = {}  # position of the first anchor of each redaction (anchors before it predate it)
        for i, a in enumerate(anchors):
            if a.get("redaction_id") and a["redaction_id"] not in self.red_pos:
                self.red_pos[a["redaction_id"]] = i


NO_REDACTIONS = RedactionCtx([], [])


def record_check(seg: str, x: dict, ctx: RedactionCtx = NO_REDACTIONS) -> tuple[str | None, bool]:
    """(error or None, is_redacted) for one record's content against its sha256. A plain record must reproduce its sha256.
    A redacted record (item 16: its content no longer matches the sha256) is accepted only through a matching redaction
    record whose content hash it reproduces, and when an anchor made before that redaction covers the original record;
    this holds for a record redacted again by a later redaction (the latest redaction record names it)."""
    if x.get("redacted_by") is None:
        return (None if rec_hash(x) == x.get("sha256") else "content does not match sha256"), False
    t = ctx.reds.get((seg, x.get("seq")))
    fl = (t or {}).get("fields") or []
    covered = t is not None and any(a.get("segment") == seg and a.get("seq") is not None and a["seq"] >= x["seq"]
                                    for a in ctx.anchors[:ctx.red_pos.get(t["redaction_id"], 0)])
    if not (t and x["redacted_by"] == t["redaction_id"] and t["old_sha256"] == x.get("sha256")
            and x.get("content_sha256") == rec_hash(x) == t.get("new_content_sha256")
            and set(fl) <= set(REDACTABLE) | {NONCE} and NONCE in fl and all(_get(x, f) == REDACTED for f in fl)):
        return "redacted record without a matching redaction record", True
    if not covered:
        return "redacted record not covered by an earlier anchored digest", True
    return None, True


def chain_ok(recs: list[dict], seg: str | None = None, ctx: RedactionCtx = NO_REDACTIONS) -> bool:
    """seq / prev_sha256 chain and every record through record_check; without a ctx no record may be redacted."""
    prev = recs[0]["prev_sha256"] if recs else None
    seg = seg or (recs[0].get("segment") if recs else None)
    for i, x in enumerate(recs):
        if x.get("seq") != i or x.get("prev_sha256") != prev or record_check(seg, x, ctx)[0]:
            return False
        prev = x["sha256"]
    return True


# --- verifier (33(b)-(d3)) ---------------------------------------------------------------------------------------------
def verify_audit(cfg: Config, anchors: list[dict]) -> list[dict]:
    """audit_tiers.jsonl (item 15): chain, record hashes, redacted reasons (item 16 rule) and its record anchors."""
    p = cfg.state / "audit_tiers.jsonl"
    if not p.exists():
        return []
    recs, ok = read_records(p)
    errs = [] if ok else [{"file": p.name, "error": "partial or unparsable tail"}]
    prev = GENESIS
    for x in recs:
        if x.get("prev_sha256") != prev:
            errs.append({"segment": "audit_tiers", "seq": x.get("seq"), "error": "prev_sha256 break"})
        if x.get("redacted_by") is not None:  # item 16 rule: matching redaction digest + an earlier anchor covers it
            rid = x["redacted_by"]
            pos = next((i for i, a in enumerate(anchors) if a.get("kind") == "audit_tiers_redaction"
                        and a.get("redaction_id") == rid), None)
            covered = pos is not None and any(a.get("kind") == "audit_tiers" and (a.get("seq") or -1) >= x.get("seq", 0)
                                              for a in anchors[:pos])
            if not (covered and x.get("content_sha256") == rec_hash(x) and x.get("reason") == REDACTED
                    and x.get(NONCE) == REDACTED):
                errs.append({"segment": "audit_tiers", "seq": x.get("seq"), "error": "redacted audit record not covered"})
        elif rec_hash(x) != x.get("sha256"):
            errs.append({"segment": "audit_tiers", "seq": x.get("seq"), "error": "content does not match sha256"})
        prev = x.get("sha256")
    for a in anchors:
        if a.get("kind") == "audit_tiers" and a.get("seq") is not None:
            if a["seq"] >= len(recs):
                errs.append({"segment": "audit_tiers", "error": "anchored audit record missing (truncated)"})
            elif recs[a["seq"]].get("sha256") != a["sha256"]:
                errs.append({"segment": "audit_tiers", "error": "audit record hash differs from its anchor"})
    return errs


def verify(cfg: Config) -> dict:
    """Chain, record hashes, redacted records (matching redaction record + the original digest anchored earlier),
    anchors (unclosed segments included). Reports orphan request_starts (33(b)) and the unanchored tail."""
    errors, redacted = [], 0
    anchors = read_anchors(cfg.anchor / "anchors.jsonl")
    files: dict[str, dict] = {}
    all_recs: list[tuple[str, dict]] = []
    for sg in segments(cfg.logs):
        recs, ok = read_records(sg.path)
        if not ok and sg.state != "unclosed":
            errors.append({"file": sg.path.name, "error": "partial or unparsable tail"})
        if not recs:
            continue
        seg = recs[0].get("segment")
        if seg in files:
            errors.append({"file": sg.path.name, "error": f"segment {seg} appears in two files"})
            continue
        files[seg] = {"path": sg.path, "recs": recs, "state": sg.state}
        all_recs += [(seg, x) for x in recs]
    for old, new in superseded_files(cfg.logs):  # item 16 step 5: an old file survives only until the new one is anchored
        errors.append({"file": old.name, "error": f"superseded by {new.name} but still present (lower r); "
                                                   "the redaction is unfinished, redact() finishes it on retry"})
    ctx = RedactionCtx(anchors, all_recs)
    last_anch: dict[str, dict] = {}
    for a in anchors:
        if a.get("seq") is not None and (a.get("segment") not in last_anch or a["seq"] >= last_anch[a["segment"]]["seq"]):
            last_anch[a["segment"]] = a
    prev, prev_seg = None, None
    damage = []  # unclosed segments: problems after the last anchored record are reported, not chain errors
    for seg, x in all_recs:
        where = {"segment": seg, "seq": x.get("seq")}
        if files[seg]["state"] == "unclosed" and (x.get("seq") or 0) > last_anch.get(seg, {}).get("seq", -1):
            errors_here = errors
            errors = []
        if x.get("kind") == "checkpoint":
            want = prev
            if prev_seg is not None and files[prev_seg]["state"] == "unclosed":
                la = last_anch.get(prev_seg)  # the chain continues from the unclosed segment's last anchored hash
                want = la["sha256"] if la else GENESIS
            if prev is not None and x.get("prev_sha256") != want:
                errors.append(where | {"error": "checkpoint does not continue the chain"})
        elif x.get("prev_sha256") != prev:
            errors.append(where | {"error": "prev_sha256 break"})
        err, was_redacted = record_check(seg, x, ctx)  # item 16: the one rule, shared with redact()'s old-file check
        if err:
            errors.append(where | {"error": err})
        elif was_redacted:
            redacted += 1
        if files[seg]["state"] == "unclosed" and (x.get("seq") or 0) > last_anch.get(seg, {}).get("seq", -1):
            damage += errors
            errors = errors_here
        prev, prev_seg = x.get("sha256"), seg
    starts = {x["request_id"] for _, x in all_recs if x.get("kind") == "request_start"}
    ends = {x["request_id"] for _, x in all_recs if x.get("kind") == "request"}
    file_anchor: dict[str, list[dict]] = {}
    for a in anchors:
        seg = a.get("segment")
        if a.get("kind") not in ("hourly", "day_close", "redaction") or seg is None:
            continue
        f = files.get(seg)
        if f is None:
            errors.append({"anchor": a.get("handoff"), "segment": seg, "error": "anchored segment missing"})
            continue
        if a.get("seq") is not None:
            if a["seq"] >= len(f["recs"]):
                errors.append({"anchor": a.get("handoff"), "segment": seg, "error": "anchored record missing (truncated)"})
            elif f["recs"][a["seq"]]["sha256"] != a["sha256"]:
                errors.append({"anchor": a.get("handoff"), "segment": seg, "error": "record hash differs from its anchor"})
        if a.get("file_sha256"):
            file_anchor.setdefault(seg, []).append(a)
    awaiting = []
    for seg, f in files.items():
        fa = file_anchor.get(seg, [])
        if f["state"] == "unclosed" and fa:
            errors.append({"segment": seg, "error": "a closed, anchored segment was turned into an unclosed file"})
        if f["state"] == "closed":
            if not fa:
                awaiting.append(seg)
                continue
            for prev_a, nxt in zip(fa, fa[1:]):  # every redaction links the previously anchored file hash
                if nxt.get("old_file_sha256") != prev_a["file_sha256"]:
                    errors.append({"segment": seg, "error": "redaction digest does not link the previous anchored file"})
            if sha256_file(f["path"]) != fa[-1]["file_sha256"]:
                errors.append({"segment": seg, "error": "closed file bytes differ from the anchored file hash"})
    errors += verify_audit(cfg, anchors)
    tail = {seg: len(f["recs"]) - 1 - (last_anch[seg]["seq"] if seg in last_anch else -1)
            for seg, f in files.items() if f["state"] == "open"}
    return {"ok": not errors, "errors": errors, "orphan_request_starts": sorted(starts - ends), "n_records": len(all_recs),
            "redacted_records": redacted, "unanchored_tail": tail, "awaiting_anchor": awaiting,
            "unclosed": sorted(seg for seg, f in files.items() if f["state"] == "unclosed"), "unclosed_damage": damage,
            "n_anchors": len(anchors)}


def finish_superseded(cfg: Config, anchors: list[dict]) -> list[str]:
    """Finish a redaction that paused after writing its new file: a lower-r file of a segment is deleted only after the
    newest file of that segment is anchored (an anchor of that exact file and hash) and verifies by the one record
    rule. Otherwise abort and leave everything in place (fail closed). Returns the deleted names."""
    pairs = superseded_files(cfg.logs)
    if not pairs:
        return []
    ctx = RedactionCtx(anchors, _all_records(cfg))
    handed = read_handoff(cfg.handoff)
    deleted, orphans = [], set()
    for new in {n for _, n in pairs}:
        recs = read_records(new)[0]
        sha = sha256_file(new)
        anchored = any(a.get("file") == new.name and a.get("redaction_id")
                       and sha in (a.get("file_sha256"), a.get("unclosed_file_sha256")) for a in anchors)
        if not anchored and not any(h.get("file") == new.name and h.get("redaction_id") for h in handed):
            # no digest was ever handed off (the redaction died between writing the file and the handoff): it can never
            # be anchored. Remove it; the older copy is intact and a rerun redoes the redaction from it.
            orphans.add(new)
            continue
        if not anchored:
            raise RedactionAborted(f"redaction paused: {new.name} has a handed-off digest but is not yet anchored; "
                                   "the older copy is kept (run it again after the next anchor)")
        if not recs or not chain_ok(recs, ctx=ctx):
            raise RedactionAborted(f"redaction aborted: {new.name} is anchored but does not verify; the older copy is kept")
    for new in orphans:
        os.chmod(new, 0o600)
        new.unlink()
        deleted.append(new.name)
    for old, new in pairs:
        if new in orphans:
            continue
        old.unlink()
        deleted.append(old.name)
    if deleted:
        fsync_dir(cfg.logs)
    if orphans:  # a removed orphan can leave an older pair that is now complete
        deleted += finish_superseded(cfg, anchors)
    return deleted


def _all_records(cfg: Config) -> list[tuple[str, dict]]:
    """(segment, record) over every log file, in file order (the input of RedactionCtx)."""
    out = []
    for sg in segments(cfg.logs):
        recs = read_records(sg.path)[0]
        if recs:
            out += [(recs[0].get("segment"), x) for x in recs]
    return out


def _get(rec: dict, field: str):
    cur = rec
    for p in field.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


def _set(rec: dict, field: str, value) -> bool:
    parts = field.split(".")
    cur = rec
    for p in parts[:-1]:
        if not isinstance(cur, dict) or p not in cur:
            return False
        cur = cur[p]
    if isinstance(cur, dict) and parts[-1] in cur:
        cur[parts[-1]] = value
        return True
    return False


# --- redaction (item 16 "Changes", 33(d3)-(d6)) ------------------------------------------------------------------------
APPROVED_FIELDS = REDACTABLE


class RedactionAborted(SystemExit):
    pass


def check_redaction(old: list[bytes], new: list[bytes], targets: dict[int, list[str]], redaction_id: str) -> None:
    """Step 4: field-by-field. Unnamed records byte-identical; named records differ only in approved fields, which must
    read "[redacted]"; the only added keys are redacted_by and content_sha256."""
    if len(old) != len(new):
        raise RedactionAborted("redaction aborted: record count differs")
    for i, (a, b) in enumerate(zip(old, new)):
        if i not in targets:
            if a != b:
                raise RedactionAborted(f"redaction aborted: unnamed record seq {i} differs")
            continue
        ra, rb = json.loads(a), json.loads(b)
        if set(rb) - set(ra) - {"redacted_by", "content_sha256"} or set(ra) - set(rb):
            raise RedactionAborted(f"redaction aborted: seq {i} keys changed beyond the allowed additions")
        if rb.get("redacted_by") != redaction_id or rb.get("content_sha256") != rec_hash(rb) or rb.get("sha256") != ra["sha256"]:
            raise RedactionAborted(f"redaction aborted: seq {i} lacks a valid redacted_by / content_sha256")
        fa, fb = _flat(ra), _flat(rb)
        for k in set(fa) | set(fb):
            if k in ("redacted_by", "content_sha256"):
                continue
            if fa.get(k) != fb.get(k):
                if k not in targets[i] or fb.get(k) != REDACTED:
                    raise RedactionAborted(f"redaction aborted: seq {i} field {k} is not an approved redaction")


def _flat(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if k == "user" and isinstance(v, dict):
            out |= {f"user.{k2}": v2 for k2, v2 in v.items()}
        else:
            out[k] = v
    return out


def redact(store: LogStore, request_ids: set[str], fields: list[str], reason: str, actor: str, approver: str,
           wait_anchor, other_stores=None, _tamper=None) -> dict:
    """Redact `fields` of every record carrying one of `request_ids` (request, feedback, auth records with that id).
    wait_anchor(): returns once dexrag-anchor has anchored the handoff directory (tests call anchor.run).
    other_stores(redaction_id, request_ids, fields) -> list of change records (step 6). _tamper: test hook (33(d5))."""
    bad = [f for f in fields if f not in APPROVED_FIELDS]
    if bad:
        raise RedactionAborted(f"fields not on the approved list: {bad}")
    cfg = store.cfg
    with store.lock:
        # 1. close the active day first when a target is in it
        if any(x.get("request_id") in request_ids for x in read_records(store.active)[0]):
            store.close_day(out_of_cycle=True)
        wait_anchor()
        anchors = read_anchors(cfg.anchor / "anchors.jsonl")
        finished = finish_superseded(cfg, anchors)  # a redaction that paused earlier: delete its older copy once the newer is anchored
        rid = "red-" + uuid.uuid4().hex
        plan = []
        for sg in segments(cfg.logs):
            if sg.state not in ("closed", "unclosed"):
                continue
            raw = sg.path.read_bytes().splitlines(keepends=True)
            tail = b""
            if sg.state == "unclosed":  # damaged lines after the last parsable record are kept byte-identical
                n_ok = next((i for i, x in enumerate(raw) if not parse(x)[1]), len(raw))
                raw, tail = raw[:n_ok], b"".join(raw[n_ok:])
                if any(x.get("request_id") in request_ids for x in parse(tail)[0]):  # fail closed, as for a record without nonce
                    raise RedactionAborted(f"redaction aborted: {sg.path.name} has records to redact after a damaged line")
            recs = [json.loads(x) for x in raw]
            if not recs:
                continue
            seg = recs[0]["segment"]
            idx = {i: [f for f in fields if _get(x, f) is not None]
                   for i, x in enumerate(recs) if x.get("request_id") in request_ids}
            for i, f in idx.items():
                if f and NONCE not in recs[i]:  # fail closed: never leave a target's text in the log without saying so
                    raise RedactionAborted(f"redaction aborted: target record seq {i} of segment {seg} ({sg.path.name}, "
                                           f"request {recs[i].get('request_id')}) has no {NONCE} key; it cannot be redacted")
            idx = {i: f + [NONCE] for i, f in idx.items() if f}  # the nonce goes with the text
            if not idx:
                continue
            anchored = [a for a in anchors if a.get("segment") == seg and a.get("file_sha256")]
            if sg.state == "unclosed":
                pass  # never file-anchored; its records stay verifiable through rec_hash and the record anchors
            elif not anchored or anchored[-1]["file_sha256"] != sha256_file(sg.path):
                raise RedactionAborted(f"redaction aborted: {sg.path.name} is not closed and anchored as it is")
            new = list(raw)
            targets = []
            for i, fl in idx.items():
                x = dict(json.loads(raw[i]))
                x = json.loads(json.dumps(x))
                for f in fl:
                    _set(x, f, REDACTED)
                x["redacted_by"] = rid
                x["content_sha256"] = plain_hash(x)
                new[i] = line(x)
                targets.append({"segment": seg, "seq": i, "request_id": recs[i]["request_id"], "kind": recs[i].get("kind"),
                                "old_sha256": recs[i]["sha256"], "fields": fl, "new_content_sha256": x["content_sha256"]})
            plan.append((sg, raw, new, idx, targets, tail))
        if not plan:
            return {"redaction_id": rid, "files": [], "targets": 0, "finished_earlier": finished}
        changes = other_stores(rid, request_ids, fields, dry=True) if other_stores else []
        # the old files are checked against the redactions and anchors that exist BEFORE this one
        old_ctx = RedactionCtx(anchors, _all_records(cfg))
        # 2. the redaction record in the current open file
        store._write({"kind": "redaction", "redaction_id": rid, "targets": [t for p in plan for t in p[4]],
                      "reason": reason, "actor": actor, "approved_by": approver, "fields": fields, "stores": changes,
                      "backups": f"backups are not rewritten; they expire after {cfg.backup_keep_days} days (item 27)",
                      "ts": iso(store.clock())})
        done = []
        for sg, raw, new, idx, targets, tail in plan:
            n = sg.r + 1
            base = sg.path.name.replace(f".{sg.state}.jsonl", "")
            base = re.sub(r"\.r\d+$", "", base)
            out = sg.path.with_name(f"{base}.r{n}.{sg.state}.jsonl")
            if _tamper:
                new = _tamper(list(new), idx)
            fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.write(fd, b"".join(new) + tail)
            os.fsync(fd)
            os.close(fd)
            # 4. field-by-field verification before the old file is removed
            try:
                check_redaction(raw, out.read_bytes().splitlines(keepends=True)[:len(raw)], idx, rid)
                old_recs = [json.loads(x) for x in raw]
                if not chain_ok(old_recs, ctx=old_ctx):
                    raise RedactionAborted("redaction aborted: the old file does not verify")
            except RedactionAborted:
                out.unlink()
                raise
            # 5. digest (linked to the old file), anchor, then delete the old file. Until the digest is written the new
            # file can never be anchored, so any failure before that removes it (the old file stays; a rerun redoes it).
            key = "file_sha256" if sg.state == "closed" else "unclosed_file_sha256"  # an unclosed file is never file-anchored
            try:
                os.chmod(out, 0o400)
                fsync_dir(cfg.logs)
                write_handoff(cfg.handoff, {"kind": "redaction", "segment": targets[0]["segment"], "file": out.name,
                                            key: sha256_file(out), "old_file": sg.path.name,
                                            "old_" + key: sha256_file(sg.path), "redaction_id": rid}, store.clock)
            except BaseException as e:
                out.unlink(missing_ok=True)
                fsync_dir(cfg.logs)
                raise RedactionAborted(f"redaction aborted: digest handoff for {out.name} failed ({type(e).__name__}); "
                                       "new file removed, old file kept; run it again") from e
            wait_anchor()
            if not any(a.get("redaction_id") == rid and a.get("file") == out.name for a in read_anchors(cfg.anchor / "anchors.jsonl")):
                raise RedactionAborted(f"redaction paused: {out.name} not anchored yet; old file kept")
            sg.path.unlink()
            fsync_dir(cfg.logs)
            done.append({"old": sg.path.name, "new": out.name})
        # 6. every other retained text store
        if other_stores:
            other_stores(rid, request_ids, fields, dry=False)
        return {"redaction_id": rid, "files": done, "targets": sum(len(p[4]) for p in plan), "stores": changes,
                "finished_earlier": finished}

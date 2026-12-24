# Deploy-1 — internal staff lookup on this machine (phase 1a)

Spec: `docs/MILESTONES.md` → "Deploy-1" (rev 4, 2026-10-29). Phase **1a** = the app plus its automated tests, with
synthetic users, logs and corpus only. **Not in 1a:** real staff use and real logs (1b, after O1 and O2), answer mode
on real hardware (1c), and anything AWS / domain / SSO (Deploy-2).

Search mode lists document passages with citations and generates no answer. Only tier L3 (internal) is approved for
real serving. Lower tiers exist as a data model and are tested on a synthetic corpus; their isolation is **not proven**
(item 12a).

## Layout

| Path | Role (spec item) |
|---|---|
| `config.py` | state root and paths, refusal inside a git tree, service window (10, 26) |
| `access_levels.json` | doc_id → min level; a missing doc is L4 (11) |
| `tiers.py` | per-tier store build/verify, route wrap, record-level classifier (12, 19) |
| `search.py` | search mode over a tier store; parity with `retrieve.retrieve()` (4, 30a) |
| `parity.py` | runs the 547-question parity (30a) |
| `worker.py` | RAG worker: one per tier, Unix socket, serial queue, `except BaseException` boundary (2, 7) |
| `answer.py` | answer-mode contract and enabling rules, stub generator (5, 30c/d) |
| `app.py` | FastAPI web process: login, ask, feedback, history, admin, RD view, single log writer (2, 8, 10, 17, 18, 25) |
| `auth.py` | accounts (scrypt), sessions, CSRF, lockout, user levels plus `audit_tiers.jsonl` (10, 15) |
| `conversations.py` | service desk (`DEXRAG_DESK=1`): each account's own conversations, read from the request log (see below) |
| `inputs.py` | NFKC, length and token checks, PII flag (6, 20) |
| `logstore.py` | hash-chained day files, digest handoff, crash-recoverable closure, verifier, redaction (16) |
| `anchor.py` | the `dexrag-anchor` program; reads only the handoff directory (16) |
| `docgap.py` | weekly RD view; monthly AI-allowlisted export; errata candidates (21, 23) |
| `curate.py` | de-identification and the curator candidate CLI (22) |
| `release.py` | immutable releases, `current` symlink, rollback (28) |
| `ops.py` | TLS, start gate, backup and restore, daily summary (9, 25, 26, 27) |
| `usage.py` | weekly report on use and effect for a manager, and the list of questions behind it; run by hand on a copy of the state folder, with `--manifest` (the file next to the backup's tar), or the last day's host hours stay `UNKNOWN` |
| `install/` | `install.sh`, systemd units and timers, `dexrag-ctl` — **run by the operator as root** |
| `requirements-deploy.txt` | web dependencies pinned with hashes (3) |

## Rulings applied (claude_2 decision 16, 2026-10-29)

- **NFKC (item 6):** the empty / length / token checks and the logged `question_nfkc` use the NFKC form; the text sent
  to search is the original (control characters stripped), so search stays identical to `retrieve.retrieve()` (30(a)).
  The rerank token cap is checked on both forms.
- **Empty:** a question is empty when nothing is left after removing format characters (Cf, e.g. U+200B) and whitespace.
- **Rate limit:** status `rejected_rate` (HTTP 429, error_class `RateLimit`), counted apart from `rejected_busy`
  (queue full, 503) in the admin metrics (25), the load / soak report (34) and the pilot numbers (36).
- **Redaction (item 16):** a redacted record carries only `redacted_by` and `content_sha256`; it no longer matches its
  `sha256`, and the verifier accepts it only with a matching redaction record (same old sha256, same new content hash,
  approved fields) and an anchor made before the redaction that covers the original record. Every record carries a
  random `nonce` inside its hash; a redaction replaces it with the text, so no stored hash (record, package id, binding)
  lets a guessed name or question be confirmed. Packages lose their binding hashes and are renamed `redacted-<id>-<n>.json`.

## Conversations (service desk, `DEXRAG_DESK=1`)

- Store: the request records in `<state>/logs/` and nothing else. Each carries `conversation_id` and `view` (the reply as the page
  got it, without `trace` / `truth`); opening a conversation reads those records and calls no model. Records without a
  `conversation_id` are not listed.
- Access: the owner only, checked in one place (`Conversations.mine`) for the list, the content, a follow-up question and the
  removal. Another account's id, an unknown id and a removed one get the same 404, for every role.
- 「從清單移除」 writes one `conversation_removed` record. The request records are kept.
- Retention: that of the log. Nothing expires by itself (O2 is open); backups are kept 35 days; `deploy.redact person` erases
  `view` with the other text fields, and an erased turn is not shown.
- **After a rollback to `3d6497e` or earlier, do not run `deploy.redact`:** those releases do not know `view`, so the erased
  person's questions and replies would stay in it. Switch back to a release with `deploy/conversations.py` first.
- A username is never given to a second person: `deploy.auth add` refuses a name that has records in the log, because the
  history (`/api/history` and the conversations) is found by username.

## Development environment and tests (as `ben`, no root)

```bash
cd /data/Dexmart/rag
python3 -m venv deploy/.venv
echo /data/Dexmart/rag/.venv/lib/python3.14/site-packages > deploy/.venv/lib/python3.14/site-packages/_rag_base.pth
deploy/.venv/bin/pip install --require-hashes -r deploy/requirements-deploy.txt
deploy/.venv/bin/python -m unittest discover -s deploy/tests -t .
```

- The `.pth` file lets the worker load torch and OpenVINO from `rag/.venv`. The web process never imports them.
- `deploy/.venv/` is gitignored (`.venv/`).
- Tests use temporary state roots outside the git tree. They never touch `/var/lib/dexmart-rag`.
- Tests that need the real OS users (`dexrag`, `dexrag-anchor`) skip with a stated reason until `install.sh` has run.
- Tests that need the iGPU skip when a non-desktop process holds `/dev/dri/renderD128` or the time is after 22:30.

## Install (operator, once, as root — after 1a is accepted)

```bash
sudo /data/Dexmart/rag/deploy/install/install.sh --host <LAN hostname> --ip <LAN IP> --subnet <office CIDR>
```

What it does, in order:
1. Creates system users `dexrag` and `dexrag-anchor` with no login shell. `dexrag` is added to `render` only, for the iGPU. The script refuses if `dexrag` is in `dialout`, `can`, `sudo` or `plugdev`, or if `ben` is in either service group.
2. Creates the directories:
   - `/var/lib/dexmart-rag`: 0700, `dexrag`
   - handoff: 2750, `dexrag:dexrag-anchor`
   - anchor: 0755, `dexrag-anchor`; `anchors.jsonl` 0644
   - export `/var/lib/dexmart-rag-export/ai`: 0755, the only log-derived path `ben` can read
   - `/data/backup/dexmart-rag`: 0700
   - `/opt/dexmart-rag/releases`
3. Copies the code to `/opt/dexmart-rag/app`, leaving out `.git`, sealed sets, reviews, PDFs and `spike/`.
4. Sets up Python:
   - `/opt/dexmart-rag/venv-base` is a copy of `rag/.venv` (torch CPU, sentence-transformers, transformers, openvino, tokenizers, psutil).
   - `/opt/dexmart-rag/venv` is a new venv with a `.pth` pointing at `venv-base`. The web dependencies are installed with `--require-hashes`.
5. Copies the three pinned Hugging Face snapshots (granite, gte-rr, new-impl) into `/var/lib/dexmart-rag/hf-cache`.
6. Writes `/etc/dexmart-rag.env` (all `DEXRAG_*` paths, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`).
7. Creates TLS with a local CA: `python -m deploy.ops tls`, run as `dexrag`. The CA certificate is copied to `/opt/dexmart-rag/dexmart-rag-ca.crt`.
8. Sets up the firewall:
   - `ufw` allows 8443/tcp from the office subnet only.
   - `ufw` cannot match by user, so an nftables rule `meta skuid dexrag` limits `dexrag`'s outbound traffic to loopback plus replies.
9. Builds the tiers and the first release, then switches to it: `deploy.tiers build`, `deploy.release build`, `deploy.release switch`.
10. Installs and enables the systemd units:

| Unit | When / what |
|---|---|
| `dexmart-rag-web.service` | always up; HTTPS 8443; shows 「服務時間外」 outside the window |
| `dexmart-rag-worker@L3.service` | started by `…-worker-start.timer` on weekdays every 10 min, 09:00–22:20, only when `deploy.ops start-gate` passes (window, no non-desktop iGPU holder, RAM ≥ need + 1 GB); every refusal goes to `run/start-gate.log` |
| `…-worker-stop.timer` / `…-worker-kill.timer` | stop at 22:30; SIGKILL at 22:40 at the latest |
| `dexmart-rag-anchor.timer` | every 10 min, as `dexrag-anchor`; the state root is inaccessible to it |
| `…-daily.timer` 22:45, `…-backup.timer` 23:00 | daily summary (numbers and anchor line only); tar plus sha256 manifest, kept 35 days |
| `…-docgap-rd.timer` (Sat), `…-docgap-export.timer` (2nd of the month) | RD view; immutable monthly AI export |

Afterwards, create the first admin:
`runuser -u dexrag -- env $(xargs < /etc/dexmart-rag.env) /opt/dexmart-rag/venv/bin/python -m deploy.auth add <user> --display-name <name> --role admin`
(password on stdin, at least 12 characters).

Operator control: `dexrag-ctl stop|start|status|backup|daily|verify`. `dexrag-ctl stop` stops the worker at once and frees the iGPU.

Releases and rollback:
- `python -m deploy.release build`, run the smoke set on a side port, then `python -m deploy.release switch <id>` and restart.
- To roll back, run `switch` with the previous id (the `previous` symlink) and restart the services.

## Pack and one-command install (S5, Cloud-Trial-1 CT-1 / CT-2 / CT-3)

```bash
# on a development machine: one tarball for one commit (committed files only; sealed sets, reviews, PDFs, eval questions, secrets never enter)
bash cloudtrial/pack.sh <commit> --models <t48-config or {role: [id, revision]} JSON> --out <dir> [--freeze venv-llm.freeze.txt] [--t48-config FILE]
bash cloudtrial/pack.sh --check <dir>/cloudtrial-<commit12>.tgz        # recompute every sha256, deny list, whitelist

# on the host, as root (the NVIDIA driver must already work; it is not installed here)
sudo bash cloudtrial/install_all.sh --pack cloudtrial-<commit12>.tgz --host <name> --ip <IP> --subnet <CIDR> [--web-port N]
```

`install_all.sh` is idempotent (second run: no extract, no download, no venv build) and ends in `install.sh --backend t48 --enable-at-boot`:
vLLM, web, `worker@L3`, the uptime unit, all timers and `dexmart-rag-nft.service` (loads the dexrag outbound rule; the host's own `nftables.service` is left alone) are enabled, and the units order themselves after
`network-online.target` (web, vLLM) and after vLLM and web (worker). Without `--enable-at-boot` the t48 install only starts the units.
Not yet run on a real host: see `docs/briefs/2026-12-09/s5_pack.result.md`.

## Operator items (spec item 37; raised only when blocking)

- **O1** pilot users, and whether IT must consent to the 8443 LAN port (blocks 1b)
- **O2** retention / erasure (24-month redaction proposal); real-name logging is blocked until it is decided
- **O3** whether de-identified, curator-checked real questions may enter `eval/` (blocks promotion only)
- **O4** whether staff questions may count toward the final acceptance set (blocks nothing now)
- **O5** off-machine backup location (risk reported; until then backups share this machine's failure domain)
- **O6** the human curator (blocks curation and the 1b quality sample)
- **O7** a Claude Code deny rule for `/var/lib/dexmart-rag/` and the RD view (agents cannot set their own permissions)

---

## 給試用同仁：安裝內部憑證（一頁說明）

網址：`https://<主機名稱>:8443`（只限公司內網）。第一次使用前，請先安裝管理者提供的 `dexmart-rag-ca.crt`，
瀏覽器才會信任這個內部網站。

- **Windows**：
  1. 雙擊 `dexmart-rag-ca.crt`，選「安裝憑證」→「本機電腦」。
  2. 選「將所有憑證放入以下的存放區」→「受信任的根憑證授權單位」，然後按「完成」。
  3. 重新開啟瀏覽器。
- **macOS**：
  1. 雙擊檔案，加入「鑰匙圈存取」的「系統」鑰匙圈。
  2. 在清單中找到 *Dexmart RAG local CA*，雙擊後把「信任」設為「永遠信任」。
  3. 重新開啟瀏覽器。
- **Firefox**：設定 → 隱私權與安全性 → 憑證 → 檢視憑證 → 憑證機構 → 匯入，勾選「信任此憑證來識別網站」。

使用須知：
- 帳號由管理者建立。密碼至少 12 個字元。連續輸錯 5 次會鎖定 15 分鐘。
- 提問會連同您的姓名記錄，用於改善技術文件。請勿貼上客戶個人資料。
- 本系統是**搜尋模式**：只列出文件段落和頁碼，不產生答案。請核對原文。
- 服務時間是平日 09:00–22:30。

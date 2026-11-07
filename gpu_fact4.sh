#!/usr/bin/env bash
# Fact-4: source rebuild -> F3 first score -> F2 修正後 -> 206 -> dev150.
set -euo pipefail
cd "$(dirname "$0")"

# One embedded driver keeps the pack and host helpers in this allowed new file.
# Pack/list/dry-run use stdlib only. Host PATH selects the existing GPU venv.
driver() {
python3 - "$@" <<'PY'
import argparse
import collections
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import traceback

ROOT = Path.cwd()
WORK = ROOT / 'gpu_job/fact4'
INDEX = ROOT / 'index_fact4'
STAGES = ('index', 'f3', 'f2', 'hw1', 'dev')
MODEL = 'qwen3.6-27b-int4'

def rows(p):
    return [json.loads(s) for s in Path(p).read_text('utf-8').splitlines() if s.strip()]

def atomic(p, value):
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(p)

def names():
    # No previous index, embeddings, rerank scores, answers, DEMO or reasoning data.
    patterns = ('*.py', 'eval/*.py', 'mvp4_prompts/*.txt', 'terminology.json',
                'short_refs.json', 'product_registry.json', 'corpus.json',
                'eval/results/GPU1_freeze.json', 'eval/mvp3_dev.jsonl',
                'index/lookup_v3.jsonl', 'index/spec_v3.jsonl',
                'corpus_v3/build.py', 'corpus_v3/verify.py', 'corpus_v3/docs.json',
                'corpus_v3/corpus.json', 'corpus_v3/product_registry.json',
                'corpus_v3/ai_rulings.json', 'corpus_v3/src/*.md', 'gpu_fact4.sh')
    found = sorted({p.relative_to(ROOT).as_posix() for g in patterns for p in ROOT.glob(g)
                    if p.is_file() and not p.name.startswith('test_')})
    required = ('gpu_fact4.sh', 'fact2_gpu.py', 'mvp4.py', 'mvp3_gpu.py', 'retrieve.py',
                'embed.py', 'ingest.py', 'mvp_index.py', 'llm1_host.py', 'eval/benchmark.py',
                'eval/mvp3_dev.jsonl', 'eval/results/GPU1_freeze.json',
                'corpus_v3/build.py', 'corpus_v3/verify.py', 'corpus_v3/docs.json',
                'corpus_v3/corpus.json', 'corpus_v3/product_registry.json',
                'index/lookup_v3.jsonl', 'index/spec_v3.jsonl')
    if any(n not in found for n in required) or not any(n.startswith('corpus_v3/src/') for n in found):
        raise ValueError('incomplete source manifest')
    # The build may only write generated corpus files directly under corpus_v3.
    manifest = json.loads((ROOT / 'corpus_v3/corpus.json').read_text())
    for doc in manifest['documents']:
        md = doc['markdown']
        if not isinstance(md, str) or Path(md).name != md or not md.endswith('.md'):
            raise ValueError('nonlocal corpus markdown path')
        if 'corpus_v3/src/' + md not in found:
            raise ValueError('missing cleaned source')
    return found

def pack(args):
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--out', type=Path)
    ap.add_argument('--f3', type=Path)
    ap.add_argument('--f2', type=Path, default=Path('/data/mvp8-sealed/mvp8_holdout.jsonl'))
    ap.add_argument('--hw1', type=Path, default=Path('/data/hw1-sealed/hw1_holdout.jsonl'))
    a = ap.parse_args(args)
    ns = names()
    extra = {'sealed/mvp9_questions.jsonl': a.f3, 'sealed/mvp8_questions.jsonl': a.f2,
             'sealed/questions.jsonl': a.hw1}
    if a.list:
        print('\n'.join(ns + list(extra)))
        print('fact4 listing: sealed inputs not opened; no index/cache packed')
        return
    if a.f3 is None or a.out is None or a.out.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('--f3 and an --out outside the repository are required')
    payloads = {}
    counts = {}
    for n, p in extra.items():
        qs = rows(p)
        expected = 206 if n == 'sealed/questions.jsonl' else None
        if (len(qs) != expected if expected else len(qs) < 200):
            raise ValueError('invalid question count')
        if (len({q['id'] for q in qs}) != len(qs) or
                any(not isinstance(q['id'], str) or not isinstance(q['question'], str) or
                    not q['question'].strip() for q in qs)):
            raise ValueError('invalid question rows')
        payloads[n] = p.read_bytes()
        counts[n] = len(qs)
    if len(rows(ROOT / 'eval/mvp3_dev.jsonl')) != 150:
        raise ValueError('expected dev150')
    # Exclusive creation preserves every first pass; all archive members regular.
    with a.out.open('xb') as stream:
        a.out.chmod(0o600)
        with tarfile.open(fileobj=stream, mode='w:gz', dereference=True) as archive:
            for n in ns:
                archive.add(ROOT / n, arcname=n, recursive=False)
            for n, data in payloads.items():
                info = tarfile.TarInfo(n)
                info.size, info.mode = len(data), 0o600
                archive.addfile(info, io.BytesIO(data))
    print('fact4 packed counts: ' + json.dumps(counts))

def summary():
    result = {'model': MODEL, 'tier': 40, 'max_model_len': 24576, 'twin': 0,
              'official_F3': 'f3 (first score)', 'F2': 'f2 (修正後)',
              'index_dir': 'index_fact4', 'stages': {},
              'regression_baseline': 'Fact-2 C1 twin0: dev150 150/150; 206 200/206; errors 0',
              'judging': 'correctness and errors await independent judges'}
    for name in STAGES:
        part = WORK / name
        state = ('complete' if (part / 'COMPLETE').exists() else
                 'incomplete' if (part / 'STARTED').exists() else 'not_started')
        entry = result['stages'][name] = {'state': state}
        if (part / 'answers.jsonl').exists():
            rs = rows(part / 'answers.jsonl')
            entry.update(n=len(rs), statuses=dict(collections.Counter(r['status'] for r in rs)))
    if (INDEX / 'report.json').exists():
        result['chunks'] = json.loads((INDEX / 'report.json').read_text())['total_chunks']
    result['updated_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    atomic(WORK / 'summary.json', result)

def host(cmd, args):
    # Bind retrieval before importing consumers with derived paths/default args.
    # No source patch, symlink, or write to index_mvp3 (local or DEMO).
    import retrieve
    retrieve.INDEX = INDEX
    retrieve.EMBEDDINGS = INDEX / 'embeddings'
    retrieve.benchmark.CHUNKS = INDEX / 'chunks.jsonl'
    if cmd == 'index':
        import ingest
        import embed
        INDEX.mkdir()  # fresh, never delete/reuse an existing index
        report = ingest.ingest(retrieve.MANIFEST, INDEX)
        meta = retrieve.EMBEDDINGS / 'bge-m3/meta.json'
        meta.parent.mkdir(parents=True)
        atomic(meta, {'revision': embed.M3['revision'], 'license': 'mit'})
        print('fact4 chunks:', report['total_chunks'], flush=True)
    elif cmd == 'embed':
        # Reuse embed.main with the remapped paths and existing pinned meta.
        import embed
        sys.argv = ['embed.py', '--model', args[0]]
        embed.main()
    elif cmd == 'rerank':
        import mvp3_gpu
        end = datetime.datetime.fromisoformat(args[0]).timestamp()
        result = mvp3_gpu.rerank(end)
        if result['scored'] != result['pairs']:
            raise RuntimeError('incomplete rerank')
    elif cmd in ('prepare', 'render'):
        import fact2_gpu
        getattr(fact2_gpu, cmd)(Path(args[0]), Path(args[1]))
    else:
        raise ValueError('unknown driver command')

cmd = ''
try:
    cmd, *args = sys.argv[1:]
    if cmd == 'pack':
        pack(args)
    elif cmd == 'summary':
        summary()
    elif cmd == 'preflight':
        if ROOT.resolve() != Path('/home/ubuntu/fact4') or ROOT.is_symlink():
            raise ValueError('host job must be /home/ubuntu/fact4')
        if any(p.is_symlink() for p in ROOT.rglob('*')):
            raise ValueError('symlinks in host job')
        if INDEX.exists() or (ROOT / 'index_mvp3').exists():
            raise ValueError('prior index in job')
    else:
        host(cmd, args)
except (Exception, SystemExit) as exc:
    if isinstance(exc, SystemExit) and exc.code in (None, 0):
        raise
    # run() redirects stderr to this stage's private log. fd 3 retains the
    # public progress stream; only the fixed message and class go there.
    if cmd in ('index', 'embed', 'rerank', 'prepare', 'render'):
        traceback.print_exc(file=sys.stderr)
    try:
        public = os.fdopen(os.dup(3), 'w')
    except OSError:  # direct --driver/--pack invocation
        public = sys.stdout
    print('fact4 driver failed (' + type(exc).__name__ + ')', file=public, flush=True)
    sys.exit(1)
PY
}

case "${1:-}" in
  --pack) shift; driver pack "$@"; exit ;;
  --dry-run)
    echo 'Fact-4: /home/ubuntu/fact4 only; inactive DEMO; existing read-only venvs; HF offline'
    echo 'index_fact4 full rebuild + bge-m3/m3 -> F3 first -> F2 修正後 -> 206 -> dev150'
    echo 'TWIN=0; fact only; int4 tier=40 max-len=24576; no live stage; no resume'
    echo 'DONE on exit/error/deadline -> sudo shutdown -h +15; watcher fetches then EC2 stop'
    exit ;;
  --driver) shift; driver "$@"; exit ;;
esac

# Refusals before claiming the job must never shut down an active DEMO.
[ "$PWD" = /home/ubuntu/fact4 ] || { echo 'fact4 refused: use /home/ubuntu/fact4'; exit 1; }
driver preflight
DEMO_STATE=$(systemctl is-active dexmart-demo 2>/dev/null || true)
case "$DEMO_STATE" in
  inactive|failed) ;;
  *) echo 'fact4 refused: stop dexmart-demo and verify inactive state first'; exit 1 ;;
esac
umask 077
mkdir -p gpu_job
mkdir gpu_job/fact4 || { echo 'fact4 refused: prior job exists; preserve first pass'; exit 1; }
WORK=gpu_job/fact4
for stage in index f3 f2 hw1 dev; do mkdir "$WORK/$stage"; done
STARTED=$(date -u +%FT%TZ)
# The parent owns finalization, outside timeout's process group. This also runs
# when the child is killed at its deadline. No replay/resume of a partial F3.
finish() {
  status=$?
  trap - EXIT INT TERM
  set +e
  driver summary >>"$WORK/finalize.stderr.log" 2>&1
  printf '{"started_utc":"%s","ended_utc":"%s","exit_status":%s}\n' \
    "$STARTED" "$(date -u +%FT%TZ)" "$status" >"$WORK/DONE.tmp"
  mv "$WORK/DONE.tmp" "$WORK/DONE"
  sudo shutdown -h +15 >>"$WORK/shutdown.log" 2>&1
  exit "$status"
}
trap finish EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
DEADLINE=${1:?give an ISO deadline with timezone}
END=$(date -d "$DEADLINE" +%s)
REMAIN=$((END - $(date +%s)))
[ "$REMAIN" -gt 0 ] || { echo 'fact4 stopped: deadline'; exit 1; }
# Run the owned job in a separate process group, bounded with its model workers.
# The child does not own the final trap or create a second work directory.
export FACT4_HOST_CHILD=1
# Re-enter through a dedicated function exported to bash; no executable variable.
job() {
  set -euo pipefail
  export PYTHONDONTWRITEBYTECODE=1
  unset PYTHONPATH PYTHONHOME DEXRAG_REASON DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT DEXRAG_QFILE DEMO_REPLAY
  export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 DEXRAG_DEVICE=cuda SKIP_ID=1
  export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
  export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
  for executable in /home/ubuntu/rag/.venv-llm/bin/python /home/ubuntu/rag/.venv-gpu/bin/python3; do
    [ -x "$executable" ] || { echo 'fact4 stopped: existing DEMO venv missing'; exit 1; }
  done
  export PATH="/home/ubuntu/rag/.venv-gpu/bin:$PATH"
  for file in sealed/mvp9_questions.jsonl sealed/mvp8_questions.jsonl sealed/questions.jsonl eval/mvp3_dev.jsonl; do
    [ -s "$file" ] || { echo 'fact4 stopped: missing input'; exit 1; }
  done
  run() { "$@" 3>&1 >>"$part/stderr.log" 2>&1; }
  part="$WORK/index"
  touch "$part/STARTED"
  echo 'fact4 index: source rebuild and full document re-embedding'
  run python3 corpus_v3/build.py
  run driver index
  # F3 query representations are built here along with all corpus documents.
  # Its private build diagnostics are fetched to the F3 sealed destination.
  export DEXRAG_QFILE="$PWD/sealed/mvp9_questions.jsonl"
  run driver embed bge-m3
  run driver embed m3
  touch "$part/COMPLETE"
  driver summary
  for stage in f3 f2 hw1 dev; do
    case "$stage" in
      f3) qfile="$PWD/sealed/mvp9_questions.jsonl" ;;
      f2) qfile="$PWD/sealed/mvp8_questions.jsonl" ;;
      hw1) qfile="$PWD/sealed/questions.jsonl" ;;
      dev) qfile="$PWD/eval/mvp3_dev.jsonl" ;;
    esac
    export DEXRAG_QFILE="$qfile"
    part="$WORK/$stage"
    mkdir "$part/llm"
    touch "$part/STARTED"
    echo "fact4 $stage batch"
    for lane in bge-m3 m3; do run driver embed "$lane"; done
    run driver rerank "$DEADLINE"
    run driver prepare "$qfile" "$part"
    run env -u DEXRAG_MVP /home/ubuntu/rag/.venv-llm/bin/python llm1_host.py requests \
      --file "$part/requests.jsonl" --model qwen3.6-27b-int4 --out-dir "$part/llm" \
      --max-len 24576 --batch 8 --tier 40 --deadline "$DEADLINE"
    run driver render "$qfile" "$part"
    touch "$part/COMPLETE"
    driver summary
  done
  echo 'fact4 all stages complete; correctness awaits independent judges'
}
export -f driver job
export WORK DEADLINE
# Keep sealed diagnostics in stage stderr.log; this log contains fixed progress only.
timeout --signal=TERM --kill-after=20s "${REMAIN}s" bash -c job </dev/null >"$WORK/fact4.log" 2>&1

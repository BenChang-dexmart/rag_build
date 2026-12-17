# E 單組量測

PM 啟動前先提交 E 與啟動器。遠端 /home/ubuntu/e1 使用 HEAD，沿用 run2 開發題 729 筆與 gate4 G3 診斷 200 筆的 matrix、chunk_ids。dev/e1/provenance.json 記錄 evctx、engine、revision 與兩份 index SHA。

reader1/a2 的 elapsed_s 為 4024.86 秒，重放約 67 分鐘。模型已快取時預留 90 分鐘含上傳、啟動與回收。E 的長度影響尚未量測，缺快取另計下載時間。

eval/replay 非部署測試改前 23 過、改後 24 過，兩次失敗清單皆空。中間新增 test_e1_matches_a2 先因 session 不接受 e1 而失敗。bash -n 通過。未執行遠端量測。

## bash gpu_e1.sh --dry-run

```text
Taiwan 21:00 cap 300m; df / >=40 GiB for FP8; pinned FP8 snapshot
fetch dev -> /data/Dexmart/rag/gpu_job/e1/ ; g3 -> /data/gate4-sealed/run/e1/ ; self-stop sudo shutdown -h now
e1 /home/ubuntu/rag/.venv-llm/bin/vllm serve Qwen/Qwen3.8-27B-FP8 --revision c3a462cc3d38cf351f3b26cbd763469eeb74ef81 --tokenizer-revision c3a462cc3d38cf351f3b26cbd763469eeb74ef81 --seed 0 --generation-config vllm --port 8000 --host 127.0.0.1 --max-model-len 24576 --max-num-seqs 16 --gpu-memory-utilization 0.92 --language-model-only then anyOf smoke
env DEXRAG_EVCTX=1 /home/ubuntu/rag/.venv-llm/bin/python -m eval.replay.replay --matrix /home/ubuntu/gate4/out/g3_facts/matrix.jsonl --questions /home/ubuntu/gate4/sealed/facts.jsonl --index-root . --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.8-27B-FP8 --think off --fact-max-tokens 2000 --s1-max-tokens 4000 --concurrency 16 --deadline '<epoch>' --out g3/e1/replay
env DEXRAG_EVCTX=1 /home/ubuntu/rag/.venv-llm/bin/python -m eval.replay.replay --matrix '*/matrix.jsonl' --index-root . --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.8-27B-FP8 --think off --fact-max-tokens 2000 --s1-max-tokens 4000 --concurrency 16 --deadline '<epoch>' --out dev/e1/replay
```

## 啟動器差異

根目錄、回收位置與衝突提示改用 e1。實跑與預覽均指定 --e1，下載提示改為固定版本。移除 feas1 覆蓋以保留 HEAD 的 reader 與 replay。複製、校驗與遠端啟動均引用新腳本。SSH、關機、截止與 cap 沿用原設定。

```diff
--- gpu_reader.sh
+++ gpu_e1.sh
@@ -4,9 +4,9 @@
 umask 077
 cd "$(dirname "$0")"
 host=ubuntu@127.0.0.1
-root=/home/ubuntu/reader1
-dev=/data/Dexmart/rag/gpu_job/reader1/
-sealed=/data/gate4-sealed/run/reader/
+root=/home/ubuntu/e1
+dev=/data/Dexmart/rag/gpu_job/e1/
+sealed=/data/gate4-sealed/run/e1/
 remote() {
   ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=15 "$host" "$@"
 }
@@ -38,7 +38,7 @@
   export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1
   export VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
   unset DEXRAG_REASON DEXRAG_REASON_THINK DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT
-  timeout -k 5 "$(( $2 - EPOCHSECONDS - 35 ))" /home/ubuntu/rag/.venv-llm/bin/python -m eval.replay.reader "$(($2-75))"
+  timeout -k 5 "$(( $2 - EPOCHSECONDS - 35 ))" /home/ubuntu/rag/.venv-llm/bin/python -m eval.replay.reader "$(($2-75))" --e1
   exit
 fi
 
@@ -52,10 +52,10 @@
 deadline=${1:-21:00}
 cap=${2:-300}
 [[ $# -le 2 && $deadline =~ ^([01][0-9]|2[01]):[0-5][0-9]$ && ! $deadline > 21:00 && $cap =~ ^[1-9][0-9]{0,2}$ && $cap -le 300 ]] || exit 2
-echo "Taiwan $deadline cap ${cap}m; df / >=40 GiB for FP8; background snapshot at a0"
+echo "Taiwan $deadline cap ${cap}m; df / >=40 GiB for FP8; pinned FP8 snapshot"
 echo "fetch dev -> $dev ; g3 -> $sealed ; self-stop sudo shutdown -h now"
 if (( dry )); then
-  /data/Dexmart/rag/.venv/bin/python -m eval.replay.reader --dry-run
+  /data/Dexmart/rag/.venv/bin/python -m eval.replay.reader --dry-run --e1
   exit
 fi
 end=$(TZ=UTC-8 date -d "today $deadline" +%s)
@@ -64,7 +64,7 @@
 # A timer survives loss of the tunnel or launcher, including during upload.
 remote "umask 077; if test -d $root && ! test -f $root/dev/DONE; then exit 3; fi; mkdir $root || exit 2; sudo systemd-run --timer-property=AccuracySec=1s --on-active=$((end-EPOCHSECONDS))s /usr/sbin/shutdown -h now" || {
   rc=$?
-  if (( rc == 3 )); then trap - EXIT; echo "reader1 root exists, check existing job and shutdown" >&2; fi
+  if (( rc == 3 )); then trap - EXIT; echo "e1 root exists, check existing job and shutdown" >&2; fi
   exit "$rc"
 }
 tmp=$(mktemp -d)
@@ -86,22 +86,21 @@
                 "*.py", ":(glob)*.json", "corpus_v3/*.json", "corpus_v3/src/*.md",
                 "eval/results/GPU1_freeze.json", "llm1_prompts", "mvp4_prompts", *QUESTION_FILES], check=True)
 PYTHON
-cp gpu_reader.sh "$tmp/"
+cp gpu_e1.sh "$tmp/"
 (
   cd /data/Dexmart/rag/gpu_job/run2/out
   matrices=(*/matrix.jsonl)
   [[ $(cat "${matrices[@]}" | wc -l) == 729 ]]
-  tar czf "$tmp/data.tgz" "${matrices[@]}" -C /data/tmp/dx/cand3 index/lookup_v3.jsonl index_mvp3/chunks.jsonl \
-    -C /data/tmp/dx/feas1 eval/replay/{replay,reader}.py
+  tar czf "$tmp/data.tgz" "${matrices[@]}" -C /data/tmp/dx/cand3 index/lookup_v3.jsonl index_mvp3/chunks.jsonl
 )
 (
   cd "$tmp"
-  sha256sum engine.tgz data.tgz gpu_reader.sh commit index.sha256 >inputs.sha256
+  sha256sum engine.tgz data.tgz gpu_e1.sh commit index.sha256 >inputs.sha256
   tar cf - . | remote "cd $root && tar xf -"
 )
 rm -rf "$tmp"
 mkdir -p "$dev" "$sealed"
-remote "cd $root && mkdir dev g3 && (setsid nohup bash gpu_reader.sh --host $end </dev/null >g3/driver.log 2>&1 &)"
+remote "cd $root && mkdir dev g3 && (setsid nohup bash gpu_e1.sh --host $end </dev/null >g3/driver.log 2>&1 &)"
 trap - EXIT
 # Only the sealed destination receives server/driver logs. Pull again after DONE.
 fetch() {
```

#!/bin/bash
# rt.sh TREE OUT: the tests near the change, one process per file, failure list to OUT
T=$1; O=$2; : > $O; mkdir -p /data/tmp/dx/sys1/tmp-speed/tt
cd $T
for f in test_s1_gate.py test_s1_protocol.py test_s1_same.py test_section_named.py test_answer1.py test_flow.py test_oneseries.py test_phrasing.py test_asked.py eval/v1fast/test_v1fast.py eval/h1/test_h1.py eval/sys1/test_sys1.py demo/test_demo.py deploy/tests/test_t48.py deploy/tests/followup_t48.py $EXTRA; do
  py=/data/Dexmart/rag/.venv/bin/python; case $f in deploy/*) py=/data/Dexmart/rag/deploy/.venv/bin/python;; esac
  echo "== $f" >> $O
  flock /data/tmp/dx/sys1/.heavy.lock env -u PYTHONPATH PYTHONPATH=/usr/lib/python3/dist-packages PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 DEXRAG_MVP=3 HF_HUB_OFFLINE=1 TMPDIR=/data/tmp/dx/sys1/tmp-speed/tt timeout 500 $py -m pytest -q -p no:cacheprovider --tb=line -rfE $f 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error" >> $O
done

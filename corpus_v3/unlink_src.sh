#!/bin/bash
# Turn corpus_v3/src/*.md symlinks (made by run_job.sh) back into regular files before a commit.
cd "$(dirname "$0")/src" && for f in *.md; do [ -L "$f" ] && cp --remove-destination "$(readlink -f "$f")" "$f"; done; find . -type l | wc -l

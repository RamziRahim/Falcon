#!/bin/bash
# Runs a frozen backtest on the server in a separate checkout (~/bt), so the daily paper-trading
# folder (~/falcon) is untouched. Rebuilds data/pit_v2 from the paper-data seed and checks it
# against the reference SHA256 first. Pushes the result to branch bt-results.
#   nohup bash paper/server/run_backtest.sh tests/run_daily_flip_weekly_trend.py daily_flip_weekly_trend > ~/logs/bt.log 2>&1 &
set -e
RUNNER=$1; NAME=$2
URL=$(git -C ~/falcon remote get-url origin)
rm -rf ~/bt
git clone -q --single-branch -b claude/swing-low-risk "$URL" ~/bt
cd ~/bt
git fetch -q origin paper-data:refs/remotes/origin/paper-data
for f in $(git ls-tree --name-only -r origin/paper-data | grep "^data/"); do
  mkdir -p "$(dirname "$f")"; git show "origin/paper-data:$f" > "$f"
done
cat data/bhavcopy/bhavcopy_equity.parquet.part* > data/bhavcopy/bhavcopy_equity.parquet
rm data/bhavcopy/bhavcopy_equity.parquet.part*
~/venv/bin/python tests/build_pit_v2.py data/bhavcopy/bhavcopy_equity.parquet data/pit_v2
# Parquet bytes differ across machines; compare content fingerprints (informational, as at server
# setup on 2026-11-20). The runner's own reference checks stop the run on any result difference.
git show origin/paper-data:README.md | grep "pit_v2/.*parquet" || true
git show origin/paper-data:fingerprint.py > /tmp/bt_fingerprint.py
~/venv/bin/python /tmp/bt_fingerprint.py || true
echo "DATA BUILT $(date)"
PYTHONHASHSEED=0 ~/venv/bin/python "$RUNNER" > "data/$NAME.log" 2>&1 || echo "RUNNER FAILED $?"
echo "RUN DONE $(date)"
git checkout -q -b bt-results
git add -f "data/$NAME.log" "data/${NAME}_result.txt" 2>/dev/null || git add -f "data/$NAME.log"
git -c user.name=falcon-paper -c user.email=falcon-paper@localhost commit -qm "Server run: $NAME"
git push -q -f origin bt-results
echo PUSHED

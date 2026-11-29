#!/bin/bash
# Pushes the server-built data/pit_v2 (from ~/bt) to branch pit-v2-data in <90 MB parts,
# so a smaller workspace can load it without rebuilding.
set -e
cd ~/bt
rm -rf /tmp/pitpush && mkdir -p /tmp/pitpush/pit_v2
for f in data/pit_v2/*; do split -b 90m -d "$f" "/tmp/pitpush/pit_v2/$(basename "$f").part"; done
cd /tmp/pitpush && git init -q && git checkout -q -b pit-v2-data
git add . && git -c user.name=falcon-paper -c user.email=falcon-paper@localhost commit -qm "pit_v2 built on the server from paper-data seed (2026-11-29)"
git push -q -f "$(git -C ~/falcon remote get-url origin)" pit-v2-data
echo PUSHED

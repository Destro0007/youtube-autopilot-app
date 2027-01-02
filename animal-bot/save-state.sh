#!/usr/bin/env bash
# Keeps the channel's memory. Run it from the channel's own project.
set -euo pipefail
[ -f state.json ] || exit 0
python3 -m json.tool state.json >/dev/null
git config user.name bot; git config user.email bot@users.noreply.github.com
git add state.json
git diff --cached --quiet && exit 0
git commit -qm "bot: state"
for _ in 1 2 3 4 5; do git pull -q --rebase -X theirs && git push -q && exit 0; sleep 5; done
exit 1

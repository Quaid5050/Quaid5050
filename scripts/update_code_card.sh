#!/bin/bash
# Rebuild assets/code-card.svg from the git repos on this computer, then commit and push it.
# Usage: scripts/update_code_card.sh [folder to search, default ~/Documents]
# Needs: git, python3, gh (signed in). Repo names stay in a temp folder, never in this repo.
set -euo pipefail
ROOT="${1:-$HOME/Documents}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT

find "$ROOT" -maxdepth 5 -name .git -not -path '*/node_modules/*' -not -path '*/.claude/worktrees/*' 2>/dev/null |
  while read -r g; do d="$(dirname "$g")"; u="$(git -C "$d" remote get-url origin 2>/dev/null || echo local)"; echo "$u|$d"; done |
  sort -t'|' -k1,1 -u > "$WORK/repos.txt"

python3 -I "$HERE/scripts/code_stats.py" "$WORK/repos.txt" "$WORK/stats.json" > /dev/null

python3 -I -c "import json,sys;[print(u.split('github.com')[-1].lstrip('/:').removesuffix('.git')) for u in json.load(open(sys.argv[1]))['repos']]" "$WORK/stats.json" |
  while read -r r; do echo "$r $(gh repo view "$r" --json visibility -q .visibility 2>/dev/null || echo PRIVATE)"; done > "$WORK/vis.txt"

python3 -I "$HERE/scripts/work_stats.py" "$WORK/work.json" > /dev/null

python3 -I "$HERE/scripts/code_card.py" "$WORK/stats.json" "$WORK/vis.txt" "$HERE/assets/code-card.svg" "$WORK/work.json"

cd "$HERE"
git add assets/code-card.svg
if git diff --cached --quiet; then echo "Code card unchanged."; exit 0; fi
git commit -m "chore: update code card"
git push

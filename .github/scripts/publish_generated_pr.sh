#!/usr/bin/env bash
# Publish generated derived files through a pull request when main requires PRs.
# Usage: publish_generated_pr.sh <branch> <title> <path> [<path> ...]
set -euo pipefail

branch="$1"
title="$2"
shift 2
paths=("$@")

if [ "${#paths[@]}" -eq 0 ]; then
  echo "publish_generated_pr: no paths given" >&2
  exit 2
fi

if [ -z "$(git status --porcelain -- "${paths[@]}")" ]; then
  echo "publish_generated_pr: nothing to commit"
  exit 0
fi

git checkout -b "$branch"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -- "${paths[@]}"
if git diff --cached --quiet; then
  echo "publish_generated_pr: nothing staged"
  exit 0
fi
git commit -m "$title"
git push origin "$branch"

pr_url="$(gh pr create \
  --base main \
  --head "$branch" \
  --title "$title" \
  --body "Automated generated-output PR. Required because main requires pull requests; no human content changes.")"
pr_num="${pr_url##*/}"

attempt=1
while [ "$attempt" -le 5 ]; do
  if gh pr merge "$pr_num" --squash; then
    git push origin --delete "$branch" >/dev/null 2>&1 || true
    echo "publish_generated_pr: merged PR #$pr_num"
    exit 0
  fi
  echo "publish_generated_pr: merge attempt $attempt failed for PR #$pr_num; retrying"
  attempt=$((attempt + 1))
  sleep 3
done

echo "publish_generated_pr: failed to merge PR #$pr_num" >&2
exit 1
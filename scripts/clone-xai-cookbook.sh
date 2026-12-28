#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
target="$repo_root/integrations/xai-cookbook"
commit="251399fe661f59231f5044794c3b6cc4ecaffd89"

if [[ -e "$target" ]]; then
  echo "Target already exists: $target. Remove it or update it manually after reviewing local changes." >&2
  exit 1
fi

mkdir -p "$(dirname "$target")"
git clone https://github.com/xai-org/xai-cookbook.git "$target"
git -C "$target" checkout "$commit"
printf 'xAI cookbook checked out at %s\n' "$commit"

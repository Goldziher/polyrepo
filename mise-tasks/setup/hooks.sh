#!/usr/bin/env bash
#MISE description="Install poly git hooks in the polyrepo root and every sub-repository that declares them"
#MISE tools={python = "3.15.2", jq = "1.8.2", "github:polylint/polylint" = "0.32.1"}
#MISE depends=["governance:hooks:install"]
set -euo pipefail
source "$MISE_CONFIG_ROOT/mise-tasks/.lib/polyrepo.sh"

root_poly=$(command -v poly)
root_jq=$(command -v jq)
status=0
while read -r dir _ <&3; do
  repo="$POLYREPO_ROOT/$dir"
  if [ ! -f "$repo/poly.toml" ] || ! grep -q '^\[hooks' "$repo/poly.toml"; then
    continue
  fi
  # shellcheck disable=SC2016 # variables expand in the child shell
  if grep -q '^\[\[hooks\.sources\]\]' "$repo/poly.toml" &&
    ! python3 "$MISE_CONFIG_ROOT/mise-tasks/.lib/hook_preferences.py" "$repo"; then
    printf '%-28s hooks install FAILED (hook preferences)\n' "$dir" >&2
    status=1
  # Poly versions use different hook locks. Nested mise exec drops the root task's tool from PATH
  # when the subrepository has no Poly pin, so keep its absolute path for that case. ~keep
  elif mise -C "$repo" x -- bash -euo pipefail -c '
    repo_poly=$1
    if provider=$(mise which poly --plugin 2>/dev/null); then
      version=$(mise ls --current --no-global "$provider" --json |
        "$2" -r "first(.[] | select(.active) | .version) // empty")
      if [ -n "$version" ]; then
        repo_poly=$(mise which poly --tool "$provider@$version")
      fi
    fi
    exec "$repo_poly" hooks install
  ' bash "$root_poly" "$root_jq" >/dev/null; then
    printf '%-28s hooks installed\n' "$dir"
  else
    printf '%-28s hooks install FAILED\n' "$dir" >&2
    status=1
  fi
done 3<<<"$REGISTRY"
exit "$status"

#!/usr/bin/env bash
#MISE description="Install poly git hooks in the polyrepo root and every sub-repository that declares them"
#MISE tools={python = "3.15.2", "github:polylint/polylint" = "0.32.1"}
#MISE depends=["governance:hooks:install"]
set -euo pipefail
source "$MISE_CONFIG_ROOT/mise-tasks/.lib/polyrepo.sh"

root_poly=$(command -v poly)
status=0
while read -r dir _ <&3; do
  repo="$POLYREPO_ROOT/$dir"
  if [ ! -f "$repo/poly.toml" ] || ! grep -q '^\[hooks' "$repo/poly.toml"; then
    continue
  fi
  if grep -q '^\[\[hooks\.sources\]\]' "$repo/poly.toml" &&
    ! python3 "$MISE_CONFIG_ROOT/mise-tasks/.lib/hook_preferences.py" "$repo"; then
    printf '%-28s hooks install FAILED (hook preferences)\n' "$dir" >&2
    status=1
  # Poly versions use different hook locks. Nested mise exec drops the root task's tool from PATH
  # when the subrepository has no Poly pin, so keep its absolute path for that case. ~keep
  elif mise -C "$repo" x -- sh -c '
    repo_poly=$(mise which poly 2>/dev/null) || repo_poly=$1
    exec "$repo_poly" hooks install
  ' sh "$root_poly" >/dev/null; then
    printf '%-28s hooks installed\n' "$dir"
  else
    printf '%-28s hooks install FAILED\n' "$dir" >&2
    status=1
  fi
done 3<<<"$REGISTRY"
exit "$status"

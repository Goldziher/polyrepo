"""Record the preferred hook channels in each given repository's gitignored poly.local.toml.

Poly reads [hook_preferences] only from the repository it installs into (or, in a linked worktree,
from the main checkout), never from a parent directory, so every repository with external hook
sources needs its own copy.
"""

import pathlib
import subprocess
import sys
import tomllib


def ensure(repo: pathlib.Path) -> None:
    path = repo / "poly.local.toml"
    text = path.read_text() if path.exists() else ""
    preferences = tomllib.loads(text).get("hook_preferences")
    legacy_default = text.strip() == '[hook_preferences]\nchannels = ["system"]'
    if preferences is None or legacy_default:
        ignored = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", "poly.local.toml"])
        if ignored.returncode != 0:
            raise SystemExit(f"{path} is not gitignored; add poly.local.toml to {repo}/.gitignore first")
        existing = "" if legacy_default else text.rstrip()
        separator = "\n\n" if existing else ""
        path.write_text(existing + separator + '[hook_preferences]\nchannels = ["npm", "system"]\n')
    elif not {"npm", "system"}.intersection(preferences.get("channels", [])):
        raise SystemExit(f"Add npm or system to hook_preferences.channels in {path}")


for argument in sys.argv[1:]:
    ensure(pathlib.Path(argument))

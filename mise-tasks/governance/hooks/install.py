#!/usr/bin/env python3
# MISE description="Provision machine preferences and install reviewed AI governance hooks in the polyrepo root"
# MISE tools={node = "26.15.1", python = "3.15.3", "github:Goldziher/poly" = "0.38.0"}
import os
import pathlib
import shutil
import subprocess
import sys

root = pathlib.Path(os.environ["MISE_CONFIG_ROOT"])
if shutil.which("npx") is None and shutil.which("ai-rulez") is None:
    raise SystemExit("Neither npx nor ai-rulez is on PATH")
subprocess.run([sys.executable, str(root / "mise-tasks/.lib/hook_preferences.py"), str(root)], check=True)
subprocess.run(["poly", "hooks", "install"], check=True, cwd=root)

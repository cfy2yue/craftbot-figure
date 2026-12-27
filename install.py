#!/usr/bin/env python3
"""Install the standalone Craftbot Figure skill without replacing local edits."""
import argparse
import os
from pathlib import Path
import shutil

NAME = "craftbot-figure"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", choices=[NAME], default=NAME)
    options = parser.parse_args()
    source = Path(__file__).resolve().parent / "skills" / options.name
    if not (source / "SKILL.md").is_file():
        parser.error("Missing skill. Extract or clone the complete repository.")
    root = Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser()
    destination = root / "skills" / NAME
    if destination.exists() or destination.is_symlink():
        print(f"Skipped existing path: {destination}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    print(f"Installed: {destination}")
    print(f"Start a new Codex chat and call ${NAME}.")


if __name__ == "__main__":
    main()

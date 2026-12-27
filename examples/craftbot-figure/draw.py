#!/usr/bin/env python3
"""Generate editable figures in a new directory. Requires only Python 3.9+."""
import argparse
from pathlib import Path

import fold
import harness
import spatial
import shoal

EXAMPLES = {"fold": fold, "harness": harness, "spatial": spatial, "shoal": shoal}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New or empty directory")
    parser.add_argument("--parts", action="store_true", help="Also write separate panel layers")
    parser.add_argument("--only", choices=sorted(EXAMPLES), help="Draw a single example")
    args = parser.parse_args()
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        parser.error("Output must be a new or empty directory.")
    args.out.mkdir(parents=True, exist_ok=True)
    for key, module in EXAMPLES.items():
        if args.only is None or key == args.only:
            module.build(args.out, parts=args.parts)
    for file in sorted(args.out.glob("*.svg")):
        print(file)


if __name__ == "__main__":
    main()

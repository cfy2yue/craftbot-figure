#!/usr/bin/env python3
"""Check local image and prompt versions and report which downstream assets need review."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check(manifest):
    base = manifest.resolve().parent
    spec = json.loads(manifest.read_text(encoding="utf-8"))
    stages = {}
    changed = {}
    parents = {}
    required = {"element": None, "block": "element", "figure": "block"}
    for step in spec["steps"]:
        name, stage, inputs = step["image"], step["stage"], step["inputs"]
        if stage not in required or name in stages or not isinstance(inputs, list):
            raise ValueError(f"Invalid stage or duplicate image: {name}")
        if any(n not in stages for n in inputs):
            raise ValueError(f"{name}: record all inputs earlier in the manifest")
        sources = {stages[n] for n in inputs}
        # A revision may use an earlier image of the same stage. Its history is checked above.
        if required[stage] and not sources.intersection({stage, required[stage]}):
            raise ValueError(f"{name}: missing {required[stage]} input")
        reasons = []
        for key in ("image", "prompt"):
            file = (base / step[key]).resolve()
            if not file.is_relative_to(base):
                raise ValueError(f"{name}: file outside the manifest directory")
            if not file.is_file():
                reasons.append("missing " + key)
            elif digest(file) != step[key + "_sha256"]:
                reasons.append(key + " changed")
        reasons.extend("check upstream " + n for n in inputs if n in changed)
        if reasons:
            changed[name] = reasons
        stages[name] = stage
        parents[name] = inputs
    if "figure" not in stages.values():
        raise ValueError("Missing final figure")
    final = spec.get("final")
    selected = spec.get("required_assets", [])
    if final is not None or selected:
        if stages.get(final) != "figure" or not isinstance(selected, list):
            raise ValueError("Choose a recorded final figure and list the required assets")
        stack = [final]
        used = set()
        while stack:
            current = stack.pop()
            if current not in used:
                used.add(current)
                stack.extend(parents[current])
        for name in selected:
            if name not in stages:
                raise ValueError(f"Unrecorded required asset: {name}")
            if name not in used:
                changed.setdefault(final, []).append("not using selected " + name)
    return len(stages), changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        count, changed = check(args.manifest)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(f"{count} assets checked. {len(changed)} need review.")
    for name, reasons in changed.items():
        print(name + " - " + ", ".join(reasons))
    return int(bool(changed))


if __name__ == "__main__":
    sys.exit(main())

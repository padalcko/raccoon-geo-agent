# SPDX-License-Identifier: Apache-2.0
"""Deterministically check or refresh host-native mirrors of canonical skills."""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "skills"
MIRRORS = (ROOT / ".agents/skills", ROOT / ".claude/skills")


def synchronize(write: bool = False) -> list[str]:
    problems = []
    for source in sorted(CANONICAL.glob("*/SKILL.md")):
        for mirror_root in MIRRORS:
            target = mirror_root / source.parent.name / "SKILL.md"
            if not target.exists() or target.read_bytes() != source.read_bytes():
                problems.append(str(target.relative_to(ROOT)))
                if write:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        target.write_bytes(source.read_bytes())
                    except PermissionError:
                        continue
    return problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="Copy canonical skill content into native mirrors")
    args = parser.parse_args()
    changed = synchronize(args.write)
    remaining = synchronize(False) if args.write else changed
    if remaining:
        print(("Out of sync" if args.write else "Out of sync") + ":\n" + "\n".join(remaining))
        raise SystemExit(1)
    if changed:
        print("Synchronized canonical skills into writable mirrors.")
        raise SystemExit(0)
    print("Skill mirrors are synchronized.")

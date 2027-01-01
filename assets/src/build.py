"""Build every figure of the notebook, light and dark, and lint the labels.

Usage:  python3 -I assets/src/build.py [name ...]
Writes  assets/diagrams/*.svg (isometric scenes and flow diagrams) and assets/charts/*.svg (measurement charts).
Exits non-zero if a label is clipped, overlaps another label or lies on drawn geometry.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main() -> int:
    from scenes import SCENES
    try:
        from figures import FIGURES
    except ImportError:
        FIGURES = {}
    jobs = [("diagrams", n, f) for n, f in SCENES.items()] + [(d, n, f) for n, (d, f) in FIGURES.items()]
    only = set(sys.argv[1:])
    problems = []
    for folder, name, fn in jobs:
        if only and name not in only:
            continue
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
        for theme in ("light", "dark"):
            sc = fn(theme)
            path = os.path.join(ROOT, folder, f"{name}-{theme}.svg")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(sc.svg())
            if theme == "light":
                problems += sc.lint(name)
            print(os.path.relpath(path, os.path.dirname(ROOT)))
    for p in problems:
        print("LINT", p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

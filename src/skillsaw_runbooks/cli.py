"""CLI for the runbooks plugin.

Installed as the ``skillsaw-runbooks`` console script, which skillsaw
dispatches to as ``skillsaw runbooks [args...]`` (registered plugins only).
The script owns its own argument parsing; arguments after
``skillsaw runbooks`` arrive verbatim in ``sys.argv[1:]``, and this
process's exit code becomes skillsaw's exit code.
"""

import argparse
import sys
from pathlib import Path

from skillsaw.utils import parse_frontmatter

from . import SKILLSAW_RULES
from .extensions import RUNBOOKS_DIR


def _list_runbooks(root: Path) -> int:
    runbooks_dir = root / RUNBOOKS_DIR
    paths = sorted(runbooks_dir.glob("**/*.md")) if runbooks_dir.is_dir() else []
    if not paths:
        print(f"No runbooks found under {runbooks_dir}", file=sys.stderr)
        return 1
    for path in paths:
        frontmatter, _, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
        frontmatter = frontmatter or {}
        title = frontmatter.get("title") or "(no title)"
        owner = frontmatter.get("owner") or "(no owner)"
        print(f"{path.relative_to(root).as_posix()}: {title} — {owner}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="skillsaw runbooks",
        description="Companion commands for the runbooks plugin",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    list_cmd = sub.add_parser("list", help="List runbooks with their title and owner")
    list_cmd.add_argument("path", nargs="?", default=".", help="Repository root (default: .)")
    sub.add_parser("rules", help="List the rules this plugin provides")

    args = parser.parse_args()
    if args.command == "list":
        return _list_runbooks(Path(args.path))
    if args.command == "rules":
        for rule_class in SKILLSAW_RULES:
            rule = rule_class()
            print(f"{rule.rule_id} — {rule.description}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

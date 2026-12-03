#!/usr/bin/env python3
"""Create a minimal fnOS native app project from the bundled template."""

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_ROOT / "assets" / "minimal-native"


def build_parser():
    parser = argparse.ArgumentParser(
        description="Scaffold a minimal fnOS native app (.fpk) from the bundled template."
    )
    parser.add_argument("appname", help="Application identifier, e.g. HelloFnos")
    parser.add_argument("--output", help="Target directory (default: current directory)")
    parser.add_argument("--display-name", help="Display name (default: appname)")
    parser.add_argument("--desc", help="App description")
    parser.add_argument("--maintainer", default="Developer", help="Maintainer name")
    return parser


def main():
    args = build_parser().parse_args()
    appname = args.appname
    display_name = args.display_name or appname
    desc = args.desc or f"A fnOS application: {appname}"

    target_root = Path(args.output).resolve() if args.output else Path.cwd()
    target = target_root / appname
    if target.exists():
        print(f"Error: target directory already exists: {target}", file=sys.stderr)
        return 1

    replacements = {
        "__APPNAME__": appname,
        "__DISPLAY_NAME__": display_name,
        "__DESC__": desc,
        "__MAINTAINER__": args.maintainer,
    }

    shutil.copytree(TEMPLATE, target)

    for path in sorted(target.rglob("*"), reverse=True):
        if not path.is_file():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for old, new in replacements.items():
            content = content.replace(old, new)
        path.write_text(content, encoding="utf-8")

    # Add executable bits to lifecycle scripts.
    main_script = target / "cmd" / "main"
    main_script.chmod(main_script.stat().st_mode | 0o111)

    print(f"Created project at: {target}")
    print("Next steps:")
    print(f"  cd {target}")
    print("  fnpack build --nosign   # local debug package")
    print("  fnpack build            # signed package (requires imported cert)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

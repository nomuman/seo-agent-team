#!/usr/bin/env python3
"""Install the seven agent definitions and their project-local skill."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
SKILL = Path(".claude/skills/seo-agent-team")
AGENTS = ("architect", "keyword", "publisher", "research", "reviewer", "tracker", "writer")
TEMPLATES = ("article-brief", "site-profile", "weekly-report")


def package():
    files = {}
    for role in AGENTS:
        source = Path(f"agents/seo-{role}.md")
        files[Path(".claude") / source] = (ROOT / source).read_bytes()
    for source in ["SKILL.md", "docs/architecture.md", "LICENSE",
                   *(f"templates/{name}.md" for name in TEMPLATES)]:
        files[SKILL / source] = (ROOT / source).read_bytes()
    files[SKILL / ".installed"] = b"seo-agent-team/install.py v1\n"
    return files


def apply(project, check=False, remove=False):
    if not project.is_dir() or project.is_symlink():
        raise ValueError("Choose an existing project directory")
    project = project.resolve()
    files = package()
    existing = []
    for relative, content in files.items():
        current = project
        for part in relative.parts:
            current /= part
            if current.is_symlink():
                raise ValueError(f"Refusing a symbolic link in {relative}")
            if current != project / relative and current.exists() and not current.is_dir():
                raise ValueError(f"Expected a directory at {current}")
        if current.exists():
            if not current.is_file() or current.read_bytes() != content:
                raise ValueError(f"Existing file differs at {relative}")
            existing.append(relative)

    if existing and len(existing) != len(files):
        raise ValueError("Found a partial installation. No files were changed.")
    if check:
        print("Already installed" if existing else "Ready to install")
        return
    if remove:
        if existing:
            for relative in reversed(existing):
                (project / relative).unlink()
            print("Removed seo-agent-team files")
        else:
            print("Nothing to remove")
        return
    if existing:
        print("Already installed")
        return

    created = []
    try:
        for relative, content in files.items():
            destination = project / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                created.append(destination)
                stream.write(content)
    except OSError:
        for destination in reversed(created):
            destination.unlink(missing_ok=True)
        raise
    print(f"Installed {len(AGENTS)} agents and {SKILL}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check for conflicts without writing")
    mode.add_argument("--remove", action="store_true", help="remove only an unchanged installation")
    args = parser.parse_args()
    try:
        apply(args.project, args.check, args.remove)
    except (ValueError, OSError) as error:
        sys.exit(str(error))

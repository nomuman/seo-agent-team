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
    for source in ["SKILL.md", "docs/architecture.md", "LICENSE", "scripts/ctr_mix.py",
                   *(f"templates/{name}.md" for name in TEMPLATES)]:
        files[SKILL / source] = (ROOT / source).read_bytes()
    files[SKILL / ".installed"] = b"seo-agent-team/install.py v1\n"
    return files


def checked_path(project, relative):
    current = project
    for part in relative.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"Refusing a symbolic link at {current.relative_to(project)}")
        if current != project / relative and current.exists() and not current.is_dir():
            raise ValueError(f"Expected a directory at {current.relative_to(project)}")
    return current


def remove_files(project, files):
    removed = []
    try:
        for relative, content in files.items():
            current = checked_path(project, relative)
            if not current.is_file() or current.read_bytes() != content:
                raise ValueError(f"Changed during removal: {relative}. Compare with --check.")
            current.unlink()
            removed.append(relative)
    except (OSError, ValueError) as error:
        incomplete = []
        for relative in removed:
            try:
                with checked_path(project, relative).open("xb") as stream:
                    stream.write(files[relative])
            except (OSError, ValueError):
                incomplete.append(str(relative))
        if incomplete:
            raise ValueError("Could not restore these files. Compare with --check.\n"
                             + "\n".join(incomplete)) from error
        raise


def apply(project, check=False, remove=False):
    if not project.is_dir() or project.is_symlink():
        raise ValueError("Choose an existing project directory")
    project = project.resolve()
    files = package()
    missing = []
    changed = []
    for relative, content in files.items():
        current = checked_path(project, relative)
        if not current.exists():
            missing.append(relative)
        elif not current.is_file() or current.read_bytes() != content:
            changed.append(relative)

    installed = len(missing) < len(files)
    if changed or (installed and missing):
        conflicts = [f"Different: {path}" for path in sorted(changed)]
        conflicts.extend(f"Missing: {path}" for path in sorted(missing))
        raise ValueError("No changes made. Compare these files with your installed version.\n" + "\n".join(conflicts))

    if remove and not installed:
        print("Nothing to remove")
        return
    if installed and not remove:
        print("Already installed")
        return
    if check:
        print("Ready to remove" if remove else "Ready to install")
        for relative in sorted(files):
            print(relative.as_posix())
        return
    if remove:
        remove_files(project, files)
        print("Removed seo-agent-team files")
        return

    created = []
    try:
        for relative, content in files.items():
            destination = checked_path(project, relative)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                created.append(relative)
                stream.write(content)
    except (OSError, ValueError) as error:
        incomplete = []
        for relative in reversed(created):
            try:
                destination = checked_path(project, relative)
                if not destination.exists():
                    continue
                if destination.is_file() and destination.read_bytes() == files[relative]:
                    destination.unlink()
                else:
                    incomplete.append(relative.as_posix())
            except (OSError, ValueError):
                incomplete.append(relative.as_posix())
        if incomplete:
            raise ValueError("Install failed. Review these paths, then run --check before retrying.\n"
                             + "\n".join(incomplete)) from error
        raise
    print(f"Installed {len(AGENTS)} agents and {SKILL}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("project", type=Path, help="existing directory where you run Claude Code")
    parser.add_argument("--check", action="store_true", help="list files to install or remove without writing")
    parser.add_argument("--remove", action="store_true", help="remove only an unchanged installation")
    args = parser.parse_args()
    try:
        apply(args.project, args.check, args.remove)
    except ValueError as error:
        sys.exit(str(error))
    except OSError as error:
        sys.exit(f"{type(error).__name__}. Check access to the project and run --check to inspect the files.")

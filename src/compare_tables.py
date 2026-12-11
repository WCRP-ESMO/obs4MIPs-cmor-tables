#!/usr/bin/env python3

from pathlib import Path
import hashlib
import sys
import os
import shutil
import click

IGNORE_DIRS = {
    ".git",
    ".github",
    ".idea",
    ".vscode",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".tox",
    "node_modules",
    "venv",
    ".venv",
}


def file_hash(path):
    sha = hashlib.sha256()

    with open(path, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)

    return sha.hexdigest()


def get_files(root):
    root = Path(root)

    files = {}

    for path in root.rglob("*"):
        if not path.is_file():
            continue

        relative = path.relative_to(root)

        if any(part in IGNORE_DIRS for part in relative.parts):
            continue

        files[str(relative)] = path

    return files


def compare_repositories(repo_a, repo_b):
    repo_a_files = get_files(repo_a)
    repo_b_files = get_files(repo_b)

    all_paths = sorted(set(repo_a_files) | set(repo_b_files))

    only_in_a = []
    only_in_b = []
    changed = []

    for rel_path in all_paths:
        a = repo_a_files.get(rel_path)
        b = repo_b_files.get(rel_path)

        if a and not b:
            only_in_a.append(rel_path)
        elif b and not a:
            only_in_b.append(rel_path)
        else:
            if file_hash(a) != file_hash(b):
                changed.append(rel_path)

    return only_in_a, only_in_b, changed

@click.command()
@click.argument("repo_a", type=click.Path(exists=True, file_okay=False))
@click.argument("repo_b", type=click.Path(exists=True, file_okay=False))
@click.option(
    "--dry-run",
    is_flag=True,
    help="Print copy commands instead of performing them.",
)
def main(repo_a, repo_b, dry_run):
    only_in_a, only_in_b, changed = compare_repositories(repo_a, repo_b)

    click.echo("\n=== Files only in repository A ===")
    for f in only_in_a:
        click.echo(f)

    click.echo("\n=== Files only in repository B ===")
    for f in only_in_b:
        click.echo(f)

    click.echo("\n=== Modified files ===")
    for f in changed:
        click.echo(f)

    click.echo(
        f"\nSummary: "
        f"{len(only_in_a)} only in A, "
        f"{len(only_in_b)} only in B, "
        f"{len(changed)} changed"
    )

    all_copy = only_in_b + changed

    click.echo(f"\n{'Planned' if dry_run else 'Executing'} copies:")

    for rel_path in all_copy:
        src = os.path.join(repo_b, rel_path)
        dst = os.path.join(repo_a, rel_path)

        if dry_run:
            click.echo(f"cp '{src}' '{dst}'")
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            click.echo(f"Copied {rel_path}")


if __name__ == "__main__":
    main()
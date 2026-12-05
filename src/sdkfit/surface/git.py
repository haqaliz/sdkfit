"""Read two revisions of one repository without touching the checkout."""

import subprocess
from pathlib import Path


class GitError(RuntimeError):
    """A git command the review could not complete, with git's own message."""


def check_rev(root: str | Path, rev: str) -> None:
    """Refuse a revision git cannot resolve."""
    _run(root, "rev-parse", "--verify", f"{rev}^{{commit}}")


def changed_files(
    root: str | Path, base: str, head: str
) -> list[tuple[str, str]]:
    """``(status, path)`` for every changed file, renames kept as delete+add."""
    output = _run(
        root, "diff", "--name-status", "--no-renames", base, head
    ).decode("utf-8", errors="replace")
    entries: list[tuple[str, str]] = []
    for line in output.splitlines():
        status, separator, path = line.partition("\t")
        if not separator or not status or not path:
            continue
        entries.append((status[0], path))
    return entries


def blob(root: str | Path, rev: str, path: str) -> str | None:
    """The file's text at ``rev``, or ``None`` when it does not exist there."""
    completed = subprocess.run(
        ["git", "-C", str(root), "show", f"{rev}:{path}"],
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        return None
    return completed.stdout.decode("utf-8", errors="replace")


def _run(root: str | Path, *args: str) -> bytes:
    completed = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        raise GitError(
            completed.stderr.decode("utf-8", errors="replace").strip()
            or f"git {' '.join(args)} failed"
        )
    return completed.stdout

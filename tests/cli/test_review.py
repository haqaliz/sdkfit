"""``sdkfit review``: a branch surface report with honest exit codes."""

import json
import subprocess

from sdkfit.cli import main


def git(root, *args):
    completed = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True
    )
    assert completed.returncode == 0, completed.stderr
    return completed.stdout


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def init(root, files):
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    return git(root, "rev-parse", "HEAD").strip()


def commit(root, files, message="change"):
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


def test_a_clean_branch_returns_zero(tmp_path, capsys):
    base = init(tmp_path, {"src/lib.ts": "export const version = 1;\n"})

    code = main(["review", str(tmp_path), "--base", base])

    out = capsys.readouterr().out
    assert code == 0
    assert "0 symbol changes" in out


def test_a_surface_change_returns_one_and_renders_before_after(tmp_path, capsys):
    base = init(
        tmp_path,
        {"src/lib.ts": "export function greet(name: string): string { return name; }\n"},
    )
    commit(
        tmp_path,
        {"src/lib.ts": "export function greet(name: number): string { return String(name); }\n"},
    )

    code = main(["review", str(tmp_path), "--base", base])

    out = capsys.readouterr().out
    assert code == 1
    assert "signature_changed" in out
    assert "src/lib.ts" in out
    assert "before: export function greet(name: string): string" in out
    assert "after: export function greet(name: number): string" in out


def test_review_json_is_one_stable_envelope(tmp_path, capsys):
    base = init(
        tmp_path,
        {"src/lib.ts": "export function greet(name: string): string { return name; }\n"},
    )
    commit(
        tmp_path,
        {"src/lib.ts": "export function greet(name: number): string { return String(name); }\n"},
    )

    code = main(["review", str(tmp_path), "--base", base, "--json"])

    first = capsys.readouterr().out
    code_again = main(["review", str(tmp_path), "--base", base, "--json"])
    second = capsys.readouterr().out
    assert code == code_again == 1
    assert first == second
    envelope = json.loads(first)
    assert envelope["command"] == "review"
    assert envelope["summary"]["symbols"] == 1
    assert envelope["summary"]["files"] == 1
    assert envelope["symbols"][0]["symbol"] == "greet"


def test_an_unknown_base_is_exit_two_without_a_traceback(tmp_path, capsys):
    init(tmp_path, {"src/lib.ts": "export const version = 1;\n"})

    code = main(["review", str(tmp_path), "--base", "does-not-exist"])

    err = capsys.readouterr().err
    assert code == 2
    assert "git" in err
    assert "Traceback" not in err


def test_a_missing_repository_is_exit_two(tmp_path, capsys):
    code = main(["review", str(tmp_path / "absent"), "--base", "HEAD"])

    err = capsys.readouterr().err
    assert code == 2
    assert "not a directory" in err


def test_review_help_is_zero(capsys):
    code = main(["review", "--help"])

    assert code == 0
    assert "review" in capsys.readouterr().out

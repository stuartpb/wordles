"""Runs the whole daily update against a throwaway local git remote."""
import json
import subprocess
from datetime import date
from pathlib import Path

import daily_update as du


def sh(*args, cwd):
    return subprocess.run(args, cwd=cwd, check=True, text=True, capture_output=True).stdout.strip()


def write(path: Path, data):
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n")


def make_remote(tmp: Path) -> tuple[Path, Path]:
    """A bare remote with `main` (word lists) and `data-analysis` (word lists and
    history), and a clone of it on `main` with an uncommitted change."""
    remote = tmp / "remote.git"
    sh("git", "init", "-q", "--bare", "-b", "main", str(remote), cwd=tmp)
    seed = tmp / "seed"
    sh("git", "clone", "-q", str(remote), str(seed), cwd=tmp)
    for k, v in {"user.name": "t", "user.email": "t@example.com"}.items():
        sh("git", "config", k, v, cwd=seed)
    write(seed / "wordles.json", ["cigar", "nexus"])
    write(seed / "nonwordles.json", ["aahed", "flush", "zymic"])
    sh("git", "add", "-A", cwd=seed)
    sh("git", "commit", "-q", "-m", "lists", cwd=seed)
    sh("git", "push", "-q", "origin", "HEAD:main", cwd=seed)
    write(seed / "history.json", {"2026-12-20": "nexus"})
    sh("git", "add", "-A", cwd=seed)
    sh("git", "commit", "-q", "-m", "history", cwd=seed)
    sh("git", "push", "-q", "origin", "HEAD:data-analysis", cwd=seed)

    clone = tmp / "clone"
    sh("git", "clone", "-q", "-b", "main", str(remote), str(clone), cwd=tmp)
    for k, v in {"user.name": "t", "user.email": "t@example.com"}.items():
        sh("git", "config", k, v, cwd=clone)
    (clone / "notes.txt").write_text("work in progress\n")
    return remote, clone


def show(remote: Path, ref: str, path: str):
    return json.loads(sh("git", "show", f"{ref}:{path}", cwd=remote))


SOURCES = {"a": {"2026-12-21": "flush", "2026-12-22": "cigar"}, "b": {"2026-12-21": "flush", "2026-12-22": "cigar"}}


def test_adds_days_and_new_answers_on_both_branches(tmp_path):
    remote, clone = make_remote(tmp_path)
    assert du.run(clone, sources=SOURCES, today=date(2026, 12, 22)) == 0
    assert show(remote, "data-analysis", "history.json") == {"2026-12-20": "nexus", "2026-12-21": "flush", "2026-12-22": "cigar"}
    for ref in ("data-analysis", "main"):
        assert show(remote, ref, "wordles.json") == ["cigar", "nexus", "flush"]
        assert show(remote, ref, "nonwordles.json") == ["aahed", "zymic"]
    # the clone's own working copy and branch are left alone
    assert (clone / "notes.txt").exists()
    assert sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=clone) == "main"
    assert sh("git", "worktree", "list", "--porcelain", cwd=clone).count("worktree ") == 1


def test_dry_run_pushes_nothing(tmp_path):
    remote, clone = make_remote(tmp_path)
    before = sh("git", "rev-parse", "data-analysis", "main", cwd=remote)
    assert du.run(clone, dry_run=True, sources=SOURCES, today=date(2026, 12, 22)) == 0
    assert sh("git", "rev-parse", "data-analysis", "main", cwd=remote) == before


def test_up_to_date_and_repeat_answers_leave_main_alone(tmp_path):
    remote, clone = make_remote(tmp_path)
    main_before = sh("git", "rev-parse", "main", cwd=remote)
    assert du.run(clone, sources={"a": {"2026-12-20": "nexus"}, "b": {"2026-12-20": "nexus"}}, today=date(2026, 12, 20)) == 0
    # a repeat answer adds a day on data-analysis but changes no list on main
    repeat = {"a": {"2026-12-21": "cigar"}, "b": {"2026-12-21": "cigar"}}
    assert du.run(clone, sources=repeat, today=date(2026, 12, 21)) == 0
    assert show(remote, "data-analysis", "history.json")["2026-12-21"] == "cigar"
    assert sh("git", "rev-parse", "main", cwd=remote) == main_before

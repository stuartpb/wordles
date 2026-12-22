#!/usr/bin/env python3
"""The daily Wordle answer update, start to finish.

This is the whole routine the "Update the answer history" GitHub Actions
workflow runs. It can also be run by hand from any clone of the repository.

1. Fetch the latest `main` and `data-analysis` branches from the remote.
2. Check both out into temporary git worktrees, so your own working copy and
   its uncommitted changes are never touched.
3. Add each new day the answer archives agree on to history.json on
   `data-analysis` (see update_history.py for the rules), and any word the NYT
   has used for the first time to wordles.json and nonwordles.json.
4. Commit and push `data-analysis`, then commit and push the same word-list
   change to `main` if there is one.
5. With --deploy, start the "Publish site to GitHub Pages" workflow with the
   data regenerated. A push you make yourself starts that workflow anyway; a
   push made with GitHub Actions' own token does not, so the workflow passes
   --deploy.

Usage:
    python scripts/daily_update.py --dry-run     # show what would be added, change nothing
    python scripts/daily_update.py               # add, commit and push
    python scripts/daily_update.py --deploy      # ...and start the site deploy (needs the gh CLI)

Needs git, Python 3.9 or later, and push access to the remote. Exit status 1
means a person needs to look (the archives disagree, the history is more than
three days behind, or an agreed word isn't an accepted Wordle word), or a git
or gh command failed.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_history as uh  # noqa: E402

SITE_BRANCH = "data-analysis"
LISTS_BRANCH = "main"
LIST_FILES = ["wordles.json", "nonwordles.json"]


def git(*args: str, cwd: Path, capture: bool = False) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return (result.stdout or "").strip()


def changed(worktree: Path, files: list[str]) -> bool:
    return bool(git("status", "--porcelain", "--", *files, cwd=worktree, capture=True))


def commit_and_push(worktree: Path, files: list[str], branch: str, remote: str, title: str, body: str) -> None:
    git("add", "--", *files, cwd=worktree)
    git("commit", "-q", "-m", title, "-m", body, cwd=worktree)
    git("push", "-q", remote, f"HEAD:{branch}", cwd=worktree)


def summary(lines: list[str]) -> None:
    """Add the result to the run's summary page when running in GitHub Actions."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def run(repo: Path, remote: str = "origin", dry_run: bool = False, deploy: bool = False,
        sources: dict[str, dict[str, str]] | None = None, today: date | None = None) -> int:
    today = today or datetime.now(ZoneInfo("America/New_York")).date()
    # Explicit refspecs, so this works in a shallow single-branch CI checkout too.
    git("fetch", "-q", remote, *[f"+refs/heads/{b}:refs/remotes/{remote}/{b}" for b in (SITE_BRANCH, LISTS_BRANCH)], cwd=repo)

    with tempfile.TemporaryDirectory(prefix="wordles-update-") as tmp:
        site, lists = Path(tmp) / "site", Path(tmp) / "main"
        git("worktree", "add", "-q", "--detach", str(site), f"{remote}/{SITE_BRANCH}", cwd=repo)
        git("worktree", "add", "-q", "--detach", str(lists), f"{remote}/{LISTS_BRANCH}", cwd=repo)
        try:
            history_path = site / "history.json"
            history = json.loads(history_path.read_text())
            added = uh.new_days(history, sources if sources is not None else uh.fetch_sources(), today)
            if not added:
                print(f"history.json is up to date (last day {max(history)})")
                summary([f"history.json is up to date (last day {max(history)})."])
                return 0

            words = [w for _, w in added]
            fresh = uh.add_to_lists(site, words)
            history.update(added)
            uh.write_compact(history_path, dict(sorted(history.items())))
            report = [f"{d} {w}{' (new answer)' if w in fresh else ''}" for d, w in added]
            print("\n".join(report))

            if dry_run:
                print("Dry run: nothing was committed or pushed.")
                summary(["Dry run, nothing committed. Would add:", *[f"- {line}" for line in report]])
                return 0

            commit_and_push(site, ["history.json", *LIST_FILES], SITE_BRANCH, remote,
                            "Add the latest Wordle answers to the history", "\n".join(report))
            print(f"Pushed to {SITE_BRANCH}.")

            uh.add_to_lists(lists, words)
            if changed(lists, LIST_FILES):
                commit_and_push(lists, LIST_FILES, LISTS_BRANCH, remote,
                                "Add new Wordle answers to wordles.json", "\n".join(report))
                print(f"Pushed the new answers to {LISTS_BRANCH}.")

            if deploy:
                subprocess.run(["gh", "workflow", "run", "pages.yml", "--ref", SITE_BRANCH,
                                "-f", "regenerate=true"], cwd=repo, check=True)
                print("Started the site deploy.")
            summary(["Added:", *[f"- {line}" for line in report]])
            return 0
        finally:
            for wt in (site, lists):
                subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=repo,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent,
                    help="a clone of the repository (default: the one this script is in)")
    ap.add_argument("--remote", default="origin", help="the remote to fetch from and push to (default: origin)")
    ap.add_argument("--dry-run", action="store_true", help="show what would be added; commit and push nothing")
    ap.add_argument("--deploy", action="store_true", help="start the Pages workflow afterwards (needs the gh CLI)")
    args = ap.parse_args(argv)
    try:
        return run(args.repo, args.remote, args.dry_run, args.deploy)
    except uh.NeedsAPerson as e:
        print(f"error: {e}", file=sys.stderr)
        summary([f"**Needs a person:** {e}"])
        return 1
    except subprocess.CalledProcessError as e:
        print(f"error: {' '.join(map(str, e.cmd))} failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

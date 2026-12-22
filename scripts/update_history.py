#!/usr/bin/env python3
"""Add each new day's Wordle answer to history.json, and keep the word lists in step.

A day is added only when at least two of the public answer archives credited in
CREDITS.md give the same word for it. Days are added in order, with no gaps, and
never past today's date in New York, where the NYT publishes the puzzle.

If the agreed word is not in wordles.json yet (a word the NYT has not used
before and that was not on the original list), it is appended to wordles.json
and removed from nonwordles.json, keeping both files' format.

Usage:
    python scripts/update_history.py --repo PATH            # history + word lists
    python scripts/update_history.py --repo PATH --lists-only --words a,b
                                                            # word lists only (main branch)

Prints the added days as "YYYY-MM-DD word" lines. Exit status 1 means the
archives disagree with no majority, the history has fallen more than
MAX_LAG_DAYS behind, or an agreed word is not an accepted Wordle word at all;
each case needs a person to look.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

EPOCH = date(2021, 6, 19)
MAX_LAG_DAYS = 3
USER_AGENT = "wordles-history-updater (github.com/silverXnoise/wordles)"

SOURCES = {
    # name: raw URL of the archive file (parsers below)
    "JeremyKGalownia/Wordle-Word-List": "https://raw.githubusercontent.com/JeremyKGalownia/Wordle-Word-List/main/daily_words.json",
    "ramkrishna3245/wordle-answers": "https://raw.githubusercontent.com/ramkrishna3245/wordle-answers/main/data/wordle-answers.json",
    "eithan/wordlelist": "https://raw.githubusercontent.com/eithan/wordlelist/main/answers.txt",
}


class NeedsAPerson(Exception):
    pass


def parse_jeremy(text: str) -> dict[str, str]:
    return {d: w.lower() for d, w in json.loads(text).items()}


def parse_ram(text: str) -> dict[str, str]:
    return {d: w.lower() for d, w in json.loads(text)["answers"].items()}


def parse_eithan(text: str) -> dict[str, str]:
    """Lines like 'NEXUS 2010 12/20/26' ('@' marks a repeat). A day that lists
    two words (the NYT changed the answer mid-day) is left out."""
    days: dict[str, list[str]] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or line.startswith("#") or len(parts) < 3:
            continue
        try:
            m, d, y = parts[2].rstrip("@").split("/")
            iso = date(2000 + int(y), int(m), int(d)).isoformat()
        except ValueError:
            continue
        days.setdefault(iso, []).append(parts[0].lower())
    return {d: ws[0] for d, ws in days.items() if len(ws) == 1}


PARSERS = {
    "JeremyKGalownia/Wordle-Word-List": parse_jeremy,
    "ramkrishna3245/wordle-answers": parse_ram,
    "eithan/wordlelist": parse_eithan,
}


def fetch_sources() -> dict[str, dict[str, str]]:
    out = {}
    for name, url in SOURCES.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                out[name] = PARSERS[name](r.read().decode("utf-8"))
        except Exception as e:  # one archive being down is not fatal
            print(f"warning: could not read {name}: {e}", file=sys.stderr)
    return out


def agreed_word(day: str, sources: dict[str, dict[str, str]]) -> str | None:
    """The word at least two archives give for ``day``, or None if fewer than
    two archives list the day yet. Raises when they list it but disagree."""
    words = [s[day] for s in sources.values() if day in s]
    if len(words) < 2:
        return None
    word, n = Counter(words).most_common(1)[0]
    if n < 2:
        raise NeedsAPerson(f"{day}: the archives disagree ({', '.join(sorted(set(words)))})")
    return word


def new_days(history: dict[str, str], sources: dict[str, dict[str, str]], today: date) -> list[tuple[str, str]]:
    """Days after the last one in ``history``, up to ``today``, that the archives agree on."""
    last = date.fromisoformat(max(history)) if history else EPOCH - timedelta(days=1)
    added = []
    day = last + timedelta(days=1)
    while day <= today:
        word = agreed_word(day.isoformat(), sources)
        if word is None:
            break
        added.append((day.isoformat(), word))
        day += timedelta(days=1)
    behind = (today - (date.fromisoformat(added[-1][0]) if added else last)).days
    if behind > MAX_LAG_DAYS:
        raise NeedsAPerson(f"history.json is {behind} days behind and the archives don't agree on the next day yet")
    return added


def write_compact(path: Path, data) -> None:
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n")


def add_to_lists(repo: Path, words: list[str]) -> list[str]:
    """Append words not yet in wordles.json, removing them from nonwordles.json.
    Returns the words that were new answers."""
    answers = json.loads((repo / "wordles.json").read_text())
    guesses = json.loads((repo / "nonwordles.json").read_text())
    known, accepted = set(answers), set(guesses)
    fresh = []
    for w in words:
        if w in known or w in fresh:
            continue
        if w not in accepted:
            raise NeedsAPerson(f"'{w}' is not in wordles.json or nonwordles.json; the accepted-word list may need updating")
        fresh.append(w)
    if fresh:
        write_compact(repo / "wordles.json", answers + fresh)
        write_compact(repo / "nonwordles.json", [g for g in guesses if g not in set(fresh)])
    return fresh


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--lists-only", action="store_true", help="only add the given words to the word lists")
    ap.add_argument("--words", default="", help="comma-separated words for --lists-only")
    args = ap.parse_args(argv)
    try:
        if args.lists_only:
            words = [w for w in args.words.split(",") if w]
            for w in add_to_lists(args.repo, words):
                print(f"new answer {w}")
            return 0
        path = args.repo / "history.json"
        history = json.loads(path.read_text())
        today = datetime.now(ZoneInfo("America/New_York")).date()
        added = new_days(history, fetch_sources(), today)
        if not added:
            print("history.json is up to date", file=sys.stderr)
            return 0
        fresh = add_to_lists(args.repo, [w for _, w in added])
        history.update(added)
        write_compact(path, dict(sorted(history.items())))
        for d, w in added:
            print(f"{d} {w}{' (new answer)' if w in fresh else ''}")
        return 0
    except NeedsAPerson as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

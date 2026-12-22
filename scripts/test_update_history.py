import json
from datetime import date

import pytest

import update_history as uh


def test_parse_eithan_skips_mid_day_changes():
    text = "# header\nSISSY 2 06/21/21\nAGORA 241a 02/15/22\nAROMA 241b 02/15/22\nCIGAR 0 06/19/21@\n"
    days = uh.parse_eithan(text)
    assert days == {"2021-06-21": "sissy", "2021-06-19": "cigar"}


def test_agreed_word_needs_two_archives():
    one = {"a": {"2026-12-21": "pluck"}}
    assert uh.agreed_word("2026-12-21", one) is None
    two = {"a": {"2026-12-21": "pluck"}, "b": {"2026-12-21": "pluck"}}
    assert uh.agreed_word("2026-12-21", two) == "pluck"


def test_majority_wins_and_a_split_needs_a_person():
    three = {"a": {"d": "cress"}, "b": {"d": "knish"}, "c": {"d": "cress"}}
    assert uh.agreed_word("d", three) == "cress"
    split = {"a": {"d": "cress"}, "b": {"d": "knish"}}
    with pytest.raises(uh.NeedsAPerson):
        uh.agreed_word("d", split)


def test_new_days_stops_at_today_and_at_gaps():
    history = {"2026-12-20": "nexus"}
    src = {
        "a": {"2026-12-21": "one", "2026-12-22": "two", "2026-12-24": "four", "2026-12-25": "five"},
        "b": {"2026-12-21": "one", "2026-12-22": "two", "2026-12-24": "four", "2026-12-25": "five"},
    }
    # never past today, even though the archives list later days
    assert uh.new_days(history, src, date(2026, 12, 21)) == [("2026-12-21", "one")]
    # stops at the first day the archives don't agree on yet (12-23)
    assert uh.new_days(history, src, date(2026, 12, 24)) == [("2026-12-21", "one"), ("2026-12-22", "two")]


def test_falling_far_behind_needs_a_person():
    with pytest.raises(uh.NeedsAPerson):
        uh.new_days({"2026-12-20": "nexus"}, {"a": {}, "b": {}}, date(2026, 12, 25))


def test_add_to_lists_moves_new_answers(tmp_path):
    (tmp_path / "wordles.json").write_text(json.dumps(["cigar", "nexus"], separators=(",", ":")) + "\n")
    (tmp_path / "nonwordles.json").write_text(json.dumps(["aahed", "pluck", "zymic"], separators=(",", ":")) + "\n")
    assert uh.add_to_lists(tmp_path, ["cigar", "pluck", "pluck"]) == ["pluck"]
    assert (tmp_path / "wordles.json").read_text() == '["cigar","nexus","pluck"]\n'
    assert (tmp_path / "nonwordles.json").read_text() == '["aahed","zymic"]\n'
    with pytest.raises(uh.NeedsAPerson):
        uh.add_to_lists(tmp_path, ["qqqqq"])

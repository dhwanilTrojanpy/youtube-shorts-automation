#!/usr/bin/env python3
"""A Short goes up only with the owner's yes for that exact file. Run: .venv/bin/python tests/test_short_approval.py"""
import datetime as dt, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import short_queue as Q  # noqa: E402

SENT = []


def setup(days=(0, 2, 5)):
    tmp = Path(tempfile.mkdtemp()); (tmp / "config").mkdir(); (tmp / "queue").mkdir()
    (tmp / "config/shorts.json").write_text(json.dumps({"posting": {"days": list(days), "hour": 18, "needs_approval": True}}))
    Q.ROOT = tmp; Q.Q = tmp / "queue"; SENT.clear()
    Q.calendar_sync.send = lambda kind, title, **k: SENT.append((kind, title))
    return tmp


def entry(d, body=b"video one"):
    e = Q.Q / d; e.mkdir(parents=True)
    (e / "SHORT.mp4").write_bytes(body)
    (e / "upload.json").write_text(json.dumps({"title": "T", "description": "D", "video_file": "SHORT.mp4"}))
    return e


def test_no_yes_means_nothing_is_uploaded_and_one_request_is_written():
    setup(); e = entry("2027-01-04")
    Q.publish("2027-01-04"); Q.publish("2027-01-04")
    assert not (e / "POSTED.json").exists() and not (e / "upload_YOUTUBE_ID.txt").exists()
    assert SENT == [("waiting", "watch and approve the Short: T")], SENT


def test_a_yes_counts_only_for_the_file_it_was_given_for():
    setup(); e = entry("2027-01-04")
    Q.approve("2027-01-04", "yes post it")
    assert Q.approved(e)
    (e / "SHORT.mp4").write_bytes(b"a rebuilt video")
    assert not Q.approved(e)
    Q.publish("2027-01-04")
    assert not (e / "POSTED.json").exists() and SENT[0][0] == "waiting"


def test_an_older_yes_is_not_reused_for_another_short():
    setup(); a = entry("2027-01-04"); b = entry("2027-01-06", b"another video")
    Q.approve("2027-01-04", "yes")
    (b / "APPROVED.json").write_text((a / "APPROVED.json").read_text())
    assert not Q.approved(b)


def test_a_yes_needs_the_owners_words():
    setup(); entry("2027-01-04")
    for w in ("", "   "):
        try:
            Q.approve("2027-01-04", w); raise AssertionError("accepted empty words")
        except SystemExit:
            pass


def test_an_approved_short_reaches_the_upload_step():
    tmp = setup(); e = entry("2027-01-04"); Q.approve("2027-01-04", "yes")
    try:
        Q.publish("2027-01-04")                  # no sign-in in the test folder: it stops there, after the approval gate
        raise AssertionError("expected the sign-in stop")
    except SystemExit as x:
        assert "sign-in" in str(x)
    assert SENT[0][1].startswith("Short ready, not uploaded")


def test_move_keeps_the_file_and_asks_again():
    setup(); e = entry("2027-01-05"); Q.publish("2027-01-05")
    assert (e / "ASKED.json").exists()
    Q.move("2027-01-05", "2027-01-06")
    n = Q.Q / "2027-01-06"
    assert (n / "SHORT.mp4").read_bytes() == b"video one" and not (n / "ASKED.json").exists() and not e.exists()


def test_move_refuses_a_posted_short_and_a_taken_day():
    setup(); e = entry("2027-01-04"); entry("2027-01-06"); (e / "POSTED.json").write_text("{}")
    for a, b in (("2027-01-04", "2027-01-09"), ("2027-01-06", "2027-01-04")):
        try:
            Q.move(a, b); raise AssertionError("moved")
        except SystemExit:
            pass


def test_next_is_the_next_free_posting_day():
    setup()                                                  # Monday, Wednesday, Saturday
    assert Q.next_free(dt.date(2026, 12, 29)) == "2026-12-30"       # Tuesday -> Wednesday
    entry("2026-12-30")
    assert Q.next_free(dt.date(2026, 12, 29)) == "2027-01-02"       # Wednesday taken -> Saturday
    (Q.Q / "SKIP_2027-01-02").write_text("")
    assert Q.next_free(dt.date(2026, 12, 29)) == "2027-01-04"       # Saturday skipped -> Monday
    assert not Q.is_post_day("2026-12-29") and Q.is_post_day("2027-01-02")


if __name__ == "__main__":
    n = 0
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f(); n += 1
    print(n, "tests passed")

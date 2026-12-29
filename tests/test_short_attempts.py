"""Tests for tools/short_attempts.py. Run:  .venv/bin/python tests/test_short_attempts.py"""
import datetime as dt, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import short_attempts as S  # noqa: E402


def fresh():
    tmp = Path(tempfile.mkdtemp()); S.ROOT = tmp; S.DIR = tmp / "research/attempts"
    return tmp


def at(h, m=0, day=28):
    return dt.datetime(2026, 12, day, h, m)


def refuses(fn):
    try:
        fn()
    except SystemExit as e:
        return str(e)
    raise AssertionError("should have refused")


def test_a_failed_short_is_followed_by_a_new_topic():
    fresh()
    S.start("The sea monster in a bathtub", "a", t=at(6), note=False)
    assert S.drop("The sea monster in a bathtub", "review 7.8 of 8.0", "a", t=at(8), note=False) is True
    assert S.may_start(at(8, 5))[0]
    S.start("The village that moved its church", "b", t=at(8, 6), note=False)
    assert [x["result"] for x in S.load(S.today_file(at(9)), [])] == ["dropped", "running"]


def test_three_attempts_at_most():
    fresh()
    for i, topic in enumerate(["first topic alpha", "second topic bravo", "third topic charlie"]):
        S.start(topic, t=at(6 + i), note=False); S.drop(topic, "review 7.5", t=at(6 + i, 50), note=False)
    ok, why = S.may_start(at(9))
    assert not ok and "limit is 3" in why
    assert "limit" in refuses(lambda: S.start("fourth topic delta", t=at(9), note=False))


def test_no_new_attempt_after_two_pm_but_the_first_may_start_late():
    fresh()
    assert S.may_start(at(15))[0]                       # nothing tried yet today
    S.start("first topic alpha", t=at(11), note=False); S.drop("first topic alpha", "review 7.9", t=at(14, 1), note=False)
    ok, why = S.may_start(at(14, 1))
    assert not ok and "14:00" in why
    assert S.may_start(at(13, 59))[0]


def test_a_dropped_topic_is_not_tried_again_for_a_week():
    fresh()
    S.start("The lighthouse keeper and the unsigned logbook", t=at(6, day=21), note=False)
    S.drop("The lighthouse keeper and the unsigned logbook", "originality 4", t=at(8, day=21), note=False)
    assert "dropped on 2026-12-21" in refuses(lambda: S.start("Lighthouse keeper and the unsigned logbook", t=at(6, day=24), note=False))
    S.start("Lighthouse keeper and the unsigned logbook", t=at(6, day=28), note=False)      # seven days later it is allowed
    S.start("A different story about a lighthouse", t=at(7, day=24), note=False)


def test_queued_ends_the_day():
    fresh()
    S.start("first topic alpha", t=at(6), note=False); S.queued(t=at(9))
    ok, why = S.may_start(at(9, 30))
    assert not ok and "already queued" in why


def test_giveup_writes_the_skip_file():
    tmp = fresh()
    S.start("first topic alpha", t=at(6), note=False); S.drop("first topic alpha", "review 7.1", t=at(8), note=False)
    S.giveup(t=at(15), note=False)
    assert (tmp / "queue/SKIP_2026-12-28").exists()


def test_quick_topic_rejections_do_not_use_up_the_days_attempts():
    tmp = fresh()
    for i in range(5):                                  # five topics dropped at the topic check: folder, no finished file
        (tmp / "projects" / f"q{i}").mkdir(parents=True)
        S.start(f"quick topic number{i} word{i}", f"q{i}", t=at(6, i * 5), note=False)
        S.drop(f"quick topic number{i} word{i}", "topic check 6.9 of 7.5", f"q{i}", t=at(6, i * 5 + 2), note=False)
    ok, why = S.may_start(at(7))
    assert ok and "attempt 1 of 3" in why and "5 quick" in why
    (tmp / "projects" / "b0" / "output").mkdir(parents=True); (tmp / "projects" / "b0" / "output" / "SHORT.mp4").write_bytes(b"x")
    S.start("built topic zulu", "b0", t=at(7), note=False); S.drop("built topic zulu", "review 7.5", "b0", t=at(9), note=False)
    assert "attempt 2 of 3" in S.may_start(at(9, 5))[1]
    S.start("flagged topic yankee", t=at(9, 6), note=False); S.drop("flagged topic yankee", "topic check", t=at(9, 8), note=False, quick=True)
    assert "attempt 2 of 3" in S.may_start(at(9, 10))[1]
    old = S.cfg; S.cfg = lambda: {**old(), "max_topic_rejects": 6}
    try:
        ok, why = S.may_start(at(9, 10)); assert not ok and "topic check" in why
    finally:
        S.cfg = old


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print("ok", name)
    print("all passed")

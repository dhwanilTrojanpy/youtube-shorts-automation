#!/usr/bin/env python3
"""An approved Short is uploaded ahead with a publish time, never twice, and checked after its time.
Run: .venv/bin/python tests/test_short_schedule.py"""
import datetime as dt, json, sys, tempfile, types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import short_queue as Q  # noqa: E402

SENT, CALLS = [], []
DAY = "2027-01-04"


def setup(clock="2027-01-03T15:00:00+00:00", keep=True):
    tmp = Path(tempfile.mkdtemp()); (tmp / "config").mkdir(); (tmp / "queue").mkdir(); (tmp / "secrets").mkdir()
    (tmp / "secrets/token.json").write_text("{}")
    (tmp / "config/shorts.json").write_text(json.dumps({"posting": {"days": [0, 2, 5], "hour": 18, "needs_approval": True, "tz": "America/Toronto"}}))
    Q.ROOT = tmp; Q.Q = tmp / "queue"; SENT.clear(); CALLS.clear()
    Q.calendar_sync.send = lambda kind, title, **k: SENT.append((kind, title.split(":")[0]))
    Q.now = lambda: dt.datetime.fromisoformat(clock)
    Q.api_queue.turn = lambda *a, **k: __import__("contextlib").nullcontext()

    def fake_upload(cmd, **k):
        CALLS.append(cmd); out = Path(cmd[2]).parent; at = cmd[cmd.index("--publish-at") + 1] if "--publish-at" in cmd else None
        (out / "upload_YOUTUBE_ID.txt").write_text("vid1")
        (out / "upload_STATUS.json").write_text(json.dumps({"privacyStatus": "private", "publishAt": "2027-01-04T23:00:00Z" if (at and keep) else None, "asked_publish_at": at}))
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    Q.RUN = fake_upload
    e = Q.Q / DAY; e.mkdir(); (e / "SHORT.mp4").write_bytes(b"video")
    (e / "upload.json").write_text(json.dumps({"title": "T", "description": "D", "video_file": "SHORT.mp4"}))
    return e


def test_the_slot_is_the_posting_hour_in_the_posting_time_zone():
    setup()
    assert Q.slot(DAY).isoformat() == "2027-01-04T18:00:00-05:00"
    assert Q.slot("2027-07-05").isoformat() == "2027-07-05T18:00:00-04:00"


def test_no_yes_means_nothing_is_timed():
    e = setup(); Q.schedule()
    assert CALLS == [] and not (e / "POSTED.json").exists()


def test_an_approved_short_is_uploaded_once_with_its_publish_time():
    e = setup(); Q.approve(DAY, "yes"); Q.schedule(); Q.schedule(); Q.publish(DAY)
    assert len(CALLS) == 1 and CALLS[0][-2:] == ["--publish-at", "2027-01-04T18:00:00-05:00"], CALLS
    rec = json.loads((e / "POSTED.json").read_text())
    assert rec["schedule_kept"] and rec["public"] is False and rec["publish_at"] == "2027-01-04T18:00:00-05:00"
    assert SENT == [("scheduled", "T")], SENT


def test_a_publish_time_youtube_did_not_keep_is_reported_as_a_failure():
    e = setup(keep=False); Q.approve(DAY, "yes"); Q.schedule()
    assert json.loads((e / "POSTED.json").read_text())["schedule_kept"] is False
    assert SENT == [("waiting", "FAILED")], SENT


def test_a_slot_too_close_is_not_timed_ahead():
    setup(clock="2027-01-04T22:50:00+00:00"); Q.approve(DAY, "yes"); Q.schedule()
    assert CALLS == []


def test_an_upload_that_stopped_half_way_is_never_sent_again():
    e = setup(); Q.approve(DAY, "yes")
    (e / "upload_YOUTUBE_ID.txt").write_text("vid0")
    (e / "upload_STATUS.json").write_text(json.dumps({"privacyStatus": "private", "publishAt": "2027-01-04T23:00:00Z", "asked_publish_at": "2027-01-04T18:00:00-05:00"}))
    Q.schedule()
    assert CALLS == [] and json.loads((e / "POSTED.json").read_text())["id"] == "vid0"


def test_confirm_waits_for_the_time_then_reports_public_or_failed():
    e = setup(); Q.approve(DAY, "yes"); Q.schedule(); SENT.clear()
    Q.video_status = lambda vid: {"privacyStatus": "private"}
    Q.confirm(DAY); assert SENT == []                                  # before the time: nothing
    Q.now = lambda: dt.datetime.fromisoformat("2027-01-04T23:15:00+00:00")
    for _ in range(2):
        try:
            Q.confirm(DAY); raise AssertionError("a private video must fail the check")
        except SystemExit:
            pass
    assert SENT == [("waiting", "FAILED")], SENT                       # one entry, however often it is checked
    Q.video_status = lambda vid: {"privacyStatus": "public"}
    Q.confirm(DAY)
    assert json.loads((e / "POSTED.json").read_text())["public"] is True and SENT[-1] == ("posted", "T")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)

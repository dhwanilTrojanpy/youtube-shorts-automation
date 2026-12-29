#!/usr/bin/env python3
"""Every Short gets three cover ideas, one picked, and a check that must pass. Run: .venv/bin/python tests/test_short_cover.py"""
import json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import short_cover as C  # noqa: E402
import short_queue as Q  # noqa: E402
import upload_youtube as U  # noqa: E402

REAL = ROOT


def photo(path, seed):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1500, 1000), (20 + seed * 30, 30, 60)); d = ImageDraw.Draw(im)
    for k in range(12):
        d.ellipse((100 + k * 97 * (seed + 1) % 1300, 80 + k * 61 % 800, 300 + k * 97 * (seed + 1) % 1300, 280 + k * 61 % 800), fill=(200 - k * 9, 120 + seed * 40, 40 + k * 15))
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path)


def idea(i, layout, words, **k):
    r = {"id": i, "layout": layout, "photo": f"reference/ph/{i}.jpg", "words": words, "accent": "#ffd43b", "subject": [0.1, 0.3, 0.9, 0.7],
         "credit": "Photo: someone", "licence": "public domain", "source": "https://example.org/p", "question": "why?", "answer": "line 3"}
    r.update(k); return r


def setup(ideas=None, name="2027-01-04-door"):
    tmp = Path(tempfile.mkdtemp()); (tmp / "config").mkdir(); (tmp / "assets").mkdir()
    cfg = json.loads((REAL / "config/shorts.json").read_text()); cfg["cover"]["size"] = [540, 960]; cfg["posting"] = {"days": [0, 2, 5], "hour": 18, "needs_approval": True}
    (tmp / "config/shorts.json").write_text(json.dumps(cfg))
    C.ROOT = tmp; C.FONTS[0] = REAL / "assets/fonts/Anton-Regular.ttf"; Q.ROOT = tmp; Q.Q = tmp / "queue"
    here = tmp / "projects" / name; here.mkdir(parents=True)
    for k, i in enumerate("ABC"):
        photo(here / f"reference/ph/{i}.jpg", k)
    (here / "script.json").write_text(json.dumps({"title": "The Lantern Story", "lines": ["One door would not go in.", "Two winters. A lantern fixed the threads."]}))
    ideas = ideas or [idea("A", "top", "WHY A|LANTERN?"), idea("B", "band", "ONE DOOR|TWO WINTERS"), idea("C", "labels", "FIXED WITH|A LANTERN?")]
    (here / "cover_plan.json").write_text(json.dumps({"ideas": ideas}))
    return tmp, here


def rows(rec, name):
    return [r for r in rec["rows"] if r["check"].endswith(name)]


def test_three_ideas_one_pick_and_the_check_passes():
    _, here = setup(); C.make(here)
    assert not C.check(here)["pass"], "passed without a reviewer's pick"
    C.pick(here, "A", "clearest at small size"); rec = C.check(here)
    assert rec["pass"] and rec["pick"] == "A" and rec["layout"] == "top" and rec["licence"], rec
    assert C.passed(here / "output", here / "output/cover.jpg")
    (here / "output/cover.jpg").write_bytes(b"another picture")
    assert not C.passed(here / "output", here / "output/cover.jpg"), "a swapped cover kept the old pass"


def test_two_ideas_or_look_alike_ideas_fail():
    _, here = setup([idea("A", "top", "WHY A|LANTERN?"), idea("B", "band", "ONE DOOR|TWO WINTERS")]); C.make(here)
    assert rows(C.check(here, write=False), "three ideas")[0]["result"] == "FAIL"
    _, here = setup([idea("A", "top", "WHY A|LANTERN?"), idea("B", "top", "WHY A|LANTERN?", photo="reference/ph/A.jpg"), idea("C", "labels", "ONE DOOR")]); C.make(here)
    assert rows(C.check(here, write=False), "the ideas differ")[0]["result"] == "FAIL"


def test_word_count_and_words_outside_the_story_fail():
    _, here = setup([idea("A", "top", "THIS WINTER NEEDED A|LANTERN"), idea("B", "band", "ALIENS BROKE|THE DOOR"), idea("C", "labels", "ONE DOOR")]); C.make(here)
    rec = C.check(here, write=False)
    assert rows(rec, "A: two to four words")[0]["result"] == "FAIL"
    b = rows(rec, "B: true to the story")[0]; assert b["result"] == "FAIL" and "ALIENS" in b["detail"], b
    assert rows(rec, "C: true to the story")[0]["result"] == "PASS"


def test_unreadable_small_fails():
    _, here = setup([idea("A", "band", "ONE DOOR", accent="#1a1a1e"), idea("B", "top", "WHY A|LANTERN?", max_size=24), idea("C", "labels", "TWO WINTERS")]); C.make(here)
    rec = C.check(here, write=False)
    assert "contrast" in rows(rec, "A: readable small")[0]["detail"] and rows(rec, "A: readable small")[0]["result"] == "FAIL"
    assert rows(rec, "B: readable small")[0]["result"] == "FAIL"
    assert rows(rec, "C: readable small")[0]["result"] == "PASS"


def test_no_licence_or_a_subject_outside_the_safe_area_fails():
    _, here = setup([idea("A", "top", "WHY A|LANTERN?", licence=""), idea("B", "band", "ONE DOOR", subject=[0.1, 0.5, 0.9, 0.95]), idea("C", "labels", "TWO WINTERS", subject=None)]); C.make(here)
    rec = C.check(here, write=False)
    assert rows(rec, "A: licence recorded")[0]["result"] == "FAIL"
    assert rows(rec, "B: inside the safe area")[0]["result"] == "FAIL" and rows(rec, "C: inside the safe area")[0]["result"] == "FAIL"
    assert rows(rec, "A: inside the safe area")[0]["result"] == "PASS"


def test_a_cover_like_the_last_one_fails():
    tmp, here = setup(); C.make(here); C.pick(here, "A", "x"); assert C.check(here)["pass"]
    nxt = tmp / "projects/2027-01-06-next"; nxt.mkdir()
    for k, i in enumerate("ABC"):
        photo(nxt / f"reference/ph/{i}.jpg", k + 3)
    (nxt / "script.json").write_text(json.dumps({"lines": ["Why the bridge moved. The mayor and one letter."]}))
    (nxt / "cover_plan.json").write_text(json.dumps({"ideas": [idea("A", "top", "THE BRIDGE|MOVED"), idea("B", "band", "WHY THE|BRIDGE MOVED"), idea("C", "labels", "ONE LETTER")]}))
    C.make(nxt); rec = C.check(nxt, write=False)
    assert rows(rec, "A: not like our last covers")[0]["result"] == "FAIL", "same layout as the last cover passed"
    assert rows(rec, "B: not like our last covers")[0]["result"] == "FAIL", "same first word as the last cover passed"
    assert rows(rec, "C: not like our last covers")[0]["result"] == "PASS"


def test_a_short_is_not_queued_until_its_cover_passed():
    _, here = setup(); out = here / "output"; out.mkdir()
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=108x192:d=1", str(out / "SHORT.mp4")], check=True)
    (out / "upload.json").write_text(json.dumps({"title": "T", "description": "D", "video_file": "SHORT.mp4", "thumbnail": "cover.jpg"}))
    C.make(here)
    try:
        Q.add(str(out), "2027-01-04"); raise AssertionError("queued without a checked cover")
    except SystemExit as e:
        assert "cover" in str(e)
    C.pick(here, "B", "x"); assert C.check(here)["pass"]
    Q.add(str(out), "2027-01-04")
    assert (Q.Q / "2027-01-04/cover.jpg").exists() and (Q.Q / "2027-01-04/COVER.json").exists()
    Q.approve("2027-01-04", "yes"); assert json.loads((Q.Q / "2027-01-04/APPROVED.json").read_text()).get("cover_sha256")


class Call:
    def __init__(self, v): self.v = v


class FakeYT:
    """Answers processing states in turn and counts cover uploads; nothing leaves the machine."""
    def __init__(self, states, fail=None):
        self.states = list(states); self.sets = 0; self.fail = fail
    def videos(self): return self
    def thumbnails(self): return self
    def list(self, part, id):
        if part == "processingDetails":
            s = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            return Call({"items": [{"processingDetails": {"processingStatus": s}}]})
        return Call({"items": [{"snippet": {"thumbnails": {"default": {}, "maxres": {}}}}]})
    def set(self, videoId, media_body):
        self.sets += 1
        if self.fail:
            raise RuntimeError(self.fail)
        return Call({})


def cover_file():
    p = Path(tempfile.mkdtemp()) / "cover.jpg"; p.write_bytes(b"jpg"); return p


def test_the_cover_is_set_once_after_processing():
    yt = FakeYT(["processing", "processing", "succeeded"]); naps = []
    r = U.set_cover(yt, "vid", cover_file(), wait_s=600, step_s=20, sleep=naps.append, run=lambda c: c.v, media="m")
    assert r["set"] and yt.sets == 1 and naps == [20, 20] and r["thumbnails"] == ["default", "maxres"], r


def test_still_processing_means_no_cover_call_and_no_error():
    yt = FakeYT(["processing"]); r = U.set_cover(yt, "vid", cover_file(), wait_s=60, step_s=20, sleep=lambda s: None, run=lambda c: c.v, media="m")
    assert not r["set"] and yt.sets == 0 and "processing" in r["why"], r


def test_a_refused_cover_is_logged_and_never_raises():
    yt = FakeYT(["succeeded"], fail="forbidden: the channel may not set custom thumbnails")
    r = U.set_cover(yt, "vid", cover_file(), sleep=lambda s: None, run=lambda c: c.v, media="m")
    assert not r["set"] and yt.sets == 1 and "forbidden" in r["why"], r
    assert not U.set_cover(yt, "vid", Path("/nonexistent/cover.jpg"))["set"]
    def boom(c): raise OSError("network down")
    assert "network" in U.set_cover(FakeYT(["succeeded"]), "vid", cover_file(), run=boom, media="m")["why"]


def test_the_owner_is_told_to_set_the_cover_when_the_upload_could_not():
    tmp, _ = setup(); e = tmp / "queue/2027-01-04"; e.mkdir(parents=True); (e / "cover.jpg").write_bytes(b"jpg"); meta = {"thumbnail": "cover.jpg"}
    assert "Set this cover in Studio" in Q.cover_note(e, meta) and "no record" in Q.cover_note(e, meta)
    (e / "upload_COVER.json").write_text(json.dumps({"set": False, "why": "forbidden"}))
    n = Q.cover_note(e, meta); assert "forbidden" in n and str(e / "cover.jpg") in n
    (e / "upload_COVER.json").write_text(json.dumps({"set": True, "why": ""}))
    assert Q.cover_note(e, meta) == "" and Q.cover_note(e, {}) == ""


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
    print("all cover tests passed")

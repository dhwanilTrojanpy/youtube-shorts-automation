"""Tests for the rules added from the channel's own numbers (28 December 2026).
Run:  .venv/bin/python tests/test_growth_rules.py"""
import json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))


def text(rel):
    return (ROOT / rel).read_text()


def test_seconds_5_to_10_are_judged_by_name_in_the_holds_seat():
    assert "Seconds 5 to 10, by name" in text("agents/loop-judge.md")
    assert "holds to the end" in text("agents/loop-judge.md")
    assert "still_here_at_10_seconds" in text("agents/viewer-thumb-scroller.md")
    assert "4.4a The second hook: seconds 5 to 10" in text("docs/rules/04_STORY_METHOD.md")
    assert "Seconds 5 to 10" in text("skills/short-review/SKILL.md")


def test_the_last_line_is_judged_by_name_in_the_loop_seat():
    assert "The last line, by name" in text("agents/loop-judge.md")
    assert "The last line earns the loop" in text("docs/rules/04_STORY_METHOD.md")
    assert "The last line" in text("skills/short-review/SKILL.md")


def test_the_title_rule_is_marked_as_weak_evidence():
    row = [l for l in text("docs/rules/04_STORY_METHOD.md").splitlines() if l.startswith("| Title, what our numbers hint")]
    assert len(row) == 1 and "Weak evidence" in row[0] and "not a gate" in row[0]


def test_shorts_are_never_published_in_a_batch():
    assert "Never publish Shorts in a batch" in text("docs/rules/09_DISTRIBUTION.md")
    import short_queue as Q
    tmp = Path(tempfile.mkdtemp()); Q.Q = tmp / "queue"
    (Q.Q / "2026-12-28").mkdir(parents=True); (Q.Q / "2026-12-28" / "upload.json").write_text(json.dumps({"title": "first"}))
    src = tmp / "second"; src.mkdir(); (src / "upload.json").write_text(json.dumps({"title": "second", "description": "d", "video_file": "SHORT.mp4"}))
    try:
        Q.add(src, "2026-12-28")
    except SystemExit as e:
        assert "already holds a Short" in str(e)
    else:
        raise AssertionError("a second Short for the same day was accepted")


def test_no_score_cap_was_added():
    for f in ("agents/loop-judge.md", "agents/viewer-thumb-scroller.md", "skills/short-review/SKILL.md", "docs/rules/04_STORY_METHOD.md"):
        assert "no higher than" not in text(f), f


def test_no_weight_or_pass_mark_moved():
    r = json.loads(text("config/swarm.json"))["review_swarm"]
    assert r["rubric_weights"] == {"hook (first 2 seconds)": 30, "holds to the end": 20, "loop": 15, "sound": 15, "originality": 10, "title and cover": 10}
    assert r["pass"] == {"weighted": 7.8, "hook (first 2 seconds)": 8, "no_item_under": 6, "blockers": 0}
    assert r["max_rounds"] == 2


if __name__ == "__main__":
    n = 0
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f(); n += 1; print("ok", k)
    print(n, "tests passed")

"""The uploader refuses a file that has no approval record. Run: .venv/bin/python tests/test_upload_gate.py
A fake YouTube only: the real sign-in is never loaded here."""
import hashlib, json, sys, tempfile, types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import upload_youtube as U, api_queue  # noqa: E402


class Fake:
    """Answers any call chain; remembers what was inserted."""
    def __init__(self, log): self.log = log
    def __getattr__(self, name):
        def call(*a, **k):
            if name == "insert" and "status" in k.get("body", {}): self.log.append(k["body"])       # a video, not its captions
            return self
        return call
    def next_chunk(self): return None, {"id": "FAKE_ID"}
    def execute(self): return {"items": []}


def setup():
    tmp = Path(tempfile.mkdtemp()); U.ROOT = tmp; U.SECRETS = tmp / "no_secrets_here"
    api_queue.retry = lambda f, what="": f(); api_queue.run = lambda r: r.execute()
    d = tmp / "projects/trial-copy/output"; d.mkdir(parents=True); (d / "V.mp4").write_bytes(b"a video nobody has seen")
    (d / "V.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nhello\n")
    meta = {"title": "A title", "description": "words", "tags": ["one"], "video_file": "V.mp4", "captions": "V.srt"}
    (d / "upload.json").write_text(json.dumps(meta))
    return tmp, d, meta, types.SimpleNamespace(channel=None, publish_at="2030-01-01T00:00:00Z")


def refused(d, meta, args):
    try:
        U.upload(args, meta, d / "upload.json", d)
    except SystemExit as e:
        return str(e)
    return ""


def test_a_file_without_an_approval_record_is_refused_before_any_sign_in():
    tmp, d, meta, args = setup()
    def no_sign_in(*a, **k): raise AssertionError("the sign-in was loaded for a file nobody approved")
    U.service = no_sign_in
    why = refused(d, meta, args); assert "REFUSED" in why and hashlib.sha256((d / "V.mp4").read_bytes()).hexdigest() in why
    assert not list(d.glob("*_YOUTUBE_ID.txt"))
    # a record for another file, a record without his words and a record lying beside the trial copy's output do not count
    (tmp / "queue/2030-01-01").mkdir(parents=True); (tmp / "queue/2030-01-01/APPROVED.json").write_text(json.dumps({"sha256": "0" * 64, "words": "yes"}))
    (tmp / "projects/trial-copy/APPROVED.json").write_text(json.dumps({"sha256": hashlib.sha256((d / "V.mp4").read_bytes()).hexdigest(), "words": "  "}))
    (d / "APPROVED.json").write_text(json.dumps({"sha256": hashlib.sha256((d / "V.mp4").read_bytes()).hexdigest(), "words": "yes"}))
    assert "REFUSED" in refused(d, meta, args)


def test_the_approved_file_goes_up_and_a_changed_file_does_not():
    tmp, d, meta, args = setup(); log = []; U.service = lambda *a, **k: Fake(log)
    h = hashlib.sha256((d / "V.mp4").read_bytes()).hexdigest()
    (tmp / "queue/2030-01-01").mkdir(parents=True); (tmp / "queue/2030-01-01/APPROVED.json").write_text(json.dumps({"sha256": h, "words": "yes, post this one", "by": "owner"}))
    assert refused(d, meta, args) == "" and len(log) == 1 and log[0]["status"]["privacyStatus"] == "private"
    (d / "V.mp4").write_bytes(b"the same video with one frame changed"); assert "REFUSED" in refused(d, meta, args) and len(log) == 1


def test_no_option_skips_the_check():
    src = (ROOT / "tools/upload_youtube.py").read_text(); body = src[src.index("def upload(a, m, meta_path, out):"):]
    assert body.index("approved(out / m[\"video_file\"])") < body.index("service(")          # the check comes before the sign-in
    for word in ("--force", "--skip", "--no-approval", "--unapproved"):
        assert word not in src


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)

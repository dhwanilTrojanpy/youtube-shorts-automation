"""Tests for tools/api_queue.py. Run:  .venv/bin/python -m pytest tests/test_api_queue.py -q   (or: python tests/test_api_queue.py)"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
os.environ["API_QUEUE_LOCK"] = str(Path(tempfile.mkdtemp()) / "line.lock")
os.environ.pop("API_QUEUE_HELD", None)
import api_queue  # noqa: E402


class Resp:
    def __init__(self, status):
        self.status = status


class FakeHttpError(Exception):
    def __init__(self, status, reason=None, text=""):
        super().__init__(text or f"HTTP {status}")
        self.resp = Resp(status)
        self.content = json.dumps({"error": {"errors": [{"reason": reason}] if reason else []}}).encode()


def flaky(errors, result="done"):
    left = list(errors)

    def fn():
        if left:
            raise left.pop(0)
        return result
    return fn


def no_sleep():
    slept = []
    api_queue._sleep = slept.append
    return slept


def test_rate_limit_is_tried_again():
    slept = no_sleep()
    assert api_queue.retry(flaky([FakeHttpError(403, "rateLimitExceeded"), FakeHttpError(429), FakeHttpError(503)])) == "done"
    assert len(slept) == 3 and slept[0] < slept[1] < slept[2]


def test_rate_limit_text_without_reason_is_tried_again():
    no_sleep()
    assert api_queue.retry(flaky([FakeHttpError(403, None, 'returned "Rate Limit Exceeded"')])) == "done"


def test_daily_quota_and_bad_request_are_not_tried_again():
    slept = no_sleep()
    for err in (FakeHttpError(403, "quotaExceeded"), FakeHttpError(403, "forbidden"), FakeHttpError(400), FakeHttpError(401), ValueError("x")):
        try:
            api_queue.retry(flaky([err])); raise AssertionError("should have raised")
        except type(err):
            pass
    assert slept == []


def test_gives_up_after_the_limit():
    no_sleep()
    try:
        api_queue.retry(flaky([FakeHttpError(429)] * 4), tries=3); raise AssertionError("should have raised")
    except FakeHttpError:
        pass


def test_run_calls_execute():
    no_sleep()

    class Req:
        execute = staticmethod(flaky([FakeHttpError(500)], {"id": "x"}))
    assert api_queue.run(Req) == {"id": "x"}


def test_second_job_waits_for_the_first():
    api_queue._sleep = time.sleep
    env = dict(os.environ); env.pop("API_QUEUE_HELD", None)
    p = subprocess.Popen([sys.executable, str(ROOT / "tools/api_queue.py"), "hold", "1.5"], env=env, stdout=subprocess.PIPE, text=True)
    assert "holding" in p.stdout.readline()
    start = time.time()
    with api_queue.turn("second job", wait=20) as got:
        waited = time.time() - start
    p.wait()
    assert got and waited >= 1.0, waited


def test_goes_ahead_when_the_wait_is_over():
    api_queue._sleep = time.sleep
    env = dict(os.environ); env.pop("API_QUEUE_HELD", None)
    p = subprocess.Popen([sys.executable, str(ROOT / "tools/api_queue.py"), "hold", "2"], env=env, stdout=subprocess.PIPE, text=True)
    assert "holding" in p.stdout.readline()
    start = time.time()
    with api_queue.turn("impatient job", wait=0.3) as got:
        waited = time.time() - start
    p.wait()
    assert got is False and waited < 1.5


def test_a_job_does_not_wait_for_itself():
    with api_queue.turn("outer", wait=5) as a:
        start = time.time()
        with api_queue.turn("inner", wait=5) as b:
            pass
        # a tool started by this job inherits the mark and does not wait either
        r = subprocess.run([sys.executable, str(ROOT / "tools/api_queue.py"), "hold", "0"], capture_output=True, text=True, timeout=10)
    assert a and b and time.time() - start < 3 and "released" in r.stdout
    assert "API_QUEUE_HELD" not in os.environ


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print("ok", name)
    print("all passed")

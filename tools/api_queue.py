#!/usr/bin/env python3
"""One line for everything on this machine that posts to or updates YouTube or the calendar.

Why: several jobs writing at the same minute get "Rate Limit Exceeded" from Google and fail. With this file a job
waits for its turn instead, and a call that is told "slow down" is tried again a little later.

  import api_queue
  with api_queue.turn("upload: my video"):        # waits while another job on this machine holds the line
      api_queue.run(request)                      # request.execute(), tried again on a slow-down or server answer
      api_queue.retry(lambda: request.next_chunk())   # the same for any other call

  .venv/bin/python tools/api_queue.py status      who holds the line now
  .venv/bin/python tools/api_queue.py hold 20     hold the line for 20 seconds (for testing)

- The line is one lock file shared by every repo on the machine: API_QUEUE_LOCK, default ~/.cache/api-queue/line.lock
- A job waits up to API_QUEUE_WAIT seconds (default 2700). If the line is still busy it goes ahead anyway and says
  so: a late write is better than a lost one, and the retry below still protects it.
- Tried again: HTTP 429, 500, 502, 503, 504, and 403 with the reason rateLimitExceeded or userRateLimitExceeded,
  and a dropped connection. Waits 2, 4, 8 ... seconds (at most 64) plus a random part, API_QUEUE_TRIES times (default 7).
- Not tried again: a used-up daily quota (403 quotaExceeded), a refused sign-in, a wrong request. Waiting cannot fix those.
- A tool started by a job that already holds the line (an upload started by the posting queue) does not wait for itself.
"""
import contextlib, fcntl, json, os, random, sys, time
from pathlib import Path

LOCK = Path(os.environ.get("API_QUEUE_LOCK") or Path.home() / ".cache/api-queue/line.lock")
WAIT = float(os.environ.get("API_QUEUE_WAIT", 2700))
TRIES = int(os.environ.get("API_QUEUE_TRIES", 7))
RETRY_STATUS = {429, 500, 502, 503, 504}
RETRY_REASONS = {"rateLimitExceeded", "userRateLimitExceeded", "backendError", "internalError"}
_sleep = time.sleep          # the tests replace this


def _say(msg):
    print(f"api queue: {msg}", file=sys.stderr, flush=True)


@contextlib.contextmanager
def turn(what="", wait=None):
    """Hold the machine-wide line for the length of the block."""
    if os.environ.get("API_QUEUE_HELD"):          # this process, or the job that started it, already holds it
        yield True; return
    wait = WAIT if wait is None else wait
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    f = open(LOCK, "a+"); got = False; start = time.time(); told = False
    try:
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); got = True; break
            except OSError:
                if time.time() - start >= wait:
                    break
                if not told:
                    f.seek(0); _say(f"waiting for my turn ({what}); the line is held by: {f.read().strip()[:200] or 'another job'}"); told = True
                _sleep(min(2.0, max(0.05, wait / 20)))
        if got:
            if told:
                _say(f"my turn after {time.time() - start:.0f} s ({what})")
            f.seek(0); f.truncate(); f.write(json.dumps({"pid": os.getpid(), "what": what, "since": time.strftime("%Y-%m-%d %H:%M:%S")})); f.flush()
        else:
            _say(f"still busy after {wait:.0f} s; going ahead without the line ({what})")
        os.environ["API_QUEUE_HELD"] = str(os.getpid())
        try:
            yield got
        finally:
            os.environ.pop("API_QUEUE_HELD", None)
            if got:
                f.seek(0); f.truncate(); f.flush()
    finally:
        f.close()                                  # closing the file gives the line back, also if the job is killed


def _status_and_reason(e):
    status = getattr(getattr(e, "resp", None), "status", None)
    try:
        status = int(status)
    except (TypeError, ValueError):
        status = None
    reasons = set()
    try:
        content = getattr(e, "content", b"") or b""
        err = json.loads(content.decode("utf-8", "replace") if isinstance(content, bytes) else content).get("error", {})
        reasons = {x.get("reason", "") for x in err.get("errors", [])} if isinstance(err, dict) else set()
    except Exception:  # noqa: BLE001
        pass
    return status, reasons


def retryable(e):
    """True when waiting and asking again can help."""
    if isinstance(e, (ConnectionError, TimeoutError)):
        return True
    status, reasons = _status_and_reason(e)
    if status in RETRY_STATUS:
        return True
    if status == 403:
        text = str(e)
        return bool(reasons & RETRY_REASONS) or (not reasons and "Rate Limit Exceeded" in text)
    return False


def retry(fn, tries=None, what=""):
    """Call fn(); on a slow-down or server answer wait and call again."""
    tries = TRIES if tries is None else tries; n = 0
    while True:
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            n += 1
            if n > tries or not retryable(e):
                raise
            pause = min(64, 2 ** n) + random.random()
            _say(f"asked to slow down ({str(e)[:120]}); try {n} of {tries} in {pause:.0f} s {what}".rstrip())
            _sleep(pause)


def run(request, tries=None):
    """request.execute() with the retry above."""
    return retry(request.execute, tries)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["status"]:
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        with open(LOCK, "a+") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); print("the line is free")
            except OSError:
                f.seek(0); print("the line is held by:", f.read().strip() or "another job")
    elif a[:1] == ["hold"] and len(a) > 1:
        with turn("test hold"):
            print("holding the line", flush=True); time.sleep(float(a[1]))
        print("released")
    else:
        sys.exit(__doc__)

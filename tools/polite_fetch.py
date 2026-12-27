"""Polite fetching for research and collection jobs. Every script that downloads pages, pictures or video for a
project uses this instead of calling urllib / requests / curl in its own loop.

    from polite_fetch import Fetcher
    f = Fetcher()                        # one per job
    r = f.get(url)                       # -> Result(ok, status, body, why)
    f.download(url, "reference/video/x.webm")

Rules it enforces (owner and platform rules; docs/rules/01_RESEARCH.md):
1. The first refusal stops the host. On 429, 403, 401, 451, 503-with-Retry-After, or a bot-check page, no further
   request goes to that host until the wait the site states (Retry-After) is over; with none stated, 10 minutes.
   The wait is capped at MAX_WAIT_S (15 minutes): a longer one means the host is closed for this job.
2. A second refusal from the same host closes it for the whole job. There is no retry loop anywhere in here.
3. A hard cap on requests per host per job (default 60), and a pause between requests to one host (default 3 s).
4. The client label is generic. A header that carries the channel's name, the owner's name or e-mail, or any word
   in config "private_words" is refused before anything is sent (PrivateHeader).
It never works around a refusal: no other client label, no cookies, no proxy, no headless browser.

Self-test (no network): .venv/bin/python tools/polite_fetch.py --selftest
"""
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
GENERIC_UA = "Mozilla/5.0 (research; contact via site form)"
REFUSALS = {401, 403, 429, 451}
BOT_MARKS = ("confirm you're not a bot", "confirm you’re not a bot", "captcha", "javascript is required", "unusual traffic", "too many requests")
DEFAULT_WAIT_S = 600
MAX_WAIT_S = 900


class PrivateHeader(ValueError):
    """A request header carried a private word (channel, owner, e-mail)."""


class HostClosed(RuntimeError):
    """The host refused earlier in this job; nothing more is sent to it."""


@dataclass
class Result:
    ok: bool
    status: int
    body: bytes
    why: str = ""
    headers: dict = None


def private_words():
    """Lower-case words that must never appear in a request header."""
    words = {"your-channel"}  # plus every channel name and handle found in config/channels/*.json below
    for f in (ROOT / "config/channels").glob("*.json") if (ROOT / "config/channels").exists() else []:
        try:
            c = json.loads(f.read_text())
        except Exception:
            continue
        for k in ("channel_name", "handle", "title", "owner", "owner_name", "email", "contact"):
            v = c.get(k)
            if isinstance(v, str) and len(v.strip()) >= 4:
                words.add(v.strip().lower().lstrip("@"))
        words.add(f.stem.lower())
    pw = ROOT / "config/private_words.json"
    if pw.exists():
        try:
            words |= {str(w).lower() for w in json.loads(pw.read_text()) if len(str(w)) >= 4}
        except Exception:
            pass
    return words


def check_headers(headers, words=None):
    words = private_words() if words is None else {w.lower() for w in words}
    for k, v in (headers or {}).items():
        low = f"{k}: {v}".lower()
        if "@" in str(v) and "." in str(v).split("@")[-1]:
            raise PrivateHeader(f"header {k} carries an e-mail address")
        for w in words:
            if w and w in low:
                raise PrivateHeader(f"header {k} carries a private word")
    return True


def parse_retry_after(value, now=None):
    """Seconds to wait from a Retry-After header (a number of seconds or an HTTP date); None when absent or unreadable."""
    if value is None:
        return None
    value = str(value).strip()
    if value.isdigit():
        return int(value)
    try:
        from email.utils import parsedate_to_datetime
        t = parsedate_to_datetime(value).timestamp()
        return max(0, int(t - (time.time() if now is None else now)))
    except Exception:
        return None


def is_refusal(status, headers, body):
    if status in REFUSALS:
        return True
    if status == 503 and (headers or {}).get("Retry-After"):
        return True
    head = (body or b"")[:4000].decode("utf-8", "ignore").lower()
    return status in (200, 202, 247, 307) and any(m in head for m in BOT_MARKS) and len(body or b"") < 20000


class Fetcher:
    def __init__(self, per_host_cap=60, pause_s=3.0, opener=None, clock=time.time, sleep=time.sleep, words=None):
        self.cap, self.pause = per_host_cap, pause_s
        self.opener = opener or self._urlopen
        self.clock, self.sleep = clock, sleep
        self.words = words
        self.count, self.last, self.closed_until, self.refusals, self.log = {}, {}, {}, {}, []

    @staticmethod
    def _urlopen(url, headers, timeout):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers or {}), e.read() if hasattr(e, "read") else b""

    def state(self, host):
        """'open', 'waiting' (a stated wait is running) or 'closed' (for the rest of the job)."""
        until = self.closed_until.get(host)
        if until is None:
            return "open"
        if until == float("inf"):
            return "closed"
        return "waiting" if self.clock() < until else "open"

    def get(self, url, headers=None, timeout=60):
        host = urlsplit(url).netloc.lower()
        h = {"User-Agent": GENERIC_UA, **(headers or {})}
        check_headers(h, self.words)
        st = self.state(host)
        if st != "open":
            raise HostClosed(f"{host} refused earlier ({st}); nothing sent")
        if self.count.get(host, 0) >= self.cap:
            self.closed_until[host] = float("inf")
            raise HostClosed(f"{host}: the cap of {self.cap} requests for this job is reached")
        gap = self.pause - (self.clock() - self.last.get(host, -1e9))
        if gap > 0:
            self.sleep(gap)
        self.count[host] = self.count.get(host, 0) + 1
        self.last[host] = self.clock()
        status, rh, body = self.opener(url, h, timeout)
        if is_refusal(status, rh, body):
            n = self.refusals[host] = self.refusals.get(host, 0) + 1
            wait = parse_retry_after((rh or {}).get("Retry-After"))
            wait = DEFAULT_WAIT_S if wait is None else wait
            if n >= 2 or wait > MAX_WAIT_S:
                self.closed_until[host] = float("inf")
                why = f"refused ({status}); {host} is closed for this job"
            else:
                self.closed_until[host] = self.clock() + wait
                why = f"refused ({status}); {host} is left alone for {wait} s"
            self.log.append({"url": url, "status": status, "why": why})
            return Result(False, status, body or b"", why, rh)
        self.log.append({"url": url, "status": status})
        return Result(200 <= status < 300, status, body or b"", "" if 200 <= status < 300 else f"HTTP {status}", rh)

    def download(self, url, path, headers=None, timeout=600):
        r = self.get(url, headers, timeout)
        if r.ok:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_bytes(r.body)
        return r


def selftest():
    t = [1000.0]
    sent = []

    def fake(seq):
        it = iter(seq)

        def op(url, headers, timeout):
            sent.append((url, headers))
            return next(it)
        return op

    def mk(seq, **kw):
        return Fetcher(opener=fake(seq), clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s), words={"secretchannel", "owner name"}, **kw)

    # 1. the first 429 stops the host: the next call sends nothing
    sent.clear(); f = mk([(429, {"Retry-After": "120"}, b""), (200, {}, b"ok")])
    r = f.get("https://a.example/1"); assert not r.ok and "120 s" in r.why
    try:
        f.get("https://a.example/2"); raise AssertionError("sent after a refusal")
    except HostClosed:
        pass
    assert len(sent) == 1
    # 2. after the stated wait the host opens again; a second refusal closes it for the job
    t[0] += 121; f.opener = fake([(429, {}, b"")])
    r = f.get("https://a.example/3"); assert not r.ok and f.state("a.example") == "closed"
    t[0] += 10 ** 6
    try:
        f.get("https://a.example/4"); raise AssertionError("sent to a closed host")
    except HostClosed:
        pass
    # 3. no Retry-After: the default wait; a stated wait over the cap closes the host
    f = mk([(403, {}, b"")]); f.get("https://b.example/"); assert f.state("b.example") == "waiting"
    t[0] += DEFAULT_WAIT_S + 1; assert f.state("b.example") == "open"
    f = mk([(429, {"Retry-After": "86400"}, b"")]); f.get("https://c.example/"); assert f.state("c.example") == "closed"
    # 4. a bot-check page counts as a refusal; other hosts are not touched by it
    f = mk([(200, {}, b"<html>Sign in to confirm you're not a bot</html>"), (200, {}, b"fine")])
    assert not f.get("https://d.example/").ok and f.get("https://e.example/").ok
    # 5. the hard cap
    f = mk([(200, {}, b"x")] * 5, per_host_cap=3, pause_s=0)
    for i in range(3):
        assert f.get(f"https://g.example/{i}").ok
    try:
        f.get("https://g.example/9"); raise AssertionError("cap not applied")
    except HostClosed:
        pass
    # 6. the pause between requests to one host
    f = mk([(200, {}, b"x")] * 2, pause_s=3); t0 = t[0]; f.get("https://h.example/1"); f.get("https://h.example/2"); assert t[0] - t0 >= 3
    # 7. private words and e-mail addresses never go out in a header; the default label is generic
    sent.clear(); f = mk([(200, {}, b"x")])
    for bad in ({"User-Agent": "SecretChannel research bot"}, {"From": "someone@example.com"}, {"X-Contact": "Owner Name"}):
        try:
            f.get("https://i.example/", headers=bad); raise AssertionError("private header sent")
        except PrivateHeader:
            pass
    assert not sent
    f.get("https://i.example/"); assert sent[0][1]["User-Agent"] == GENERIC_UA
    check_headers({"User-Agent": GENERIC_UA})   # the real word list accepts the generic label
    for w in ("your-channel",):
        try:
            check_headers({"User-Agent": f"{w} bot"}); raise AssertionError("channel name allowed")
        except PrivateHeader:
            pass
    assert parse_retry_after("90") == 90 and parse_retry_after(None) is None and parse_retry_after("junk") is None
    print("polite_fetch self-test: all 7 groups pass")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        print(__doc__)

#!/usr/bin/env python3
"""Capture a PUBLIC web page as a full-page PNG, with a sidecar JSON (address, date, match box).

For the Your Channel `headline` / `page` / `postcard` scenes: the real page, shown with its
address and the date we fetched it, and the pixel box of a phrase so the edit can highlight it.

Rules this tool keeps (docs/rules/04_BUILD.md):
  - robots.txt is checked first. If the site forbids automated access the page is NOT fetched:
    the owner captures it by hand, or the headline is typeset with outlet and date.
  - A login wall, paywall, bot check, HTTP 401/403/429: stop, report {"blocked": reason}. Nothing
    is retried, hidden, removed or worked around.
  - A cookie banner is declined only when the page has a plain "Reject" / "Decline" button;
    otherwise it is left as it is.

Use:
  .venv/bin/python tools/capture_page.py <url> <out_dir> [--match "text"] [--name x] [--width 1280]
  from capture_page import capture;  info = capture(url, out_dir, match="a phrase on the page")

Needs: the `playwright` Python package (Apache-2.0) and its Chromium
(`.venv/bin/python -m playwright install chromium`).
"""
import argparse, datetime, json, re, sys, urllib.parse, urllib.robotparser
from pathlib import Path

import requests

BOT_NAME = "ResearchCapture"   # generic on purpose: the channel name never goes into an outside request
UA_SUFFIX = f" {BOT_NAME}/1.0 (page capture for citation; personal project)"
MAX_HEIGHT = 12000  # px of the saved PNG
BY_HAND = ("Not captured. The owner must capture this page by hand (browser screenshot, note the address "
           "and date), or the headline must be typeset with the outlet name and date.")

# obvious markers only; visible text and title, lower case
TEXT_MARKERS = [
    ("captcha", "bot_check"), ("verify you are human", "bot_check"), ("verify you are a human", "bot_check"),
    ("verifying you are human", "bot_check"), ("are you a robot", "bot_check"),
    ("unusual traffic", "bot_check"), ("checking your browser", "bot_check"),
    ("press and hold", "bot_check"), ("access denied", "access_denied"),
    ("subscribe to continue", "paywall"), ("subscribe to read", "paywall"),
    ("subscribe to keep reading", "paywall"), ("to continue reading, subscribe", "paywall"),
    ("this article is for subscribers", "paywall"), ("already a subscriber?", "paywall"),
    ("sign in to continue", "login"), ("log in to continue", "login"), ("login to continue", "login"),
    ("you must be logged in", "login"),
]
FRAME_MARKERS = ["challenges.cloudflare.com", "captcha-delivery.com", "px-captcha", "hcaptcha.com/captcha"]
REJECT_WORDS = ["reject", "reject all", "decline", "decline all", "reject cookies", "reject all cookies",
                "decline cookies", "reject non-essential", "reject non-essential cookies",
                "reject optional cookies", "decline optional cookies"]


def robots_allowed(url, timeout=20):
    """(allowed: bool, note: str). Uses urllib.robotparser on the site's robots.txt for a generic
    user agent. Unreachable or refusing robots.txt counts as not allowed (we do not guess)."""
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        return False, "not an http(s) address"
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        r = requests.get(robots_url, timeout=timeout, headers={"User-Agent": f"{BOT_NAME}/1.0"})
    except requests.RequestException as e:
        return False, f"robots.txt could not be read ({type(e).__name__})"
    if r.status_code in (401, 403):
        return False, f"robots.txt answered HTTP {r.status_code} (site refuses automated access)"
    if r.status_code == 429 or r.status_code >= 500:
        return False, f"robots.txt answered HTTP {r.status_code}"
    if r.status_code >= 400:
        return True, f"no robots.txt (HTTP {r.status_code})"
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(r.text.splitlines())
    ok = rp.can_fetch(BOT_NAME, url) and rp.can_fetch("*", url)
    return ok, "allowed by robots.txt" if ok else "disallowed by robots.txt"


def _slug(url):
    p = urllib.parse.urlparse(url)
    s = re.sub(r"[^a-z0-9]+", "-", (p.netloc.replace("www.", "") + p.path).lower()).strip("-")
    return s[:80] or "page"


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# Finds the first `limit` places where the visible text contains the phrase (case and spacing
# ignored). Returns line boxes in page CSS pixels. Text is only read, nothing on the page changes.
_MATCH_JS = r"""
([needle, limit]) => {
  const norm = s => s.replace(/\s+/g, ' ').toLowerCase();
  const want = norm(needle).trim();
  if (!want) return [];
  const visible = el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'TITLE', 'HEAD']);
  // deepest elements whose own text holds the phrase
  const holders = [];
  const walk = el => {
    if (SKIP.has(el.tagName) || !visible(el)) return false;
    if (!norm(el.textContent || '').includes(want)) return false;
    let inChild = false;
    for (const c of el.children) if (walk(c)) inChild = true;
    if (!inChild) holders.push(el);
    return true;
  };
  walk(document.body);
  const out = [];
  for (const el of holders) {
    if (out.length >= limit) break;
    // map the phrase back to text nodes so the box is the phrase, not the whole paragraph
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let flat = '', map = [], prevSpace = true, n;
    while ((n = tw.nextNode())) {
      const pe = n.parentElement;
      if (!pe || SKIP.has(pe.tagName)) continue;
      const t = n.nodeValue;
      for (let i = 0; i < t.length; i++) {
        const sp = /\s/.test(t[i]);
        if (sp && prevSpace) continue;
        flat += sp ? ' ' : t[i].toLowerCase();
        map.push([n, i]);
        prevSpace = sp;
      }
    }
    const at = flat.indexOf(want);
    let rects = [], text = '';
    if (at >= 0) {
      const a = map[at], b = map[at + want.length - 1];
      const range = document.createRange();
      range.setStart(a[0], a[1]); range.setEnd(b[0], b[1] + 1);
      text = range.toString().replace(/\s+/g, ' ').trim();
      rects = [...range.getClientRects()].filter(r => r.width > 1 && r.height > 1);
    }
    if (!rects.length) { rects = [el.getBoundingClientRect()]; text = (el.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 300); }
    // merge rects that sit on the same line
    const lines = [];
    for (const r of rects) {
      const L = lines.find(l => Math.abs(l.cy - (r.top + r.height / 2)) < r.height * 0.5);
      if (L) { L.x0 = Math.min(L.x0, r.left); L.x1 = Math.max(L.x1, r.right); L.y0 = Math.min(L.y0, r.top); L.y1 = Math.max(L.y1, r.bottom); }
      else lines.push({cy: r.top + r.height / 2, x0: r.left, x1: r.right, y0: r.top, y1: r.bottom});
    }
    const sx = window.scrollX, sy = window.scrollY;
    const cs = getComputedStyle(el);
    out.push({text, tag: el.tagName.toLowerCase(), font_px: parseFloat(cs.fontSize) || null,
              lines: lines.map(l => ({x: l.x0 + sx, y: l.y0 + sy, w: l.x1 - l.x0, h: l.y1 - l.y0}))});
  }
  return out;
}
"""


def _boxes(raw, scale, img_w, img_h):
    """Page CSS pixels -> PNG pixels and 0..1 fractions; drops anything below the saved height."""
    def box(b):
        x, y, w, h = (b["x"] * scale, b["y"] * scale, b["w"] * scale, b["h"] * scale)
        return {"px": {"x": round(x), "y": round(y), "w": round(w), "h": round(h)},
                "frac": {"x": round(x / img_w, 5), "y": round(y / img_h, 5),
                         "w": round(w / img_w, 5), "h": round(h / img_h, 5)}}
    out = []
    for m in raw:
        lines = [l for l in m["lines"] if (l["y"] + l["h"]) * scale <= img_h and l["x"] >= 0]
        if not lines:
            continue
        x0 = min(l["x"] for l in lines); y0 = min(l["y"] for l in lines)
        x1 = max(l["x"] + l["w"] for l in lines); y1 = max(l["y"] + l["h"] for l in lines)
        u = box({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
        out.append({"text": m["text"], "tag": m["tag"], "font_px": m.get("font_px"),
                    "px": u["px"], "frac": u["frac"], "lines": [box(l) for l in lines]})
    return out


def _detect_block(page, status):
    if status in (401, 403, 429):
        return f"http_{status}", f"the site answered HTTP {status}"
    if status and status >= 400:
        return f"http_{status}", f"the site answered HTTP {status}"
    try:
        title = (page.title() or "").lower()
        text = (page.evaluate("() => (document.body ? document.body.innerText : '').slice(0, 20000)") or "").lower()
    except Exception:
        title, text = "", ""
    if title.strip() in ("just a moment...", "attention required! | cloudflare", "access denied"):
        return "bot_check", f"page title is '{title.strip()}'"
    # a long article that merely mentions one of these words is not a wall: markers count only
    # near the top of the page or on a short page
    head = title + "\n" + (text if len(text) < 3000 else text[:1500])
    for marker, reason in TEXT_MARKERS:
        if marker in head:
            return reason, f"the page shows '{marker}'"
    for f in page.frames:
        for fm in FRAME_MARKERS:
            if fm in (f.url or ""):
                return "bot_check", f"the page loads a challenge frame ({fm})"
    return None, None


def _decline_cookies(page):
    """Clicks a plain Reject / Decline button if the page shows one. Never clicks Accept, never
    removes or hides the banner."""
    try:
        for role in ("button", "link"):
            for word in REJECT_WORDS:
                loc = page.get_by_role(role, name=re.compile(rf"^\s*{re.escape(word)}\s*$", re.I))
                if loc.count() and loc.first.is_visible():
                    label = loc.first.inner_text().strip()
                    loc.first.click(timeout=3000)
                    page.wait_for_timeout(600)
                    return f"declined ('{label}')"
    except Exception:
        return "left as is (decline button did not respond)"
    return "none declined"


def capture(url, out_dir, name=None, match=None, width=1280, full_page=True, scale=1, max_matches=3,
            timeout=45):
    """Save a full-page PNG of a public page plus `<name>.json` beside it. Returns the dict.

    On success: {"file", "json", "url", "final_url", "title", "site", "host", "fetched",
                 "viewport_width", "scale", "image": {"w", "h"}, "page_height_px", "truncated",
                 "cookie_banner", "robots", and with `match`: "match", "matches": [...]}
      each match: {"text", "tag", "font_px", "px": {x, y, w, h}, "frac": {x, y, w, h},
                   "lines": [{"px": {...}, "frac": {...}}, ...]}   (px = pixels in the PNG,
                   frac = share of the image, 0..1; "lines" = one box per text line of the phrase)
    When refused: {"blocked": "robots" | "http_403" | "http_429" | "bot_check" | "paywall" |
                   "login" | "access_denied" | "error", "detail", "next_step", "url", "file": None}
    """
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") if name else _slug(url)
    png, side = out_dir / f"{name}.png", out_dir / f"{name}.json"
    host = urllib.parse.urlparse(url).netloc
    base = {"url": url, "host": host, "fetched": _now()}

    def blocked(reason, detail, extra=None):
        d = dict(base, blocked=reason, detail=detail, next_step=BY_HAND, file=None)
        d.update(extra or {})
        side.write_text(json.dumps(d, indent=2, ensure_ascii=False))
        d["json"] = str(side)
        return d

    ok, note = robots_allowed(url)
    if not ok:
        return blocked("robots", note)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return blocked("error", "playwright is not installed: uv pip install --python .venv/bin/python playwright "
                                "&& .venv/bin/python -m playwright install chromium")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                default_ua = browser.new_context().new_page().evaluate("() => navigator.userAgent")
                ctx = browser.new_context(viewport={"width": int(width), "height": 900},
                                          device_scale_factor=scale, user_agent=default_ua + UA_SUFFIX,
                                          locale="en-US")
                page = ctx.new_page()
                resp = page.goto(url, wait_until="load", timeout=timeout * 1000)
                try:
                    page.wait_for_load_state("networkidle", timeout=6000)
                except Exception:
                    pass
                status = resp.status if resp else None
                final_url = page.url
                fhost = urllib.parse.urlparse(final_url).netloc
                if fhost != host:  # redirected to another site: that site's robots.txt counts too
                    ok2, note2 = robots_allowed(final_url)
                    if not ok2:
                        return blocked("robots", f"redirected to {fhost}: {note2}", {"final_url": final_url})
                reason, detail = _detect_block(page, status)
                if reason:
                    return blocked(reason, detail, {"final_url": final_url, "http_status": status})
                cookie = _decline_cookies(page)

                # let lazy pictures load: one slow pass down the page, then back to the top
                css_cap = int(MAX_HEIGHT / scale)
                page_h = page.evaluate("() => Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)")
                if full_page:
                    y = 0
                    while y < min(page_h, css_cap):
                        page.evaluate("y => window.scrollTo(0, y)", y)
                        page.wait_for_timeout(120)
                        y += 800
                    page.evaluate("() => window.scrollTo(0, 0)")
                    page.wait_for_timeout(400)
                    page_h = page.evaluate("() => Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)")
                raw = page.evaluate(_MATCH_JS, [match, int(max_matches)]) if match else []
                shot_h = min(page_h, css_cap) if full_page else 900
                if full_page:
                    page.screenshot(path=str(png), full_page=True,
                                    clip={"x": 0, "y": 0, "width": int(width), "height": shot_h})
                else:
                    page.screenshot(path=str(png))
                title = page.title()
                site = page.evaluate("() => { const m = document.querySelector('meta[property=\"og:site_name\"]');"
                                     " return m ? m.content : ''; }") or fhost.replace("www.", "")
            finally:
                browser.close()
    except Exception as e:
        return blocked("error", f"{type(e).__name__}: {str(e)[:300]}")

    from PIL import Image
    with Image.open(png) as im:
        img_w, img_h = im.size
    info = dict(base, file=str(png), final_url=final_url, title=title, site=site, host=fhost,
                http_status=status, viewport_width=int(width), scale=scale,
                image={"w": img_w, "h": img_h}, page_height_px=int(page_h * scale),
                truncated=bool(full_page and page_h > css_cap), cookie_banner=cookie, robots=note)
    if match:
        info["match"] = match
        info["matches"] = _boxes(raw, scale, img_w, img_h)
        if not info["matches"]:
            info["match_note"] = "phrase not found in the visible text of the saved part of the page"
    side.write_text(json.dumps(info, indent=2, ensure_ascii=False))
    info["json"] = str(side)
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Full-page PNG of a public page, with address, date and match box.")
    ap.add_argument("url"); ap.add_argument("out_dir")
    ap.add_argument("--match", help="a phrase on the page; its box is written to the JSON")
    ap.add_argument("--name", help="file name without extension")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--scale", type=float, default=1, help="device scale (2 = sharper text, PNG twice as wide)")
    ap.add_argument("--viewport-only", action="store_true", help="only the first screen, not the full page")
    a = ap.parse_args()
    res = capture(a.url, a.out_dir, name=a.name, match=a.match, width=a.width,
                  full_page=not a.viewport_only, scale=a.scale)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res.get("file") else 2)

#!/usr/bin/env python3
"""Story Shorts: is this one our own, and different from our last ones? (YouTube's repetitive-content rule.)

  .venv/bin/python tools/short_unique.py projects/<slug> [--search]

Checks
1. Against every other Short in projects/ (their lines.json): shared 5-word phrases under 10%; the first line and the
   last line do not start with the same three words as any of the last six; the hook shape in script.json ("hook_shape")
   differs from the last three; the engine and palette in script.json differ from the previous Short.
2. --search: searches YouTube for the title and lists Shorts whose titles share most of its words. Three or more
   look-alikes is a BLOCK: tell it from another side. Reads public search pages only; stops at a bot check.
Writes output/UNIQUE.json. Exit 1 on a BLOCK. It cannot judge whether the *angle* is new: the originality seat does.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
toks = lambda s: re.findall(r"[a-z0-9']+", s.lower())
grams = lambda w, k=5: {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def load(p):
    try:
        lines = json.loads((p / "lines.json").read_text())
    except Exception:
        return None
    s = json.loads((p / "script.json").read_text()) if (p / "script.json").exists() else {}
    return {"slug": p.name, "lines": [l.get("text", l["say"]) for l in lines], "script": s, "mtime": (p / "lines.json").stat().st_mtime}


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    here = Path(a[0]).resolve(); me = load(here)
    if not me:
        sys.exit("lines.json is missing")
    others = sorted((o for o in (load(p) for p in here.parent.iterdir() if p.is_dir() and p != here) if o), key=lambda o: -o["mtime"])
    rows = []; add = lambda lvl, what, why: rows.append({"level": lvl, "check": what, "detail": why})
    mine = grams(toks(" ".join(me["lines"])))
    for o in others:
        share = len(mine & grams(toks(" ".join(o["lines"])))) / max(1, len(mine))
        if share >= 0.10:
            add("BLOCK", "shared phrases", f"{share:.0%} of the 5-word phrases are also in {o['slug']}")
    for o in others[:6]:
        for which, idx in (("first", 0), ("last", -1)):
            if toks(me["lines"][idx])[:3] == toks(o["lines"][idx])[:3]:
                add("BLOCK", f"{which} line pattern", f"starts with the same three words as {o['slug']}: {' '.join(toks(o['lines'][idx])[:3])!r}")
    ms = me["script"]
    if ms.get("hook_shape") and ms["hook_shape"] in [o["script"].get("hook_shape") for o in others[:3]]:
        add("BLOCK", "hook shape", f"{ms['hook_shape']!r} was used in one of the last three Shorts")
    if others and ms.get("engine") and (ms.get("engine"), ms.get("palette")) == (others[0]["script"].get("engine"), others[0]["script"].get("palette")):
        add("BLOCK", "look", f"same engine and palette as the previous Short ({others[0]['slug']})")
    if "--search" in a and ms.get("title"):
        try:
            import research
            mine_t = {w for w in toks(ms["title"]) if len(w) > 3}
            alike = [h for h in research.search(ms["title"], 20) if 0 < (h["duration"] or 0) <= 62 and mine_t and len(mine_t & set(toks(h["title"]))) / len(mine_t) >= 0.6]
            for h in alike:
                add("WARN", "look-alike title", f"{h['title'][:80]} ({h['channel']}, {h['view_count']:,} views)")
            if len(alike) >= 3:
                add("BLOCK", "crowded title", f"{len(alike)} Shorts already carry most of this title's words: tell it from another side")
        except Exception as e:  # noqa: BLE001
            add("WARN", "search", f"could not search YouTube: {str(e)[:120]}")
    out = here / "output"; out.mkdir(exist_ok=True)
    ok = not any(r["level"] == "BLOCK" for r in rows)
    (out / "UNIQUE.json").write_text(json.dumps({"pass": ok, "compared_with": [o["slug"] for o in others], "rows": rows}, indent=1))
    for r in rows:
        print(f"  {r['level']:<5} {r['check']:<20} {r['detail']}")
    print(f"{'PASS' if ok else 'BLOCK'}: compared with {len(others)} other Short(s)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

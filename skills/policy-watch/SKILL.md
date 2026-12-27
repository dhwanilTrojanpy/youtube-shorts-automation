---
name: policy-watch
description: "Keeps the channels inside YouTube's rules - checks the official monetization, inauthentic/reused content, AI disclosure, advertiser-friendly, community, copyright and Shorts pages for changes, reads official announcements and creator news, and runs the compliance gate on scripts. Use before every production run, weekly, or when the user asks about YouTube rules, demonetization or bans."
---

# Policy watch

1. `.venv/bin/python tools/policy_watch.py` -> `research/policy/policy_<date>.md` (changed rule pages with the new sentences, latest official blog / Creator Insider / YouTube Creators posts flagged when relevant).
2. Web search for this month's news (official first; then creator blogs, r/PartneredYoutube, r/NewTubers, X posts by YouTube staff such as @TeamYouTube and @YouTubeLiaison). Confirm anything important on an official page before acting.
3. Update `docs/rules/04_STORY_METHOD.md` "Policy notes" (dated, linked) and, if a rule changes what is allowed, update `tools/short_check.py` checks.
4. Before rendering, `tools/short_check.py projects/<slug>` must pass (make_video runs it too).
Core rules we follow: original narration and our own point of view in every video; varied formats and structure (no templates that look mass-produced); footage only as a supporting layer, short clips, credited; AI disclosure when realistic AI content is used; no AI faces of real people; no misleading titles or thumbnails; advertiser-friendly language; not made for kids; never reupload other creators' videos; one video, one channel.

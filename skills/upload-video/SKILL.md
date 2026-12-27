---
name: upload-video
description: "Uploads a finished video from projects/<slug>/output to YouTube with the visibility the owner chose for that video (private when he has not said) with title, description, tags, thumbnail and captions, using the official YouTube API. Use only when the user explicitly asks to upload or publish a specific video."
---

# Upload video

Publishing is outward-facing: only run when the user asked to upload this specific video in their own words.

Important limits (tell the user once): YouTube keeps videos uploaded through an un-audited Google Cloud API project PRIVATE, so after an API upload the user publishes it in Studio with one click (or applies for Google's free API audit). A Google OAuth app left in "Testing" mode needs a fresh sign-in about every 7 days. The default, always-working route is manual upload in YouTube Studio using `output/UPLOAD_*.txt`.

1. Check `secrets/client_secret.json` exists. If not, show the user the 4 one-time steps at the top of `tools/upload_youtube.py` (they save the file themselves; never ask them to paste secrets into chat). Until then, give them the manual route: YouTube Studio > Create > Upload, then copy from `output/UPLOAD_*.txt`.
2. Upload: `.venv/bin/python tools/upload_youtube.py projects/<slug>/output/UPLOAD_LONG_<slug>.json`. Add `--publish-at <ISO time>` only if the user gave a time (the schedule in config/channel.json is a suggestion).
3. The first run opens a browser for Google sign-in; the user approves it.
4. Report the links. Remind the user to set the end screen and check the "Altered or synthetic content" answer in Studio before making it public.

Your Channel (rulebook item 38, `docs/rules/09_DISTRIBUTION.md`):
- Before any upload: `.venv/bin/python tools/short_check.py projects/<slug>` has no FAIL, and every open legal fact in the story was searched again today.
- Ask which visibility he wants for this video. "Post it now" means the file he watched.
- Greenroom route (used for every post so far): `projects/<slug>/script.json` with `"channel"`, `output/UPLOAD_LONG_<slug>.json`, POST `/api/sync`, approve the video, move the post time a minute ahead. The thumbnail is a .jpg.
- After it is up: video language, English subtitles, end screen, the claims page, 4K processing, then the live page checked signed out. Then the languages step (rulebook item 39). No comment is posted unless he says so. No Shorts.
- Write `projects/<slug>/POSTED.md`.

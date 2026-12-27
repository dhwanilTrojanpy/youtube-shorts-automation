#!/usr/bin/env python3
"""Send the owner an email (and, on a Mac, a notification) when a long job finishes or needs a decision.

  .venv/bin/python tools/notify.py "<subject>" <body.md or text> [--attach file ...]
  .venv/bin/python tools/notify.py --test

Settings live in .env (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_APP_PASSWORD, NOTIFY_TO). If the password is missing
or sending fails, the message is still saved to research/runs/outbox/ (every message is, one file each).
Attachments over 20 MB are skipped (Gmail's limit is 25 MB); the email lists their paths instead.
"""
import datetime as dt, mimetypes, os, shutil, smtplib, subprocess, sys
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def env():
    vals = {}
    f = ROOT / ".env"
    for line in (f.read_text().splitlines() if f.exists() else []):
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1); vals[k.strip()] = v.strip()
    vals.update({k: v for k, v in os.environ.items() if k.startswith(("SMTP_", "NOTIFY_", "IMAP_", "APPROV", "REVIEW_"))})
    return vals


def send(subject, body, attach=()):
    e = env(); out = ROOT / "research/runs/outbox"; out.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S"); saved = None
    for n in range(1000):                       # never write over an earlier message, even one from the same second
        saved = out / (f"{stamp}.md" if n == 0 else f"{stamp}_{n}.md")
        try:
            with open(saved, "x") as fh:
                fh.write(f"# {subject}\n\n{body}")
            break
        except FileExistsError:
            continue
    if shutil.which("osascript"):               # Mac only. The subject is passed as an argument, never pasted into the script.
        try:
            subprocess.run(["osascript", "-e", "on run argv", "-e", 'display notification (item 1 of argv) with title "Channel automation"',
                            "-e", "end run", subject[:80]], timeout=10)
        except Exception:
            pass
    if not e.get("SMTP_APP_PASSWORD"):
        print("no SMTP_APP_PASSWORD in .env: saved to", saved); return False
    m = EmailMessage(); m["Subject"] = " ".join(subject.split()); m["X-Channel-Automation"] = "1"; m["From"] = e["SMTP_USER"]; m["To"] = e.get("NOTIFY_TO", e["SMTP_USER"])
    m.set_content(body)
    skipped = []
    for a in attach:
        p = Path(a)
        if not p.exists():
            continue
        if p.stat().st_size > 20 * 1024 * 1024:
            skipped.append(str(p)); continue
        ct = (mimetypes.guess_type(p.name)[0] or "application/octet-stream").split("/")
        m.add_attachment(p.read_bytes(), maintype=ct[0], subtype=ct[1], filename=p.name)
    if skipped: m.get_body().set_content(body + "\n\nToo big to attach (still on the machine that made them):\n" + "\n".join(skipped))
    for attempt in range(3):
        try:
            with smtplib.SMTP(e.get("SMTP_HOST", "smtp.gmail.com"), int(e.get("SMTP_PORT", 587)), timeout=30) as s:
                s.starttls(); s.login(e["SMTP_USER"], e["SMTP_APP_PASSWORD"]); s.send_message(m)
            print("email sent"); return True
        except Exception as ex:
            print("send failed:", type(ex).__name__, str(ex)[:120])
    return False


if __name__ == "__main__":
    if "--test" in sys.argv:
        ok = send("Channel automation: email test", "If you can read this, alerts and reports will reach you.")
        sys.exit(0 if ok else 1)
    a = sys.argv[1:]; att = a[a.index("--attach") + 1:] if "--attach" in a else []
    body = a[1]; body = Path(body).read_text() if Path(body).exists() else body
    sys.exit(0 if send(a[0], body, att) else 1)

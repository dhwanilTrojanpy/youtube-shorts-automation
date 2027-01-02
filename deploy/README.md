# Running on a server: schedule, email alerts, email approval

Everything in this folder is for running the workflow on an always-on Linux server with no screen. You hear from
it only by email, and you decide only by replying to email.

| File | What it does |
|---|---|
| `run_job.sh` | Wraps every scheduled job: one copy at a time, a log per day, a time limit, and an email with the last 80 log lines if the job fails |
| `approval.py` | Emails you when a finished Short is ready, and reads your reply (APPROVE / CHANGES / REJECT) |
| `run_agent.sh` | Starts one unattended Claude Code run with `AGENT_BRIEF.md` If Claude's usage limit stops a run, it waits 30 minutes and tries again, up to 3 times (`RETRY_WAIT_MIN`) |
| A daily commit, if you want one | Not in this repo: a small job of your own that, once a day, commits only a fixed list of generic files (learnings, rules, docs, tests, changelog, README), after the tests pass and a scan for private words finds nothing, and makes no commit when nothing changed. On a machine without GitHub access it commits locally, and a second machine with your own sign-in fetches, scans again and pushes fast-forward only |
| `AGENT_BRIEF.md` | What the unattended run does, and the points where it must email you and stop |
| `health_check.sh` | Daily: disk space, Claude sign-in still working, alerts that could not be sent |
| `crontab.example`, `install_cron.sh` | The schedule, and the command that installs it |

## What you get by email

| Subject starts with | When | What to do |
|---|---|---|
| `[ALERT] <job> failed` | A scheduled job exited with an error or ran past its time limit | Read the log lines in the email |
| `[ALERT] <project> is stuck at <step>` | A gate failed three times | Decide, or fix by hand |
| `[APPROVE? 1A2B3C4D] short: <title>` | A file is ready for you | Reply; first word APPROVE, CHANGES or REJECT |
| `[DECISION] ...` | A choice the rulebook gives to you (for example a sensitive topic) | Replies to this one are not read by the server yet: answer through Claude or on the server |
| `Recorded: ...` | Your answer was understood | Nothing |
| `Reminder: ...` | An approval has waited 24, 48 or 72 hours | Reply to it |

Nothing is uploaded without an `approved` record for that exact file. If the file changes after you approve, you are asked again.

## One-time setup

1. **A mailbox for the server to send from and read.** A Gmail account with 2-Step Verification on, then an
   app password (myaccount.google.com/apppasswords). Best is a separate mailbox for the channel, with your own
   address as the receiver. Put these in `.env` on the server yourself, never in a chat:

   ```
   SMTP_USER=the-sending-mailbox@gmail.com
   SMTP_APP_PASSWORD=xxxxxxxxxxxxxxxx
   NOTIFY_TO=where-you-read-mail@example.com
   APPROVERS=where-you-read-mail@example.com
   ```

   Test: `.venv/bin/python tools/notify.py --test`

2. **Server clock:** `sudo timedatectl set-timezone <Your/Timezone> && sudo systemctl restart cron`

3. **Optional, full-quality review links.** Without this you get a small preview attached (up to about 17 MB,
   480p or 360p). With it, the email also carries a private link to the full file that works for 7 days.

   ```bash
   P=$(gcloud config get-value project)
   SA=$(gcloud iam service-accounts list --filter="email~compute@developer" --format="value(email)")
   gcloud storage buckets create gs://$P-review --location=us-central1 --uniform-bucket-level-access
   gcloud storage buckets update gs://$P-review --lifecycle-file=<(echo '{"rule":[{"action":{"type":"Delete"},"condition":{"age":14}}]}')
   gcloud storage buckets add-iam-policy-binding gs://$P-review --member=serviceAccount:$SA --role=roles/storage.objectAdmin
   gcloud iam service-accounts add-iam-policy-binding $SA --member=serviceAccount:$SA --role=roles/iam.serviceAccountTokenCreator
   ```

   The server must have been created with `--scopes=cloud-platform`. Then in `.env`: `REVIEW_BUCKET=<P>-review` and
   `REVIEW_SIGNER=<SA>`. This link step has not been tested on a real server yet.

4. **Install the schedule:** `deploy/install_cron.sh` (remove with `--remove`).

## See it all in Google Calendar (optional)

`tools/calendar_sync.py` writes to one calendar: the coming 7 days of planned runs, every run as RUNNING and then
PASSED (green) or FAILED (red, with the last log lines), WAITING FOR YOU when something needs your decision, and
POSTED or SCHEDULED entries. It works with or without the email settings. A calendar cannot take your
answer, so APPROVE is still given by email reply or in person.

1. In Google Calendar, make a new calendar for this (not your personal one: planned entries are deleted and rewritten).
2. In Google Cloud Console, enable the **Google Calendar API**, create a **service account**, and download a JSON key for it.
3. In the calendar's settings, "Share with specific people": add the service account's address with **Make changes to events**.
4. Copy the key to the server as `secrets/calendar_key.json` (`chmod 600`), and put the calendar's ID (settings, "Integrate
   calendar") in `.env` as `CALENDAR_ID=`.
   **No key file (Google Cloud servers, and the only way where key creation is switched off):** skip the download and
   step 4's key. Enable the **IAM Service Account Credentials API**, open the service account's "Principals with
   access" tab, and grant the server's own service account (`<number>-compute@developer.gserviceaccount.com`) the role
   **Service Account Token Creator**. Then put `CALENDAR_SERVICE_ACCOUNT=<the service account's address>` in `.env`.
5. Test: `.venv/bin/python tools/calendar_sync.py test`, then `.venv/bin/python tools/calendar_sync.py plan`.

`.venv/bin/python tools/calendar_sync.py show` prints the planned runs without touching the calendar. Times come from
the server clock. The keyless route was tested on a Google Cloud server against a real calendar.

## Try it by hand

```bash
deploy/run_job.sh demo -- bash -c 'echo hello; exit 3'      # should email "[ALERT] demo failed"
.venv/bin/python deploy/approval.py request projects/<slug> --kind short
.venv/bin/python deploy/approval.py poll                    # after you reply
.venv/bin/python deploy/approval.py status
```

## Limits to know

- **Uploads through YouTube's API stay private** until Google has audited the API project. After APPROVE the run
  uploads the file as private and emails you the Studio link; you press Publish there. The manual route always works.
- **The YouTube sign-in** for the upload tool is made once on a computer with a browser and copied to `secrets/`
  on the server. A Google OAuth app left in "Testing" needs a new sign-in about every 7 days.
- **Unattended runs skip permission prompts** (`--dangerously-skip-permissions` in `run_agent.sh`), because nobody
  is there to answer them. Use a server that holds nothing but this project.
- **Email approval is as safe as your mailbox.** A reply counts only from an address in `APPROVERS`, with the
  one-time code in the subject, and only when the mail provider's own check says the sender is real (DMARC, or
  SPF and DKIM together). If your mail provider does not write that check into the message, set
  `APPROVAL_REQUIRE_AUTH=0` in `.env`; the sender's address is then easier to fake, so use a mailbox nobody else knows.

## Your own timetable

Copy `deploy/crontab.example` to `deploy/crontab.local` and change the times and jobs; `deploy/install_cron.sh` installs the local file when it exists. Git ignores it, and `deploy/*.local.md` too, which is the place for your own standing instructions to the scheduled runs (`deploy/run_agent.sh "read deploy/WEEK_PLAN.local.md, job <name>"`). The comment line above each job becomes its description in the calendar. Set the server clock to your own time zone first: `sudo timedatectl set-timezone <Area/City>` and `sudo systemctl restart cron`.

## The posting queue and the YouTube sign-in

`tools/short_queue.py` holds one finished Short per day in `queue/<date>/`. It never uploads a day twice.

**Going public by itself.** Once the owner's yes is on record, `short_queue.py schedule` (cron, every half hour)
uploads the Short ahead of its day: private, with YouTube's own publish time set to the posting hour in the posting
time zone (`config/shorts.json`, `posting`: `hour`, `tz`, `schedule_ahead`). YouTube makes it public at that moment;
the server does not have to be awake for it. `short_queue.py confirm` (cron, a quarter past the hour) reads the video
back: public is written as POSTED, anything else as one FAILED entry with YouTube's own answer. `short_queue.py
publish` at the posting hour is the fallback for a yes that came too late for the timer. The calendar asks the owner
for his yes and nothing else; an entry about pressing Public appears only when the automatic route failed.
What a program cannot set: the "Related video" of a Short (Studio only).

**YouTube sign-in (once, by the channel owner).** In Google Cloud Console: enable "YouTube Data API v3" and "YouTube
Analytics API", set up the OAuth consent screen (External, yourself as test user), create an OAuth client ID of type
"Desktop app", download its JSON and copy it to the server as `secrets/client_secret.json`. Then, in a VS Code
terminal connected to the server (it forwards the sign-in port to your browser):
`.venv/bin/python tools/upload_youtube.py --auth-only --channel <your channel key>`.
Uploads from a project that has not passed YouTube's API audit stay private: the calendar then says
"FAILED: uploaded but not public" (only for an upload made without a publish time; an upload timed ahead is published by YouTube itself). Audit form: https://support.google.com/youtube/contact/yt_api_form

## Up to date before every run, and lessons after it

- `deploy/pull_first.sh` runs at the start of every job that `run_job.sh` starts. It fetches this repo from GitHub
  and fast-forwards to it, but only when no other job is running here, only after the new code has compiled and
  passed the tests in a scratch copy, and never over local work. If GitHub cannot be reached, or the new code fails
  its check, the job runs on the last good local version. One line per run goes to `logs/cron/pull_first.log`.
- `docs/LEARNINGS.md` is read by the agent at the start of each run and added to at the end, when there is a real
  lesson (`deploy/AGENT_BRIEF.md`, "The lessons file").
- `deploy/after_job.local` is your own optional script (git ignores it). `run_job.sh` runs it after each job with the
  job's name and exit code. Use it, for example, to commit the day's new lessons.

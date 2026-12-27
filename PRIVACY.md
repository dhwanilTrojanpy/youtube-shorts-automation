# Privacy

This project is a set of scripts you run on your own computer or server. It has no website, no accounts and no
server of ours. Nobody but you receives your data.

## What the tools touch when you sign in with Google

If you set up the optional YouTube sign-in (`tools/upload_youtube.py`), the tools use **YouTube API Services** with
your own Google Cloud project and your own channel to:

- upload the videos you made, with their title, description, tags, captions and cover;
- read your own channel's videos and statistics (YouTube Data API);
- read your own channel's analytics, such as views, watch time and average percentage viewed (YouTube Analytics API).

If you set up the optional calendar (`tools/calendar_sync.py`), the tools write events about their own runs into the
one Google Calendar you name.

## Where it is kept

- Your sign-in token is stored only on your machine, in `secrets/`, which git ignores. It is never sent anywhere
  except to Google, to make the calls above.
- Statistics read from YouTube are stored only on your machine, in `data/` and `research/`, which git ignores.
  Delete those folders to remove them. Stored YouTube statistics are refreshed or dropped within 30 days.
- Nothing is shared with, sold to or sent to any third party. There are no ads, cookies or trackers.

## Taking access away

Delete `secrets/` on your machine, and remove the app's access at https://myaccount.google.com/permissions.

## Terms that also apply

By using the YouTube features you agree to the YouTube Terms of Service (https://www.youtube.com/t/terms). Google's
Privacy Policy is at https://policies.google.com/privacy.

## Contact

Open an issue on this repository.

# Marginalia — a local video study desk

Watch a YouTube video, mark up its transcript like a document, drop text notes
and voice memos at any moment, and pick up exactly where you left off. Everything
is stored locally on your machine.

## What it does

- **Auto-transcript** — paste a YouTube URL; a small Python backend pulls the
  captions with timestamps.
- **Highlight** — drag-select transcript text → **Highlight** (amber). Highlights
  live on the transcript and re-render on reload.
- **Notes** — select text → **Add note**, type an idea / action item / lead. The
  note is anchored to that highlight and to the video time you were at.
- **Voice memos** — hit **Record a thought** (or **Voice memo** from a selection).
  The video pauses while you talk; the clip is timestamped and saved.
- **Captures panel** — every highlight, note, and voice memo, sorted by time, each
  with a clickable timestamp that jumps the video. This is your "act on it" surface.
- **Resume** — your playback position is saved continuously; reopen and it seeks
  back. The last video reopens automatically.
- **Export** — one click to Markdown, with deep-links like `youtu.be/ID?t=754`.

## Run it

Requires Python 3.9+.

```bash
cd video-annotator
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** in Chrome, Edge, or Safari. Paste a link, press **Load**.

> Use `localhost` (not a LAN IP). Browsers only grant microphone access on
> `localhost` or HTTPS, so voice memos depend on it.

## Put it on your phone (free, ~25 min, one time)

Running it on your computer only works on that computer. To use it on your phone,
it needs a real web address. Free path, no terminal:

1. **GitHub** — make a free account at github.com. Click **New** to create a
   repository, name it `marginalia`, keep it **Public**, click **Create**. On the
   new page, click **uploading an existing file**, drag in all five files from this
   folder (`app.py`, `index.html`, `requirements.txt`, `render.yaml`, `README.md`),
   then **Commit changes**.
2. **Render** — make a free account at render.com (choose **Sign in with GitHub**).
   Click **New → Blueprint**, pick your `marginalia` repo, click **Apply**. Render
   reads `render.yaml` and sets everything up. Wait for the build to finish (a few
   minutes) — you'll get a link like `https://marginalia-xxxx.onrender.com`.
3. **Phone** — open that link in your phone's browser, paste a YouTube URL, and
   **allow microphone access** when asked. Bookmark the link; that's your app.

Notes: the free tier sleeps after 15 minutes idle, so the first load after a break
takes ~60 seconds — normal. Voice memos work because the link is `https`.

## Where your data lives

- Highlights, notes, playback position → browser **localStorage**, keyed per video.
- Voice recordings → browser **IndexedDB** (`marginalia` database).

It's all on this browser, this machine. Clearing site data wipes it. No account, no server storage.

## Troubleshooting the transcript

Transcript fetching is the one fragile part — `youtube-transcript-api` reads
YouTube's caption endpoints, and YouTube changes those without notice.

- **"Transcript fetch failed"** on every video → the library likely needs an
  update for a YouTube change. Try: `pip install -U youtube-transcript-api`.
  Note newer (1.x) releases changed the API; if you upgrade past 0.6.x and the
  server errors on import, the call sites in `app.py` (`list_transcripts`) may
  need to move to the new instance-based `.fetch()` interface.
- **"captions turned off"** → that specific video has no captions. Nothing to pull.
- Region/age-restricted videos may refuse transcripts.

## Scope / honest limits

This is a clean, working starting point, not a product:

- Highlights are within a single transcript line (cross-line selections are
  ignored). Good enough for marking phrases; not paragraph-spanning.
- No cloud sync, no multi-device. Local only.
- Voice clips aren't transcribed. If you want that, pipe the blob to a speech-to-text
  API on save — the save hook is in `startRecording`'s `onstop`.
- One backend, one page, no build step — deliberately, so it just runs.

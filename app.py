"""
Video Annotator — backend.

A tiny Flask server with one job: take a YouTube URL, return its transcript
as timestamped segments, and serve the single-page frontend that does the
highlighting, voice notes, and resume.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://localhost:5000 in Chrome, Edge, or Safari.
"""

import re
from urllib.parse import urlparse, parse_qs

from flask import Flask, jsonify, request, send_from_directory

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
    CouldNotRetrieveTranscript,
)

app = Flask(__name__, static_folder=None)


def extract_video_id(url_or_id: str):
    """Pull an 11-char video id out of any common YouTube URL shape (or a bare id)."""
    s = (url_or_id or "").strip()

    # Already looks like a bare id.
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s

    try:
        u = urlparse(s)
    except Exception:
        return None

    host = (u.netloc or "").lower()

    if "youtu.be" in host:
        seg = u.path.lstrip("/").split("/")[0]
        return seg or None

    if "youtube.com" in host or "youtube-nocookie.com" in host:
        # /watch?v=ID
        v = parse_qs(u.query).get("v", [None])[0]
        if v:
            return v
        # /shorts/ID, /embed/ID, /live/ID, /v/ID
        parts = [p for p in u.path.split("/") if p]
        if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            return parts[1]

    # Last resort: find an 11-char token in the string.
    m = re.search(r"([A-Za-z0-9_-]{11})", s)
    return m.group(1) if m else None


def fetch_segments(video_id: str):
    """
    Return a list of {start, dur, text}. Prefer a real English track, then any
    English (including auto-generated), then the first transcript that exists,
    translating to English when possible.
    """
    tl = YouTubeTranscriptApi.list_transcripts(video_id)

    english = ["en", "en-US", "en-GB"]
    transcript = None

    # Manually created English first — usually the cleanest.
    try:
        transcript = tl.find_manually_created_transcript(english)
    except Exception:
        pass

    # Any English (auto-generated counts).
    if transcript is None:
        try:
            transcript = tl.find_transcript(english)
        except Exception:
            pass

    # Anything at all; translate to English if the track allows it.
    if transcript is None:
        for t in tl:
            transcript = t
            if t.is_translatable:
                try:
                    transcript = t.translate("en")
                except Exception:
                    transcript = t
            break

    if transcript is None:
        raise NoTranscriptFound(video_id, english, [])

    raw = transcript.fetch()
    out = []
    for seg in raw:
        # 0.6.x yields dicts; be tolerant of object-style entries too.
        if isinstance(seg, dict):
            text, start, dur = seg.get("text", ""), seg.get("start", 0.0), seg.get("duration", 0.0)
        else:
            text, start, dur = getattr(seg, "text", ""), getattr(seg, "start", 0.0), getattr(seg, "duration", 0.0)
        text = (text or "").replace("\n", " ").strip()
        if text:
            out.append({"start": float(start), "dur": float(dur), "text": text})
    return out, transcript.language_code


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/api/transcript")
def api_transcript():
    raw = request.args.get("url", "")
    video_id = extract_video_id(raw)
    if not video_id:
        return jsonify(error="That doesn't look like a YouTube link. Paste a full video URL."), 400

    try:
        segments, lang = fetch_segments(video_id)
    except TranscriptsDisabled:
        return jsonify(error="This video has captions turned off, so there's no transcript to pull."), 404
    except (NoTranscriptFound, VideoUnavailable):
        return jsonify(error="No transcript is available for this video."), 404
    except CouldNotRetrieveTranscript as e:
        return jsonify(error=f"Couldn't retrieve the transcript: {e}"), 502
    except Exception as e:
        # Most often this is YouTube changing its internals — see README.
        return jsonify(error=f"Transcript fetch failed ({type(e).__name__}). See README troubleshooting."), 502

    if not segments:
        return jsonify(error="The transcript came back empty."), 404

    return jsonify(videoId=video_id, language=lang, segments=segments)


if __name__ == "__main__":
    # localhost is a secure context, so microphone access works without HTTPS.
    app.run(host="127.0.0.1", port=5000, debug=False)

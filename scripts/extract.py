#!/usr/bin/env python3
"""derin-ads-hook-generator — video extractor.

Downloads a video (yt-dlp), extracts auto-scaled frames (ffmpeg), and surfaces a
transcript (native captions first, optional Whisper fallback). Prints a markdown
report to stdout listing frame paths + transcript. The agent then Reads each
frame to "see" the video and combines it with the transcript to write ad copy.

Self-contained: only depends on yt-dlp + ffmpeg/ffprobe on PATH (and, optionally,
a Whisper API key for audio transcription).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import uuid
from pathlib import Path

MAX_FPS = 2.0
SUB_EXTS = {".vtt", ".srt", ".ass", ".json", ".json3", ".srv1", ".srv2", ".srv3"}
VIDEO_EXTS = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".flv"}


def log(msg: str) -> None:
    print(f"[derin-ads] {msg}", file=sys.stderr)


def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


# ---------------------------------------------------------------- download ----
def download(url: str, work: Path) -> Path:
    """Download video + try to grab native subtitles. Return path to video file."""
    out_tmpl = str(work / "video.%(ext)s")
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "--no-update",
        "--merge-output-format", "mp4",
        "--write-subs", "--write-auto-subs",
        "--sub-langs", "all",
        "--convert-subs", "vtt",
        "-o", out_tmpl,
        url,
    ]
    log("downloading via yt-dlp…")
    proc = subprocess.run(cmd, text=True)
    if proc.returncode != 0:
        log("yt-dlp failed (login wall / private / region lock?). "
            "Download the video manually and pass the local file path instead.")
        sys.exit(2)
    return find_video(work)


def find_video(work: Path) -> Path:
    cands = [p for p in work.iterdir() if p.suffix.lower() in VIDEO_EXTS]
    if not cands:
        log("no video file found after download")
        sys.exit(2)
    # prefer the merged video.mp4 if present
    for p in cands:
        if p.stem == "video":
            return p
    return cands[0]


# ------------------------------------------------------------------ frames ----
def ffprobe_duration(video: Path) -> float:
    proc = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(video),
    ])
    try:
        return float(proc.stdout.strip())
    except (ValueError, AttributeError):
        return 0.0


def fmt_time(seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def extract_frames(video: Path, work: Path, max_frames: int, width: int,
                   fps_override: float | None) -> tuple[list[Path], float, float]:
    frames_dir = work / "frames"
    frames_dir.mkdir(exist_ok=True)
    dur = ffprobe_duration(video)
    if fps_override:
        fps = min(fps_override, MAX_FPS)
    elif dur > 0:
        fps = min(MAX_FPS, max(0.05, max_frames / dur))
    else:
        fps = 1.0
    log(f"extracting up to {max_frames} frames at {fps:.3f} fps over {dur:.1f}s…")
    run([
        "ffmpeg", "-y", "-i", str(video),
        "-vf", f"fps={fps},scale={width}:-2",
        "-frames:v", str(max_frames),
        "-q:v", "3",
        str(frames_dir / "frame_%04d.jpg"),
    ])
    frames = sorted(frames_dir.glob("frame_*.jpg"))
    return frames, fps, dur


# -------------------------------------------------------------- transcript ----
def parse_vtt(path: Path) -> str:
    """Very small VTT/SRT → plain timestamped text."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    out: list[str] = []
    last = ""
    cur_ts = ""
    for ln in lines:
        ln = ln.strip()
        if not ln or ln == "WEBVTT" or ln.isdigit():
            continue
        m = re.match(r"(\d{1,2}:\d{2}:\d{2})[.,]\d+\s*-->", ln)
        if m:
            cur_ts = m.group(1)
            continue
        if "-->" in ln:
            continue
        clean = re.sub(r"<[^>]+>", "", ln).strip()
        if clean and clean != last:
            prefix = f"[{cur_ts}] " if cur_ts else ""
            out.append(prefix + clean)
            last = clean
    return "\n".join(out)


def find_subtitle(work: Path) -> Path | None:
    subs = [p for p in work.iterdir()
            if p.suffix.lower() in {".vtt", ".srt"} and p.stem.startswith("video")]
    if not subs:
        return None
    # prefer manual over auto (auto usually has language tags only); just take first
    return sorted(subs)[0]


def whisper_key() -> tuple[str | None, str | None]:
    """Return (backend, key). Prefers Groq. Reads env + ~/.config/derin-ads/.env."""
    env_file = Path.home() / ".config" / "derin-ads" / ".env"
    vals: dict[str, str] = {}
    if env_file.exists():
        for ln in env_file.read_text(errors="ignore").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    groq = os.environ.get("GROQ_API_KEY") or vals.get("GROQ_API_KEY")
    openai = os.environ.get("OPENAI_API_KEY") or vals.get("OPENAI_API_KEY")
    if groq:
        return "groq", groq
    if openai:
        return "openai", openai
    return None, None


def whisper_transcribe(video: Path, work: Path, backend: str, key: str) -> str:
    audio = work / "audio.m4a"
    run(["ffmpeg", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
         "-b:a", "64k", str(audio)])
    if not audio.exists():
        return ""
    if backend == "groq":
        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        model = "whisper-large-v3"
    else:
        url = "https://api.openai.com/v1/audio/transcriptions"
        model = "whisper-1"
    boundary = uuid.uuid4().hex
    data = audio.read_bytes()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\n{model}\r\n",
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"response_format\"\r\n\r\ntext\r\n",
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"audio.m4a\"\r\n"
        f"Content-Type: audio/m4a\r\n\r\n",
    ]
    body = b"".join(p.encode() for p in parts) + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Authorization", f"Bearer {key}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    try:
        log(f"transcribing audio via Whisper ({backend})…")
        with urllib.request.urlopen(req, timeout=300) as resp:
            return resp.read().decode("utf-8", errors="ignore").strip()
    except Exception as e:  # noqa: BLE001
        log(f"whisper request failed: {e}")
        return ""


def get_transcript(video: Path, work: Path, no_whisper: bool,
                   force_backend: str | None) -> tuple[str, str]:
    sub = find_subtitle(work)
    if sub:
        txt = parse_vtt(sub)
        if txt.strip():
            return txt, "captions"
    if no_whisper:
        return "", "none (frames-only)"
    backend, key = (force_backend, None)
    if force_backend:
        _, key = whisper_key()
    else:
        backend, key = whisper_key()
    if backend and key:
        txt = whisper_transcribe(video, work, backend, key)
        if txt.strip():
            return txt, f"whisper ({backend})"
    return "", "none (frames-only)"


# -------------------------------------------------------------------- main ----
def main() -> int:
    ap = argparse.ArgumentParser(prog="extract",
                                 description="Download a video, extract frames, surface transcript.")
    ap.add_argument("source", help="Video URL or local file path")
    ap.add_argument("--max-frames", type=int, default=14)
    ap.add_argument("--resolution", type=int, default=512)
    ap.add_argument("--fps", type=float, default=None)
    ap.add_argument("--out-dir", type=str, default=None)
    ap.add_argument("--no-whisper", action="store_true")
    ap.add_argument("--whisper", choices=["groq", "openai"], default=None)
    args = ap.parse_args()

    max_frames = min(max(args.max_frames, 1), 60)
    work = Path(args.out_dir).expanduser().resolve() if args.out_dir \
        else Path(tempfile.mkdtemp(prefix="derin-ads-"))
    work.mkdir(parents=True, exist_ok=True)
    log(f"working dir: {work}")

    if is_url(args.source):
        video = download(args.source, work)
    else:
        video = Path(args.source).expanduser().resolve()
        if not video.exists():
            log(f"local file not found: {video}")
            return 2

    frames, fps, dur = extract_frames(video, work, max_frames, args.resolution, args.fps)
    transcript, source = get_transcript(video, work, args.no_whisper, args.whisper)

    # ---- markdown report ----
    print("# derin-ads: video report\n")
    print(f"- **Source:** {args.source}")
    print(f"- **Duration:** {fmt_time(dur)} ({dur:.1f}s)")
    print(f"- **Frames:** {len(frames)} @ {fps:.3f} fps")
    print(f"- **Transcript source:** {source}\n")

    print("## Frames\n")
    print("**Read each frame path below with the Read tool to view the image.**\n")
    for i, fr in enumerate(frames):
        ts = fmt_time((i / fps) if fps else 0)
        print(f"- `{fr}` (t={ts})")

    print("\n## Transcript\n")
    if transcript.strip():
        print("```")
        print(transcript)
        print("```")
    else:
        print("_No transcript available — reconstruct from on-screen text in the frames. "
              "For full audio transcription, set a Whisper key (see README) and re-run._")

    print(f"\n---\n_Work dir: `{work}` — delete when done._")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

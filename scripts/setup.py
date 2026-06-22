#!/usr/bin/env python3
"""derin-ads-hook-generator — setup preflight & installer.

`--check`  : exit 0 if yt-dlp + ffmpeg + ffprobe are present (silent on success),
             exit 2 if any binary is missing. (Whisper key is optional, never blocks.)
no args    : try to install missing binaries (Homebrew on macOS) and scaffold the
             optional Whisper .env at ~/.config/derin-ads/.env.
`--json`   : machine-readable status.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

BINARIES = ["yt-dlp", "ffmpeg", "ffprobe"]
ENV_FILE = Path.home() / ".config" / "derin-ads" / ".env"
ENV_TEMPLATE = (
    "# Optional Whisper API key for audio transcription (only used when a video\n"
    "# has no on-screen/native captions). Groq is preferred (cheaper, faster).\n"
    "# Get a Groq key:   https://console.groq.com/keys\n"
    "# Get an OpenAI key: https://platform.openai.com/api-keys\n"
    "# GROQ_API_KEY=\n"
    "# OPENAI_API_KEY=\n"
)


def missing_binaries() -> list[str]:
    return [b for b in BINARIES if shutil.which(b) is None]


def has_whisper_key() -> bool:
    if os.environ.get("GROQ_API_KEY") or os.environ.get("OPENAI_API_KEY"):
        return True
    if ENV_FILE.exists():
        for ln in ENV_FILE.read_text(errors="ignore").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and ("GROQ_API_KEY=" in ln or "OPENAI_API_KEY=" in ln):
                if ln.split("=", 1)[1].strip():
                    return True
    return False


def install() -> None:
    miss = missing_binaries()
    if not miss:
        print("[derin-ads] all binaries present.")
    elif sys.platform == "darwin" and shutil.which("brew"):
        pkgs = ["yt-dlp" if m == "yt-dlp" else "ffmpeg" for m in miss]
        for pkg in sorted(set(pkgs)):
            print(f"[derin-ads] brew install {pkg}…")
            subprocess.run(["brew", "install", pkg])
    else:
        print("[derin-ads] Please install the missing tools manually:")
        if "yt-dlp" in miss:
            print("  - yt-dlp:  pipx install yt-dlp   (or)  pip install -U yt-dlp")
        if "ffmpeg" in miss or "ffprobe" in miss:
            print("  - ffmpeg:  https://ffmpeg.org/download.html  (provides ffprobe too)")

    if not ENV_FILE.exists():
        ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
        ENV_FILE.write_text(ENV_TEMPLATE)
        os.chmod(ENV_FILE, 0o600)
        print(f"[derin-ads] scaffolded optional Whisper config at {ENV_FILE}")


def main() -> int:
    args = sys.argv[1:]
    miss = missing_binaries()

    if "--json" in args:
        print(json.dumps({
            "status": "ready" if not miss else "needs_install",
            "missing_binaries": miss,
            "has_whisper_key": has_whisper_key(),
            "platform": sys.platform,
        }))
        return 0 if not miss else 2

    if "--check" in args:
        if miss:
            print(f"[derin-ads] setup incomplete — missing: {', '.join(miss)}. "
                  f"Run: python3 {Path(__file__).resolve()}", file=sys.stderr)
            return 2
        return 0

    install()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

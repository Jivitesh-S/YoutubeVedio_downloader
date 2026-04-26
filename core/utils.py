from __future__ import annotations

import re
import shutil
from pathlib import Path


YOUTUBE_URL_PATTERN = re.compile(
    r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.+$",
    re.IGNORECASE,
)


def is_valid_youtube_url(url: str) -> bool:
    return bool(YOUTUBE_URL_PATTERN.match(url.strip()))


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "youtube_download"


def ensure_directory(path: str | Path) -> Path:
    directory = Path(path).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

try:
    from pytubefix import YouTube
    from pytubefix.exceptions import PytubeFixError
except ImportError:
    from pytube import YouTube
    from pytube.exceptions import PytubeError as PytubeFixError

from core.utils import ensure_directory, ffmpeg_available, sanitize_filename


ProgressCallback = Callable[[float, str], None]


@dataclass(frozen=True)
class StreamOption:
    label: str
    itag: int
    download_type: str
    resolution: str
    mime_type: str
    progressive: bool


@dataclass(frozen=True)
class VideoInfo:
    title: str
    author: str
    length_seconds: int
    thumbnail_url: str
    streams: list[StreamOption]


class YouTubeDownloader:
    def __init__(self) -> None:
        self._progress_callback: ProgressCallback | None = None
        self._active_stream_size = 1

    def fetch_video_info(self, url: str) -> VideoInfo:
        try:
            youtube = YouTube(url)
            streams = self._build_stream_options(youtube)
            if not streams:
                raise ValueError("No downloadable streams were found for this video.")

            return VideoInfo(
                title=youtube.title,
                author=youtube.author,
                length_seconds=youtube.length,
                thumbnail_url=youtube.thumbnail_url,
                streams=streams,
            )
        except PytubeFixError as exc:
            raise RuntimeError(f"Could not read video details: {exc}") from exc

    def download(
        self,
        url: str,
        option: StreamOption,
        output_dir: str | Path,
        progress_callback: ProgressCallback | None = None,
    ) -> Path:
        self._progress_callback = progress_callback
        directory = ensure_directory(output_dir)

        try:
            youtube = YouTube(url, on_progress_callback=self._on_progress)
            stream = youtube.streams.get_by_itag(option.itag)
            if stream is None:
                raise RuntimeError("The selected stream is no longer available.")

            safe_title = sanitize_filename(youtube.title)

            if option.download_type == "audio":
                return self._download_audio(stream, directory, safe_title)

            if stream.is_progressive:
                self._active_stream_size = stream.filesize or 1
                downloaded = Path(stream.download(output_path=str(directory), filename=f"{safe_title}.mp4"))
                self._emit_progress(100, "Download complete.")
                return downloaded

            return self._download_adaptive_video(youtube, stream, directory, safe_title)
        except PytubeFixError as exc:
            raise RuntimeError(f"Download failed: {exc}") from exc
        finally:
            self._progress_callback = None
            self._active_stream_size = 1

    def _build_stream_options(self, youtube: YouTube) -> list[StreamOption]:
        options: list[StreamOption] = []

        progressive_streams = (
            youtube.streams.filter(type="video", progressive=True, file_extension="mp4")
            .order_by("resolution")
            .desc()
        )
        adaptive_streams = (
            youtube.streams.filter(type="video", adaptive=True, only_video=True, file_extension="mp4")
            .order_by("resolution")
            .desc()
        )
        audio_streams = youtube.streams.filter(only_audio=True).order_by("abr").desc()

        seen_video_resolutions: set[str] = set()
        for stream in list(progressive_streams) + list(adaptive_streams):
            resolution = stream.resolution or "Unknown"
            if resolution in seen_video_resolutions:
                continue
            seen_video_resolutions.add(resolution)
            tag = "Video"
            if not stream.is_progressive:
                tag = "Video + best audio"
            options.append(
                StreamOption(
                    label=f"{tag} - {resolution} - {stream.mime_type}",
                    itag=stream.itag,
                    download_type="video",
                    resolution=resolution,
                    mime_type=stream.mime_type or "video/mp4",
                    progressive=stream.is_progressive,
                )
            )

        for stream in audio_streams[:3]:
            bitrate = stream.abr or "Audio"
            options.append(
                StreamOption(
                    label=f"Audio only - {bitrate} - {stream.mime_type}",
                    itag=stream.itag,
                    download_type="audio",
                    resolution=bitrate,
                    mime_type=stream.mime_type or "audio/mp4",
                    progressive=False,
                )
            )

        return options

    def _download_audio(self, stream, directory: Path, safe_title: str) -> Path:
        extension = stream.subtype or "mp4"
        self._active_stream_size = stream.filesize or 1
        downloaded = Path(stream.download(output_path=str(directory), filename=f"{safe_title}.{extension}"))
        self._emit_progress(100, "Audio download complete.")
        return downloaded

    def _download_adaptive_video(self, youtube: YouTube, video_stream, directory: Path, safe_title: str) -> Path:
        audio_stream = youtube.streams.filter(only_audio=True).order_by("abr").desc().first()
        if audio_stream is None:
            raise RuntimeError("No matching audio stream was found for this video.")

        if not ffmpeg_available():
            raise RuntimeError(
                "This resolution needs ffmpeg to merge video and audio. "
                "Install ffmpeg or choose a progressive video option."
            )

        temp_dir = ensure_directory(directory / f".{safe_title}_parts")
        video_path = temp_dir / "video.mp4"
        audio_path = temp_dir / "audio.mp4"
        final_path = directory / f"{safe_title}.mp4"

        self._active_stream_size = (video_stream.filesize or 1) + (audio_stream.filesize or 1)
        self._emit_progress(0, "Downloading video stream...")
        video_stream.download(output_path=str(temp_dir), filename=video_path.name)

        self._emit_progress(50, "Downloading audio stream...")
        audio_stream.download(output_path=str(temp_dir), filename=audio_path.name)

        self._emit_progress(95, "Merging video and audio...")
        self._merge_with_ffmpeg(video_path, audio_path, final_path)

        video_path.unlink(missing_ok=True)
        audio_path.unlink(missing_ok=True)
        temp_dir.rmdir()

        self._emit_progress(100, "Download complete.")
        return final_path

    def _merge_with_ffmpeg(self, video_path: Path, audio_path: Path, final_path: Path) -> None:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
            "-c",
            "copy",
            str(final_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "ffmpeg could not merge the downloaded streams.")

    def _on_progress(self, stream, chunk: bytes, bytes_remaining: int) -> None:
        total_size = stream.filesize or self._active_stream_size or 1
        bytes_downloaded = total_size - bytes_remaining
        percent = max(0, min(100, (bytes_downloaded / total_size) * 100))
        self._emit_progress(percent, f"Downloading... {percent:.1f}%")

    def _emit_progress(self, percent: float, message: str) -> None:
        if self._progress_callback:
            self._progress_callback(percent, message)

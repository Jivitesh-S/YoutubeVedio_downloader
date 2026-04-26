from __future__ import annotations

import threading
from io import BytesIO
from pathlib import Path
from tkinter import filedialog
from urllib.request import urlopen

import customtkinter as ctk
from PIL import Image

from core.downloader import StreamOption, VideoInfo, YouTubeDownloader
from core.utils import is_valid_youtube_url
from ui.components import PrimaryButton, SectionFrame, StatusLabel
from ui.styles import APP_MIN_SIZE, APP_SIZE, APP_TITLE, COLORS, FONTS, configure_theme


class YouTubeDownloaderApp(ctk.CTk):
    def __init__(self) -> None:
        configure_theme()
        super().__init__()

        self.title(APP_TITLE)
        self.geometry(APP_SIZE)
        self.minsize(*APP_MIN_SIZE)
        self.configure(fg_color=COLORS["background"])
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.downloader = YouTubeDownloader()
        self.video_info: VideoInfo | None = None
        self.stream_by_label: dict[str, StreamOption] = {}
        self.thumbnail_image: ctk.CTkImage | None = None
        self.is_busy = False
        self.is_closing = False

        self._build_layout()

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew", padx=32, pady=28)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 22))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=APP_TITLE,
            text_color=COLORS["text"],
            font=FONTS["title"],
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Fetch video details, choose quality, and save video or audio locally.",
            text_color=COLORS["muted"],
            font=FONTS["subtitle"],
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        url_section = SectionFrame(container)
        url_section.grid(row=1, column=0, sticky="ew", pady=(0, 18))
        url_section.grid_columnconfigure(0, weight=1)

        self.url_entry = ctk.CTkEntry(
            url_section,
            placeholder_text="Paste YouTube URL here",
            height=44,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["surface_light"],
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(18, 12), pady=18)
        self.url_entry.bind("<Return>", lambda _event: self.fetch_video())

        self.fetch_button = PrimaryButton(url_section, text="Fetch", width=120, command=self.fetch_video)
        self.fetch_button.grid(row=0, column=1, padx=(0, 18), pady=18)

        content = SectionFrame(container)
        content.grid(row=2, column=0, sticky="nsew")
        content.grid_columnconfigure(0, weight=0)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        self.thumbnail_label = ctk.CTkLabel(
            content,
            text="No preview",
            width=300,
            height=170,
            fg_color=COLORS["surface_light"],
            corner_radius=14,
            text_color=COLORS["muted"],
            font=FONTS["body"],
        )
        self.thumbnail_label.grid(row=0, column=0, sticky="n", padx=20, pady=22)

        details = ctk.CTkFrame(content, fg_color="transparent")
        details.grid(row=0, column=1, sticky="nsew", padx=(0, 20), pady=22)
        details.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            details,
            text="Video title will appear here",
            text_color=COLORS["text"],
            font=FONTS["body_bold"],
            anchor="w",
            justify="left",
            wraplength=500,
        )
        self.title_label.grid(row=0, column=0, sticky="ew")

        self.meta_label = ctk.CTkLabel(
            details,
            text="",
            text_color=COLORS["muted"],
            font=FONTS["small"],
            anchor="w",
        )
        self.meta_label.grid(row=1, column=0, sticky="ew", pady=(6, 20))

        ctk.CTkLabel(
            details,
            text="Download format",
            text_color=COLORS["muted"],
            font=FONTS["small"],
            anchor="w",
        ).grid(row=2, column=0, sticky="ew")

        self.stream_menu = ctk.CTkOptionMenu(
            details,
            values=["Fetch a video first"],
            height=42,
            fg_color=COLORS["surface_light"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            dropdown_fg_color=COLORS["surface_light"],
            dropdown_hover_color=COLORS["border"],
            text_color=COLORS["text"],
            font=FONTS["body"],
            state="disabled",
        )
        self.stream_menu.grid(row=3, column=0, sticky="ew", pady=(8, 20))

        self.progress_bar = ctk.CTkProgressBar(
            details,
            height=14,
            corner_radius=8,
            progress_color=COLORS["accent"],
            fg_color=COLORS["surface_light"],
        )
        self.progress_bar.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        self.progress_bar.set(0)

        self.percent_label = ctk.CTkLabel(
            details,
            text="0%",
            text_color=COLORS["muted"],
            font=FONTS["small"],
            anchor="e",
        )
        self.percent_label.grid(row=5, column=0, sticky="ew")

        self.status_label = StatusLabel(details)
        self.status_label.grid(row=6, column=0, sticky="ew", pady=(14, 22))

        self.download_button = PrimaryButton(
            details,
            text="Download",
            command=self.download_selected,
            state="disabled",
        )
        self.download_button.grid(row=7, column=0, sticky="ew")

    def fetch_video(self) -> None:
        if self.is_busy:
            return

        url = self.url_entry.get().strip()
        if not is_valid_youtube_url(url):
            self.status_label.set_error("Please enter a valid YouTube URL.")
            return

        self._set_busy(True, "Fetching video details...")
        self._set_progress(0, "Fetching video details...")
        thread = threading.Thread(target=self._fetch_video_worker, args=(url,), daemon=True)
        thread.start()

    def download_selected(self) -> None:
        if self.is_busy or not self.video_info:
            return

        selected_label = self.stream_menu.get()
        selected_stream = self.stream_by_label.get(selected_label)
        if selected_stream is None:
            self.status_label.set_error("Please choose a download format.")
            return

        output_dir = filedialog.askdirectory(title="Choose download folder")
        if not output_dir:
            self.status_label.set_info("Download cancelled.")
            return

        url = self.url_entry.get().strip()
        self._set_busy(True, "Starting download...")
        self._set_progress(0, "Starting download...")
        thread = threading.Thread(
            target=self._download_worker,
            args=(url, selected_stream, Path(output_dir)),
            daemon=True,
        )
        thread.start()

    def _fetch_video_worker(self, url: str) -> None:
        try:
            info = self.downloader.fetch_video_info(url)
            self._run_on_ui(lambda: self._show_video_info(info))
        except Exception as exc:
            self._run_on_ui(lambda: self._show_error(str(exc)))

    def _download_worker(self, url: str, stream: StreamOption, output_dir: Path) -> None:
        try:
            final_path = self.downloader.download(
                url,
                stream,
                output_dir,
                progress_callback=self._threadsafe_progress,
            )
            self._run_on_ui(lambda: self._show_success(f"Saved to {final_path}"))
        except Exception as exc:
            self._run_on_ui(lambda: self._show_error(str(exc)))

    def _show_video_info(self, info: VideoInfo) -> None:
        self.video_info = info
        self.stream_by_label = {stream.label: stream for stream in info.streams}

        self.title_label.configure(text=info.title)
        self.meta_label.configure(text=f"{info.author} • {self._format_duration(info.length_seconds)}")

        labels = list(self.stream_by_label.keys())
        self.stream_menu.configure(values=labels, state="normal")
        self.stream_menu.set(labels[0])
        self.download_button.configure(state="normal")

        self._load_thumbnail(info.thumbnail_url)
        self._set_progress(0, "Video details loaded. Choose a format and download.")
        self.status_label.set_success("Ready to download.")
        self._set_busy(False)

    def _load_thumbnail(self, thumbnail_url: str) -> None:
        try:
            with urlopen(thumbnail_url, timeout=10) as response:
                image_data = response.read()
            image = Image.open(BytesIO(image_data))
            self.thumbnail_image = ctk.CTkImage(light_image=image, dark_image=image, size=(300, 170))
            self.thumbnail_label.configure(image=self.thumbnail_image, text="")
        except Exception:
            self.thumbnail_label.configure(image=None, text="Preview unavailable")

    def _threadsafe_progress(self, percent: float, message: str) -> None:
        self._run_on_ui(lambda: self._set_progress(percent, message))

    def _set_progress(self, percent: float, message: str | None = None) -> None:
        normalized = max(0, min(100, percent))
        self.progress_bar.set(normalized / 100)
        self.percent_label.configure(text=f"{normalized:.0f}%")
        if message:
            self.status_label.set_info(message)

    def _show_success(self, message: str) -> None:
        self._set_progress(100)
        self.status_label.set_success(message)
        self._set_busy(False)

    def _show_error(self, message: str) -> None:
        self.status_label.set_error(message)
        self._set_busy(False)

    def _set_busy(self, busy: bool, message: str | None = None) -> None:
        self.is_busy = busy
        state = "disabled" if busy else "normal"
        self.fetch_button.configure(state=state)
        self.url_entry.configure(state=state)

        can_download = bool(self.video_info) and not busy
        self.download_button.configure(state="normal" if can_download else "disabled")
        self.stream_menu.configure(state="normal" if can_download else "disabled")

        if message:
            self.status_label.set_info(message)
        if busy:
            self.progress_bar.start()
        else:
            self.progress_bar.stop()

    def _run_on_ui(self, callback) -> None:
        if not self.is_closing:
            self.after(0, callback)

    def _on_close(self) -> None:
        self.is_closing = True
        self.destroy()

    @staticmethod
    def _format_duration(seconds: int) -> str:
        hours, remainder = divmod(seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        if hours:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        return f"{minutes}:{secs:02d}"

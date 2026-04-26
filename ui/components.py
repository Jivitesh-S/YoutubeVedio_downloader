from __future__ import annotations

import customtkinter as ctk

from ui.styles import COLORS, FONTS


class SectionFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=16,
            **kwargs,
        )


class StatusLabel(ctk.CTkLabel):
    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            text="Paste a YouTube URL to begin.",
            text_color=COLORS["muted"],
            font=FONTS["body"],
            anchor="w",
            **kwargs,
        )

    def set_info(self, message: str) -> None:
        self.configure(text=message, text_color=COLORS["muted"])

    def set_success(self, message: str) -> None:
        self.configure(text=message, text_color=COLORS["success"])

    def set_warning(self, message: str) -> None:
        self.configure(text=message, text_color=COLORS["warning"])

    def set_error(self, message: str) -> None:
        self.configure(text=message, text_color=COLORS["error"])


class PrimaryButton(ctk.CTkButton):
    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color=COLORS["text"],
            corner_radius=12,
            height=44,
            font=FONTS["button"],
            **kwargs,
        )

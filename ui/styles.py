import customtkinter as ctk


APP_TITLE = "YouTube Video Downloader"
APP_SIZE = "920x680"
APP_MIN_SIZE = (780, 560)

COLORS = {
    "background": "#101418",
    "surface": "#171D23",
    "surface_light": "#202832",
    "border": "#2E3A46",
    "text": "#F3F6F8",
    "muted": "#9AA8B5",
    "accent": "#FF3D47",
    "accent_hover": "#E9323B",
    "success": "#36C275",
    "warning": "#F2B84B",
    "error": "#FF6470",
}

FONTS = {
    "title": ("Segoe UI", 28, "bold"),
    "subtitle": ("Segoe UI", 14),
    "body": ("Segoe UI", 13),
    "body_bold": ("Segoe UI", 13, "bold"),
    "small": ("Segoe UI", 11),
    "button": ("Segoe UI", 14, "bold"),
}


def configure_theme() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

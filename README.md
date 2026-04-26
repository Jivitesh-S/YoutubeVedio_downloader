# YouTube Video Downloader

A clean beginner-friendly Python desktop app for downloading YouTube videos or audio with a modern CustomTkinter interface.

## Features

- Paste a YouTube URL and fetch video metadata
- Shows video title, author, duration, and thumbnail
- Resolution/format dropdown
- Video and audio-only downloads
- Real-time progress bar and percentage
- File save folder picker
- Background threads so the UI stays responsive
- Optional ffmpeg support for merging high-resolution adaptive streams

## Project Structure

```text
youtube_downloader/
├── main.py
├── ui/
│   ├── app.py
│   ├── components.py
│   └── styles.py
├── core/
│   ├── downloader.py
│   └── utils.py
├── assets/
├── requirements.txt
└── README.md
```

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
python main.py
```

## ffmpeg Support

YouTube often serves higher resolutions as separate video-only and audio-only streams. This app can merge those streams when `ffmpeg` is installed and available on your system PATH.

If `ffmpeg` is not installed, choose one of the progressive video options or an audio-only option.

## Notes

This project uses `pytubefix` because it is actively maintained for YouTube download changes. The downloader includes a fallback import for `pytube`, but `pytubefix` is the recommended dependency.

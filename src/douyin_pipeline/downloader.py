from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from yt_dlp import YoutubeDL

from .utils import ensure_dir, slugify


@dataclass(slots=True)
class DownloadResult:
    url: str
    video_path: Path
    title: str
    uploader: str | None
    duration: float | None
    webpage_url: str | None
    provider: str


def download_douyin_video_with_options(
    url: str,
    output_dir: str | Path,
    cookies_path: str | Path | None = None,
    cookies_from_browser: str | None = None,
    provider: str = "yt-dlp",
    external_command: str = "",
) -> DownloadResult:
    normalized_provider = (provider or "yt-dlp").strip().lower()
    if normalized_provider == "yt-dlp":
        return _download_with_yt_dlp(url, output_dir, cookies_path, cookies_from_browser)
    if normalized_provider == "external":
        return _download_with_external(url, output_dir, cookies_path, cookies_from_browser, external_command)
    raise ValueError(f"Unsupported download provider: {provider}")


def _download_with_yt_dlp(
    url: str,
    output_dir: str | Path,
    cookies_path: str | Path | None = None,
    cookies_from_browser: str | None = None,
) -> DownloadResult:
    target_dir = ensure_dir(output_dir)
    ydl_opts = {
        "outtmpl": str(target_dir / "%(title).120s-%(id)s.%(ext)s"),
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": False,
    }
    if cookies_path:
        ydl_opts["cookiefile"] = str(cookies_path)
    if cookies_from_browser:
        ydl_opts["cookiesfrombrowser"] = (cookies_from_browser,)
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        file_path = Path(ydl.prepare_filename(info))
        if file_path.suffix != ".mp4" and file_path.with_suffix(".mp4").exists():
            file_path = file_path.with_suffix(".mp4")
    normalized_path = _normalize_download_name(file_path, info.get("title") or "")
    return DownloadResult(
        url=url,
        video_path=normalized_path,
        title=info.get("title") or normalized_path.stem,
        uploader=info.get("uploader"),
        duration=info.get("duration"),
        webpage_url=info.get("webpage_url"),
        provider="yt-dlp",
    )


def _download_with_external(
    url: str,
    output_dir: str | Path,
    cookies_path: str | Path | None = None,
    cookies_from_browser: str | None = None,
    external_command: str = "",
) -> DownloadResult:
    if not external_command.strip():
        raise ValueError("Missing EXTERNAL_DOWNLOADER_COMMAND for download provider 'external'.")
    target_dir = ensure_dir(output_dir)
    before = {p.resolve() for p in target_dir.glob("*") if p.is_file()}
    command = _format_external_command(
        external_command,
        url=url,
        output_dir=str(target_dir.resolve()),
        cookies_path=str(Path(cookies_path).resolve()) if cookies_path else "",
        cookies_from_browser=cookies_from_browser or "",
    )
    subprocess.run(command, cwd=target_dir, check=True)
    video_path = _find_downloaded_video(target_dir, before)
    normalized_path = _normalize_download_name(video_path, video_path.stem)
    return DownloadResult(
        url=url,
        video_path=normalized_path,
        title=normalized_path.stem,
        uploader=None,
        duration=None,
        webpage_url=url,
        provider="external",
    )


def _format_external_command(template: str, **kwargs: str) -> list[str]:
    parts = shlex.split(template, posix=False)
    values = dict(os.environ)
    values.update(kwargs)
    return [part.format(**values) for part in parts]


def _find_downloaded_video(output_dir: Path, before: set[Path]) -> Path:
    candidates = []
    for pattern in ("*.mp4", "*.mov", "*.mkv", "*.webm"):
        candidates.extend(path for path in output_dir.rglob(pattern) if path.resolve() not in before)
    if not candidates:
        for pattern in ("*.mp4", "*.mov", "*.mkv", "*.webm"):
            candidates.extend(output_dir.rglob(pattern))
    if not candidates:
        raise FileNotFoundError(f"External downloader finished but no video file was found in {output_dir}")
    return max(candidates, key=lambda item: item.stat().st_mtime)


def _normalize_download_name(file_path: Path, title: str) -> Path:
    safe_title = slugify(title or "")
    normalized_path = file_path
    if file_path.exists() and safe_title not in file_path.stem.lower():
        normalized_path = file_path.with_name(f"{safe_title}{file_path.suffix}")
        if not normalized_path.exists():
            file_path.rename(normalized_path)
    return normalized_path

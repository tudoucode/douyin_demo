from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import cv2

from .utils import ensure_dir


@dataclass(slots=True)
class MediaArtifacts:
    video_path: Path
    audio_path: Path | None
    frames_dir: Path | None


def _run_ffmpeg(args: list[str]) -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is required but was not found in PATH.")
    subprocess.run(args, check=True)


def extract_audio(video_path: str | Path, output_dir: str | Path) -> Path:
    output_dir = ensure_dir(output_dir)
    video_path = Path(video_path)
    audio_path = output_dir / f"{video_path.stem}.mp3"
    _run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "libmp3lame",
            "-q:a",
            "2",
            str(audio_path),
        ]
    )
    return audio_path


def extract_frames(
    video_path: str | Path,
    output_dir: str | Path,
    interval_seconds: int = 3,
) -> Path:
    output_dir = ensure_dir(output_dir)
    if shutil.which("ffmpeg") is not None:
        frame_pattern = output_dir / "frame-%04d.jpg"
        _run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-vf",
                f"fps=1/{interval_seconds}",
                "-q:v",
                "2",
                str(frame_pattern),
            ]
        )
        return output_dir

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Failed to open video for frame extraction: {video_path}")

    fps = capture.get(cv2.CAP_PROP_FPS) or 0
    frame_interval = max(int(fps * interval_seconds), 1) if fps > 0 else 90
    frame_index = 0
    saved_index = 0

    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if frame_index % frame_interval == 0:
            saved_index += 1
            frame_path = output_dir / f"frame-{saved_index:04d}.jpg"
            cv2.imwrite(str(frame_path), frame)
        frame_index += 1

    capture.release()
    if saved_index == 0:
        raise RuntimeError(f"No frames were extracted from video: {video_path}")
    return output_dir


def build_media_artifacts(
    video_path: str | Path,
    output_dir: str | Path,
    interval_seconds: int = 3,
) -> MediaArtifacts:
    output_dir = ensure_dir(output_dir)
    audio_dir = output_dir / "audio"
    frames_dir = output_dir / "frames"
    audio_path = None
    if shutil.which("ffmpeg") is not None:
        audio_path = extract_audio(video_path, audio_dir)
    extracted_frames_dir = extract_frames(video_path, frames_dir, interval_seconds=interval_seconds)
    return MediaArtifacts(
        video_path=Path(video_path),
        audio_path=audio_path,
        frames_dir=extracted_frames_dir,
    )

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import errors
from google.genai import types

from .prompts import SYSTEM_BRIEF, build_analysis_prompt
from .utils import extract_json_block


class GeminiVideoAnalyzer:
    def __init__(self, api_key: str, model: str, fallback_models: tuple[str, ...] = ()) -> None:
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.fallback_models = tuple(candidate for candidate in fallback_models if candidate != model)

    def _upload_file(self, file_path: str | Path) -> Any:
        return self.client.files.upload(file=file_path)

    def _wait_until_active(self, uploaded_file: Any, timeout_seconds: int = 300) -> Any:
        deadline = time.time() + timeout_seconds
        current = uploaded_file
        while time.time() < deadline:
            state_name = getattr(getattr(current, "state", None), "name", None)
            if state_name == "ACTIVE":
                return current
            if state_name == "FAILED":
                raise RuntimeError(f"Gemini file processing failed for {getattr(current, 'name', 'unknown')}")
            time.sleep(5)
            current = self.client.files.get(name=current.name)
        raise TimeoutError(f"Timed out waiting for Gemini file to become ACTIVE: {current.name}")

    def analyze_video(
        self,
        video_path: str | Path,
        title: str | None = None,
        genre: str = "general",
        frames_dir: str | Path | None = None,
    ) -> dict[str, Any]:
        uploaded_video = self._wait_until_active(self._upload_file(video_path))
        attempted_models = [self.model, *self.fallback_models]
        last_error: Exception | None = None

        for candidate_model in attempted_models:
            try:
                response = self.client.models.generate_content(
                    model=candidate_model,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_BRIEF,
                        temperature=0.3,
                    ),
                    contents=[
                        uploaded_video,
                        build_analysis_prompt(title=title, genre=genre),
                    ],
                )
                text = response.text or ""
                return {
                    "model": candidate_model,
                    "provider": "gemini",
                    "video_path": str(video_path),
                    "genre": genre,
                    "analysis_mode": "video",
                    "raw_text": text,
                    "json_guess": extract_json_block(text),
                    "attempted_models": attempted_models,
                }
            except errors.ServerError as exc:
                last_error = exc
                continue

        if frames_dir is None:
            raise last_error or RuntimeError("Video analysis failed with no fallback frames.")

        fallback = self.analyze_frames(frames_dir=frames_dir, title=title, genre=genre)
        fallback["video_path"] = str(video_path)
        fallback["fallback_reason"] = str(last_error) if last_error else "video-models-failed"
        fallback["attempted_models"] = attempted_models
        return fallback

    def analyze_frames(
        self,
        frames_dir: str | Path,
        title: str | None = None,
        genre: str = "general",
    ) -> dict[str, Any]:
        frame_paths = sorted(Path(frames_dir).glob("*.jpg"))
        if not frame_paths:
            raise RuntimeError(f"No frames found for fallback analysis: {frames_dir}")

        uploaded_frames = [self._wait_until_active(self._upload_file(path)) for path in frame_paths[:12]]
        prompt = (
            build_analysis_prompt(title=title, genre=genre)
            + "\n\n补充说明：当前为关键帧分析模式，不要假设你听到了完整音频。请明确哪些判断来自画面，哪些是推测。"
        )
        attempted_models = [self.model, *self.fallback_models]
        last_error: Exception | None = None

        for candidate_model in attempted_models:
            try:
                response = self.client.models.generate_content(
                    model=candidate_model,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_BRIEF,
                        temperature=0.3,
                    ),
                    contents=[*uploaded_frames, prompt],
                )
                text = response.text or ""
                return {
                    "model": candidate_model,
                    "provider": "gemini",
                    "genre": genre,
                    "analysis_mode": "frames",
                    "frames_dir": str(frames_dir),
                    "raw_text": text,
                    "json_guess": extract_json_block(text),
                    "attempted_models": attempted_models,
                }
            except errors.ServerError as exc:
                last_error = exc
                continue

        raise last_error or RuntimeError("Frame analysis failed.")


def _extract_json_block(text: str) -> dict[str, Any] | None:
    return extract_json_block(text)

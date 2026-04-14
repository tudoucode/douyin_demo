from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import requests

from .prompts import SYSTEM_BRIEF, build_analysis_prompt
from .utils import extract_json_block


class BailianFrameAnalyzer:
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def analyze_frames(
        self,
        frames_dir: str | Path,
        title: str | None = None,
        genre: str = "general",
    ) -> dict[str, Any]:
        frame_paths = sorted(Path(frames_dir).glob("*.jpg"))
        if not frame_paths:
            raise RuntimeError(f"No frames found for Bailian analysis: {frames_dir}")

        content: list[dict[str, Any]] = [{"type": "text", "text": SYSTEM_BRIEF + "\n\n" + build_analysis_prompt(title=title, genre=genre)}]
        for path in frame_paths[:12]:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": _image_to_data_url(path)},
                }
            )

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": content,
                    }
                ],
                "temperature": 0.3,
            },
            timeout=300,
        )
        response.raise_for_status()
        payload = response.json()
        text = payload["choices"][0]["message"]["content"]
        return {
            "provider": "bailian",
            "model": self.model,
            "analysis_mode": "frames",
            "frames_dir": str(frames_dir),
            "raw_text": text,
            "json_guess": extract_json_block(text),
            "response_id": payload.get("id"),
        }


def _image_to_data_url(path: str | Path) -> str:
    file_path = Path(path)
    encoded = base64.b64encode(file_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"

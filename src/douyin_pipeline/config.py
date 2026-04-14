from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


@dataclass(slots=True)
class PipelineConfig:
    provider: str
    gemini_api_key: str
    gemini_model: str = "gemini-2.5-flash"
    gemini_fallback_models: tuple[str, ...] = ("gemini-2.0-flash",)
    bailian_api_key: str = ""
    bailian_base_url: str = "https://coding.dashscope.aliyuncs.com/v1"
    bailian_model: str = "qwen3.5-plus"
    download_provider: str = "yt-dlp"
    external_downloader_command: str = ""
    workspace: Path = Path("demo")
    frame_interval_seconds: int = 3

    @classmethod
    def from_env(cls, workspace: str | Path = "demo") -> "PipelineConfig":
        provider = os.getenv("ANALYSIS_PROVIDER", "bailian").strip().lower() or "bailian"
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        fallback_raw = os.getenv("GEMINI_FALLBACK_MODELS", "gemini-2.0-flash").strip()
        fallback_models = tuple(part.strip() for part in fallback_raw.split(",") if part.strip())
        bailian_api_key = os.getenv("BAILIAN_API_KEY", "").strip()
        bailian_base_url = os.getenv("BAILIAN_BASE_URL", "https://coding.dashscope.aliyuncs.com/v1").strip()
        bailian_model = os.getenv("BAILIAN_MODEL", "qwen3.5-plus").strip() or "qwen3.5-plus"
        download_provider = os.getenv("DOWNLOAD_PROVIDER", "yt-dlp").strip().lower() or "yt-dlp"
        external_downloader_command = os.getenv("EXTERNAL_DOWNLOADER_COMMAND", "").strip()
        if provider == "bailian" and not bailian_api_key:
            raise ValueError("Missing BAILIAN_API_KEY. Fill it in .env or switch ANALYSIS_PROVIDER.")
        if provider == "gemini" and not api_key:
            raise ValueError("Missing GEMINI_API_KEY. Fill it in .env or switch ANALYSIS_PROVIDER.")
        return cls(
            provider=provider,
            gemini_api_key=api_key,
            gemini_model=model,
            gemini_fallback_models=fallback_models,
            bailian_api_key=bailian_api_key,
            bailian_base_url=bailian_base_url,
            bailian_model=bailian_model,
            download_provider=download_provider,
            external_downloader_command=external_downloader_command,
            workspace=Path(workspace),
        )

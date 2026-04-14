from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .bailian_client import BailianFrameAnalyzer
from .config import PipelineConfig
from .downloader import download_douyin_video_with_options
from .gemini_client import GeminiVideoAnalyzer
from .media import build_media_artifacts
from .prompts import list_supported_genres
from .utils import dump_json, ensure_dir, is_http_url, make_case_name, read_url_lines


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="douyin-pipeline",
        description="Download Douyin videos and generate storyboard / prompt reverse engineering.",
    )
    subparsers = parser.add_subparsers(dest="command", required=False)

    run_parser = subparsers.add_parser("run", help="Download and analyze a Douyin video URL.")
    run_parser.add_argument("url", help="Douyin share URL")
    run_parser.add_argument("--workspace", default="demo", help="Output workspace directory")
    run_parser.add_argument("--skip-media", action="store_true", help="Skip local frame/audio extraction")
    run_parser.add_argument("--genre", default="general", choices=list_supported_genres(), help="Game rewrite genre template")
    run_parser.add_argument("--cookies", default="inputs/cookies/douyin_cookies.txt", help="Path to Douyin cookies.txt in Netscape format")
    run_parser.add_argument("--cookies-from-browser", default="", help="Browser name for yt-dlp cookie extraction, e.g. edge or chrome")
    run_parser.add_argument("--provider", default="", choices=["", "bailian", "gemini"], help="Override analysis provider")
    run_parser.add_argument("--download-provider", default="", choices=["", "yt-dlp", "external"], help="Override download provider")

    batch_parser = subparsers.add_parser("batch-run", help="Run download and analysis for each URL in a text file.")
    batch_parser.add_argument("--input", default="inputs/urls/douyin_links.txt", help="Path to text file with one Douyin URL per line")
    batch_parser.add_argument("--workspace", default="demo", help="Base output workspace directory")
    batch_parser.add_argument("--skip-media", action="store_true", help="Skip local frame/audio extraction")
    batch_parser.add_argument("--genre", default="general", choices=list_supported_genres(), help="Game rewrite genre template")
    batch_parser.add_argument("--cookies", default="inputs/cookies/douyin_cookies.txt", help="Path to Douyin cookies.txt in Netscape format")
    batch_parser.add_argument("--cookies-from-browser", default="", help="Browser name for yt-dlp cookie extraction, e.g. edge or chrome")
    batch_parser.add_argument("--provider", default="", choices=["", "bailian", "gemini"], help="Override analysis provider")
    batch_parser.add_argument("--download-provider", default="", choices=["", "yt-dlp", "external"], help="Override download provider")

    download_parser = subparsers.add_parser("download", help="Download a Douyin video only.")
    download_parser.add_argument("url", help="Douyin share URL")
    download_parser.add_argument("--workspace", default="demo", help="Output workspace directory")
    download_parser.add_argument("--cookies", default="inputs/cookies/douyin_cookies.txt", help="Path to Douyin cookies.txt in Netscape format")
    download_parser.add_argument("--cookies-from-browser", default="", help="Browser name for yt-dlp cookie extraction, e.g. edge or chrome")
    download_parser.add_argument("--download-provider", default="", choices=["", "yt-dlp", "external"], help="Override download provider")

    analyze_parser = subparsers.add_parser("analyze", help="Analyze an existing local video file.")
    analyze_parser.add_argument("video", help="Path to local video")
    analyze_parser.add_argument("--workspace", default="demo", help="Output workspace directory")
    analyze_parser.add_argument("--title", default="", help="Optional video title")
    analyze_parser.add_argument("--skip-media", action="store_true", help="Skip local frame/audio extraction")
    analyze_parser.add_argument("--genre", default="general", choices=list_supported_genres(), help="Game rewrite genre template")
    analyze_parser.add_argument("--provider", default="", choices=["", "bailian", "gemini"], help="Override analysis provider")
    return parser


def command_download(
    url: str,
    workspace: str,
    cookies: str = "",
    cookies_from_browser: str = "",
    download_provider: str = "",
) -> Path:
    if not is_http_url(url):
        raise ValueError(f"Expected URL, got: {url}")
    config = PipelineConfig.from_env(workspace=workspace)
    selected_download_provider = download_provider or config.download_provider
    workspace_path = ensure_dir(workspace)
    download_dir = workspace_path / "downloads"
    result = download_douyin_video_with_options(
        url,
        download_dir,
        cookies_path=cookies or None,
        cookies_from_browser=cookies_from_browser or None,
        provider=selected_download_provider,
        external_command=config.external_downloader_command,
    )
    dump_json(
        workspace_path / "download-result.json",
        {
            "url": result.url,
            "video_path": str(result.video_path),
            "download_provider": result.provider,
            "cookies_path": cookies or None,
            "cookies_from_browser": cookies_from_browser or None,
            "title": result.title,
            "uploader": result.uploader,
            "duration": result.duration,
            "webpage_url": result.webpage_url,
        },
    )
    return result.video_path


def command_analyze(
    video_path: str,
    workspace: str,
    title: str = "",
    skip_media: bool = False,
    genre: str = "general",
    provider: str = "",
) -> None:
    config = PipelineConfig.from_env(workspace=workspace)
    selected_provider = provider or config.provider
    workspace_path = ensure_dir(config.workspace)
    source_video = Path(video_path)
    if not source_video.exists():
        raise FileNotFoundError(f"Video not found: {source_video}")
    if selected_provider == "bailian" and skip_media:
        raise ValueError("Bailian analysis requires extracted frames. Remove --skip-media.")
    if not skip_media:
        artifacts = build_media_artifacts(
            source_video,
            workspace_path / "artifacts",
            interval_seconds=config.frame_interval_seconds,
        )
        dump_json(
            workspace_path / "media-artifacts.json",
            {
                "video_path": str(artifacts.video_path),
                "audio_path": str(artifacts.audio_path) if artifacts.audio_path else None,
                "frames_dir": str(artifacts.frames_dir) if artifacts.frames_dir else None,
            },
        )
    else:
        artifacts = None
    if selected_provider == "bailian":
        analyzer = BailianFrameAnalyzer(
            api_key=config.bailian_api_key,
            model=config.bailian_model,
            base_url=config.bailian_base_url,
        )
        result = analyzer.analyze_frames(
            artifacts.frames_dir if artifacts else "",
            title=title or source_video.stem,
            genre=genre,
        )
        result["video_path"] = str(source_video)
    else:
        analyzer = GeminiVideoAnalyzer(
            api_key=config.gemini_api_key,
            model=config.gemini_model,
            fallback_models=config.gemini_fallback_models,
        )
        result = analyzer.analyze_video(
            source_video,
            title=title or source_video.stem,
            genre=genre,
            frames_dir=artifacts.frames_dir if artifacts else None,
        )
    dump_json(workspace_path / "analysis-result.json", result)
    (workspace_path / "analysis-result.md").write_text(result["raw_text"], encoding="utf-8")


def command_batch_run(
    input_file: str,
    workspace: str,
    skip_media: bool = False,
    genre: str = "general",
    cookies: str = "",
    cookies_from_browser: str = "",
    provider: str = "",
    download_provider: str = "",
) -> None:
    urls = read_url_lines(input_file)
    if not urls:
        raise ValueError(f"No valid URLs found in: {input_file}")

    root_workspace = ensure_dir(Path(workspace) / "batch")
    summary: list[dict[str, str | int | None]] = []

    for index, url in enumerate(urls, start=1):
        case_name = make_case_name(index, url)
        case_workspace = root_workspace / case_name
        status = "ok"
        error_message: str | None = None

        try:
            video_path = command_download(
                url,
                str(case_workspace),
                cookies=cookies,
                cookies_from_browser=cookies_from_browser,
                download_provider=download_provider,
            )
            command_analyze(
                str(video_path),
                str(case_workspace),
                title="",
                skip_media=skip_media,
                genre=genre,
                provider=provider,
            )
        except Exception as exc:
            status = "error"
            error_message = str(exc)
            dump_json(
                case_workspace / "batch-error.json",
                {
                    "url": url,
                    "status": status,
                    "error": error_message,
                },
            )

        summary.append(
            {
                "index": index,
                "url": url,
                "case_name": case_name,
                "status": status,
                "error": error_message,
            }
        )

    dump_json(root_workspace / "batch-summary.json", {"items": summary})


def main() -> None:
    parser = build_parser()
    if len(sys.argv) == 1:
        command_batch_run(
            "inputs/urls/douyin_links.txt",
            "demo",
            skip_media=False,
            genre="general",
            cookies="inputs/cookies/douyin_cookies.txt",
            cookies_from_browser="",
            provider="",
            download_provider="",
        )
        return
    args = parser.parse_args()

    if args.command == "download":
        command_download(
            args.url,
            args.workspace,
            cookies=args.cookies,
            cookies_from_browser=args.cookies_from_browser,
            download_provider=args.download_provider,
        )
        return

    if args.command == "batch-run":
        command_batch_run(
            args.input,
            args.workspace,
            skip_media=args.skip_media,
            genre=args.genre,
            cookies=args.cookies,
            cookies_from_browser=args.cookies_from_browser,
            provider=args.provider,
            download_provider=args.download_provider,
        )
        return

    if args.command == "analyze":
        command_analyze(
            args.video,
            args.workspace,
            title=args.title,
            skip_media=args.skip_media,
            genre=args.genre,
            provider=args.provider,
        )
        return

    if args.command == "run":
        video_path = command_download(
            args.url,
            args.workspace,
            cookies=args.cookies,
            cookies_from_browser=args.cookies_from_browser,
            download_provider=args.download_provider,
        )
        command_analyze(
            str(video_path),
            args.workspace,
            title="",
            skip_media=args.skip_media,
            genre=args.genre,
            provider=args.provider,
        )
        return

    raise ValueError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()

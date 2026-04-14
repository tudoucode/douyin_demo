from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
from pathlib import Path


REQUIRED_COOKIE_KEYS = [
    "ttwid",
    "odin_tt",
    "passport_csrf_token",
]

OPTIONAL_COOKIE_KEYS = [
    "msToken",
    "sid_guard",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Adapter for jiji262/douyin-downloader")
    parser.add_argument("--project", required=True, help="Path to cloned jiji262/douyin-downloader repo")
    parser.add_argument("--url", required=True, help="Douyin URL to download")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--cookies", required=True, help="Path to Netscape cookies.txt")
    return parser.parse_args()


def _clean_arg(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == '"' and cleaned[-1] == '"':
        return cleaned[1:-1]
    return cleaned


def read_required_cookies(cookie_file: str | Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in Path(cookie_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            continue
        name = parts[-2]
        value = parts[-1]
        if name in REQUIRED_COOKIE_KEYS and value:
            values[name] = value
        if name in OPTIONAL_COOKIE_KEYS and value:
            values[name] = value
    missing = [key for key in REQUIRED_COOKIE_KEYS if key not in values]
    if missing:
        raise ValueError(f"Missing required cookies for jiji262 downloader: {', '.join(missing)}")
    for key in OPTIONAL_COOKIE_KEYS:
        values.setdefault(key, "")
    return values


def build_config_text(url: str, output_dir: str | Path, cookies: dict[str, str]) -> str:
    return f"""link:
  - {url}

path: {Path(output_dir).resolve().as_posix()}/

music: false
cover: false
avatar: false
json: true

mode:
  - post

number:
  post: 1
  like: 0
  allmix: 0
  mix: 0
  music: 0
  collect: 0
  collectmix: 0

thread: 2
retry_times: 3
proxy: ""
database: false

progress:
  quiet_logs: true

browser_fallback:
  enabled: true
  headless: false
  max_scrolls: 60
  idle_rounds: 4
  wait_timeout_seconds: 180

transcript:
  enabled: false

cookies:
  msToken: "{cookies['msToken']}"
  ttwid: "{cookies['ttwid']}"
  odin_tt: "{cookies['odin_tt']}"
  passport_csrf_token: "{cookies['passport_csrf_token']}"
  sid_guard: "{cookies['sid_guard']}"
"""


def main() -> None:
    args = parse_args()
    project_dir = Path(_clean_arg(args.project)).resolve()
    if not project_dir.exists():
        raise FileNotFoundError(f"Project directory not found: {project_dir}")

    run_script = project_dir / "run.py"
    if not run_script.exists():
        raise FileNotFoundError(f"run.py not found under: {project_dir}")

    output_dir = Path(_clean_arg(args.out)).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    cookies = read_required_cookies(_clean_arg(args.cookies))

    with tempfile.TemporaryDirectory(prefix="jiji262-config-") as temp_dir:
        config_path = Path(temp_dir) / "config.yml"
        clean_url = _clean_arg(args.url)
        config_path.write_text(build_config_text(clean_url, output_dir, cookies), encoding="utf-8")
        child_env = os.environ.copy()
        child_env["PYTHONIOENCODING"] = "utf-8"
        child_env["PYTHONUTF8"] = "1"
        subprocess.run(
            ["python", "run.py", "-c", str(config_path), "-u", clean_url, "-p", str(output_dir)],
            cwd=project_dir,
            check=True,
            env=child_env,
        )


if __name__ == "__main__":
    main()

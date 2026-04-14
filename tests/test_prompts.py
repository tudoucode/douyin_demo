from douyin_pipeline.game_templates import get_genre_template
from douyin_pipeline.downloader import _format_external_command
from douyin_pipeline.gemini_client import _extract_json_block
from douyin_pipeline.prompts import build_analysis_prompt, list_supported_genres
from douyin_pipeline.utils import extract_json_block, is_http_url, make_case_name, read_url_lines, slugify
from tools.jiji262_v1_adapter import build_config_text, read_required_cookies


def test_build_analysis_prompt_contains_required_sections() -> None:
    prompt = build_analysis_prompt("测试标题", genre="slg")
    assert "游戏向改写方案" in prompt
    assert "storyboard" in prompt
    assert "SLG" in prompt


def test_extract_json_block_returns_dict() -> None:
    payload = _extract_json_block('说明\n{"overview":"x","storyboard":[]}\n结束')
    assert payload == {"overview": "x", "storyboard": []}
    assert extract_json_block('说明\n{"overview":"x","storyboard":[]}\n结束') == {"overview": "x", "storyboard": []}


def test_slugify_and_url_validation() -> None:
    assert slugify("抖音 爆款 Video") == "video"
    assert is_http_url("https://www.douyin.com/video/123")
    assert not is_http_url("douyin.com/video/123")


def test_genre_template_lookup_and_list() -> None:
    template = get_genre_template("anime")
    assert template.label == "二游"
    assert "general" in list_supported_genres()


def test_prompt_includes_genre_constraints() -> None:
    prompt = build_analysis_prompt("测试标题", genre="legend")
    assert "目标游戏品类：传奇" in prompt
    assert "改写约束：" in prompt


def test_read_url_lines_and_make_case_name(tmp_path) -> None:
    file_path = tmp_path / "links.txt"
    file_path.write_text("# comment\n\nhttps://v.douyin.com/abc/\nhttps://www.douyin.com/video/123\n", encoding="utf-8")
    urls = read_url_lines(file_path)
    assert urls == ["https://v.douyin.com/abc/", "https://www.douyin.com/video/123"]
    assert make_case_name(2, urls[1]).startswith("02-")


def test_external_command_formatting(monkeypatch) -> None:
    monkeypatch.setenv("JIJI262_PROJECT_PATH", "F:\\toolrepo")
    command = _format_external_command(
        'python "{JIJI262_PROJECT_PATH}\\tool.py" --url "{url}" --out "{output_dir}"',
        url="https://v.douyin.com/abc/",
        output_dir="F:\\demo",
        cookies_path="",
        cookies_from_browser="",
    )
    assert command[0] == "python"
    assert any("tool.py" in part for part in command)
    assert any("https://v.douyin.com/abc/" in part for part in command)


def test_jiji262_cookie_parser_and_config(tmp_path) -> None:
    cookie_file = tmp_path / "cookies.txt"
    cookie_file.write_text(
        "\n".join(
            [
                "# Netscape HTTP Cookie File",
                ".douyin.com\tTRUE\t/\tTRUE\t0\tttwid\ttt-id",
                ".douyin.com\tTRUE\t/\tTRUE\t0\todin_tt\todin-value",
                ".douyin.com\tTRUE\t/\tTRUE\t0\tpassport_csrf_token\tcsrf-value",
            ]
        ),
        encoding="utf-8",
    )
    cookies = read_required_cookies(cookie_file)
    assert cookies["msToken"] == ""
    assert cookies["sid_guard"] == ""
    config_text = build_config_text("https://v.douyin.com/abc/", tmp_path / "out", cookies)
    assert "https://v.douyin.com/abc/" in config_text
    assert "msToken" in config_text

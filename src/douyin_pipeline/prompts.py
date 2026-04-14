from __future__ import annotations

import textwrap

from .game_templates import GameGenreTemplate, get_genre_template


SYSTEM_BRIEF = """\
You are an expert short-video analyst for Douyin/TikTok style content.
Return structured, production-usable output in Chinese.
Be concrete, avoid vague praise, and separate observation from inference.
"""


def build_analysis_prompt(title: str | None = None, genre: str = "general") -> str:
    template = get_genre_template(genre)
    title_line = f"视频标题：{title}" if title else "视频标题：未知"
    return textwrap.dedent(
        f"""\
        {title_line}
        目标游戏品类：{template.label}
        游戏改写目标受众：{template.audience}
        游戏卖点优先级：{template.selling_points}
        适合的画面语言：{template.visual_language}
        推荐叙事方式：{template.narrative_style}
        推荐 CTA 风格：{template.cta_style}
        改写约束：{template.constraints}

        任务：
        1. 先给出视频概述，说明主题、目标受众、核心钩子。
        2. 反推出可能的原始创作提示词，拆分为：
           - 题材与主题
           - 人设与口吻
           - 镜头语言
           - 节奏与剪辑
           - 画面风格/美术关键词
           - BGM/音效策略
           - 发布目的与转化目标
        3. 输出详细分镜表。每个分镜包含：
           - 时间段
           - 画面内容
           - 镜头运动/景别
           - 台词/字幕
           - 情绪与节奏作用
           - 可复用的制作指令
        4. 对视频结构做总结：开头钩子、信息展开、高潮、结尾 CTA。
        5. 在最后给出“游戏向改写方案”，要求：
           - 保留原视频有效的传播结构
           - 改写成适合游戏宣传/游戏内容种草的版本
           - 给出新的标题、开场3秒、完整脚本、分镜建议、可直接投喂给文案/剪辑的执行说明
        6. 最后追加 JSON，字段必须包含：
           overview, inferred_prompts, storyboard, structure_summary, game_rewrite
        """
    ).strip()


def list_supported_genres() -> list[str]:
    return ["general", "mmo", "slg", "anime", "casual", "legend"]

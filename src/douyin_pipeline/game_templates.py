from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GameGenreTemplate:
    key: str
    label: str
    audience: str
    selling_points: str
    visual_language: str
    narrative_style: str
    cta_style: str
    constraints: str


GENRE_TEMPLATES: dict[str, GameGenreTemplate] = {
    "general": GameGenreTemplate(
        key="general",
        label="通用游戏",
        audience="泛游戏用户、潜在新客、短视频信息流受众",
        selling_points="上手门槛、爽点反馈、内容差异化、社交传播点",
        visual_language="强钩子首屏、清晰玩法展示、结果先行、字幕信息密度高",
        narrative_style="先抛结果，再补玩法，再给理由，结尾收束到下载或关注",
        cta_style="立即下载、点击预约、评论区领取福利、关注看后续",
        constraints="避免空泛夸张词，必须让用户在 3 秒内看懂是什么游戏、为什么值得点开。",
    ),
    "mmo": GameGenreTemplate(
        key="mmo",
        label="MMO",
        audience="喜欢养成、帮会、公会战、大世界探索的中重度用户",
        selling_points="职业分工、多人副本、公会生态、战力成长、长期留存内容",
        visual_language="大场景、多人同屏、装备成长前后对比、战斗与社交穿插",
        narrative_style="从身份代入或公会事件切入，强调陪伴、养成、长期目标",
        cta_style="上线领开荒福利、进服组队、预约新服、公会招募",
        constraints="不要只讲数值，必须同时呈现社交关系和长期成长目标。",
    ),
    "slg": GameGenreTemplate(
        key="slg",
        label="SLG",
        audience="喜欢策略、联盟、赛季目标、资源经营的用户",
        selling_points="资源调度、地图博弈、联盟协作、赛季节奏、以弱胜强策略点",
        visual_language="地图推进、战报、拉扯博弈、局势翻盘、标注战术信息",
        narrative_style="以问题或战局切入，突出决策差异带来的结果变化",
        cta_style="进新区抢开荒位、加入联盟、预约赛季、领取策略礼包",
        constraints="避免伪策略表达，必须说清楚战术目标、资源约束和决策收益。",
    ),
    "anime": GameGenreTemplate(
        key="anime",
        label="二游",
        audience="关注角色、美术、剧情、配音和情绪价值的用户",
        selling_points="角色魅力、立绘演出、剧情记忆点、配音表现、收藏欲",
        visual_language="角色特写、情绪镜头、转场演出、UI 点到为止",
        narrative_style="先给角色/情绪钩子，再给世界观或战斗价值，保留一点悬念",
        cta_style="预约角色卡池、进服抽卡、关注后续剧情、领取限定资源",
        constraints="不要写成纯数值广告，重点是角色记忆点和情绪感染力。",
    ),
    "casual": GameGenreTemplate(
        key="casual",
        label="休闲",
        audience="轻度用户、碎片化时间用户、解压或消磨时间需求人群",
        selling_points="简单上手、即时反馈、解压爽感、失败成本低、社交分享梗点",
        visual_language="高频反馈、直观规则、夸张结果、节奏快、重复爽点强",
        narrative_style="一眼看懂规则，迅速放大奖惩反馈，让用户立刻想试一把",
        cta_style="现在就玩、点开试玩、挑战更高分、和朋友比一局",
        constraints="每段表达都要短平快，少设定多反馈，少讲背景多讲结果。",
    ),
    "legend": GameGenreTemplate(
        key="legend",
        label="传奇",
        audience="偏怀旧、重数值反馈、偏好兄弟协作和经典职业认知的用户",
        selling_points="经典职业、爆装反馈、攻沙、兄弟组队、老玩家记忆点",
        visual_language="高爆率反馈、红点装备、多人 PK、攻城大场面、熟悉 UI 语言",
        narrative_style="先打回忆点，再打爽点，再打福利点，节奏直接、措辞强烈",
        cta_style="上线领神装、兄弟回归、今晚攻沙、进服抢首爆",
        constraints="不要过度现代化表达，保留传奇用户熟悉的语言和情绪结构。",
    ),
}


def get_genre_template(genre: str) -> GameGenreTemplate:
    normalized = (genre or "general").strip().lower()
    if normalized not in GENRE_TEMPLATES:
        supported = ", ".join(sorted(GENRE_TEMPLATES))
        raise ValueError(f"Unsupported genre '{genre}'. Supported: {supported}")
    return GENRE_TEMPLATES[normalized]


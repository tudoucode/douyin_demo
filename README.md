# Douyin Video Pipeline

这是当前可直接测试的脚本版，用来完成三件事：

1. 下载抖音视频
2. 反推提示词和分镜
3. 按游戏品类改写成可投放、可剪辑的版本

当前已经跑通的主链路是：

- 下载后端：`external` + `jiji262/douyin-downloader`
- 分析后端：阿里百炼 Coding Plan `qwen3.5-plus`

## 已支持的游戏品类模板

- `general`
- `mmo`
- `slg`
- `anime`
- `casual`
- `legend`

模板定义在：

- [src/douyin_pipeline/game_templates.py](/F:/my-project/douyin_dome/src/douyin_pipeline/game_templates.py:1)

## 建议目录

```text
.
├─ .env
├─ inputs/
│  ├─ cookies/
│  │  └─ douyin_cookies.txt
│  ├─ urls/
│  │  └─ douyin_links.txt
│  └─ videos/
│     └─ sample.mp4
├─ demo/
├─ src/
├─ tests/
└─ tools/
```

说明：

- `inputs/cookies/douyin_cookies.txt`
  放浏览器导出的 Netscape `cookies.txt`
- `inputs/urls/douyin_links.txt`
  一行一个抖音链接
- `inputs/videos/`
  放本地测试视频
- `demo/`
  下载结果、抽帧结果、分析报告输出目录
- `tools/`
  放外部下载器或适配器

## 当前推荐配置

### 分析后端

推荐使用阿里百炼：

```env
ANALYSIS_PROVIDER=bailian
BAILIAN_API_KEY=你的_coding_plan_api_key
BAILIAN_BASE_URL=https://coding.dashscope.aliyuncs.com/v1
BAILIAN_MODEL=qwen3.5-plus
```

### 下载后端

推荐使用外部下载器：

```env
DOWNLOAD_PROVIDER=external
JIJI262_PROJECT_PATH=F:\my-project\tools\douyin-downloader
EXTERNAL_DOWNLOADER_COMMAND=python F:\my-project\douyin_dome\tools\jiji262_v1_adapter.py --project "{JIJI262_PROJECT_PATH}" --url "{url}" --out "{output_dir}" --cookies "{cookies_path}"
```

说明：

- `external` 表示当前项目不直接实现抖音下载协议，而是调用外部下载器
- 当前已接入的是 `jiji262/douyin-downloader`
- 命令模板支持这些变量：
  - `{url}`
  - `{output_dir}`
  - `{cookies_path}`
  - `{cookies_from_browser}`
  - `.env` 中的环境变量，例如 `{JIJI262_PROJECT_PATH}`

## 安装

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

如果你使用 `jiji262/douyin-downloader`，还需要安装它自己的依赖：

```powershell
python -m pip install -r F:\my-project\tools\douyin-downloader\requirements.txt
```

另外建议本机安装 `ffmpeg` 并加入 `PATH`。

## jiji262 适配器

当前仓库内已经包含专用适配器：

- [tools/jiji262_v1_adapter.py](/F:/my-project/douyin_dome/tools/jiji262_v1_adapter.py:1)

虽然文件名保留了旧命名，但现在适配的是你本地 clone 下来的 `jiji262/douyin-downloader` 当前主分支入口：

- `run.py`
- `config.yml`

适配器会做这些事：

1. 读取 `cookies.txt`
2. 生成临时 `config.yml`
3. 调用 `jiji262` 下载器
4. 把视频放到当前项目的输出目录

## 用法

最简单的启动方式：

```powershell
python main.py
```

默认行为：

- 自动读取 `inputs/urls/douyin_links.txt`
- 自动读取 `inputs/cookies/douyin_cookies.txt`
- 输出到 `demo/`
- 分析品类默认 `general`
- 分析后端和下载后端按 `.env` 配置执行

如果你只是日常测试，优先用这个命令。

### 1. 分析本地视频

```powershell
python main.py analyze ".\inputs\videos\sample.mp4" --workspace demo --genre general --provider bailian
```

### 2. 仅下载抖音视频

```powershell
python main.py download "https://v.douyin.com/xxxxxxxx/" --workspace demo --cookies ".\inputs\cookies\douyin_cookies.txt" --download-provider external
```

### 3. 跑完整链路

```powershell
python main.py run "https://v.douyin.com/xxxxxxxx/" --workspace demo --genre general --provider bailian --cookies ".\inputs\cookies\douyin_cookies.txt" --download-provider external
```

### 4. 批量跑链接文件

```powershell
python main.py batch-run --input ".\inputs\urls\douyin_links.txt" --workspace demo --genre general --provider bailian --cookies ".\inputs\cookies\douyin_cookies.txt" --download-provider external
```

## 输出结果

默认输出在 `demo/`：

- `demo/download-result.json`
- `demo/media-artifacts.json`
- `demo/analysis-result.md`
- `demo/analysis-result.json`

批量模式会额外生成：

- `demo/batch/<case>/...`
- `demo/batch/batch-summary.json`

如果某条失败，会有：

- `batch-error.json`

## 当前状态

当前项目已经验证成功：

- 本地视频分析成功
- 阿里百炼 `qwen3.5-plus` 成功
- `jiji262/douyin-downloader` 成功下载抖音视频
- 完整链路 `download + analyze` 成功

## 注意

- 抖音下载能力会受 cookies、页面结构、风控策略影响
- 当前 `external + jiji262` 比 `yt-dlp` 更稳
- 使用目标视频前，请确认你有合法使用权限，并遵守平台规则与当地法律

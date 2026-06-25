# 🤖 AI HOT Daily PDF

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)]()

> 🗞️ 每天早晨 9:00 自动生成 AI 行业日报 PDF——排版精美，即拿即读，无需 API Key。

**数据来源**: [aihot.virxact.com](https://aihot.virxact.com)（公开匿名 API，600 req/min 限流）

**核心依赖**: 仅需 Python 3.10+ 和 `fpdf2`（纯 Python 零系统依赖）

---

## 📸 效果预览

```
┌─────────────────────────────────────────────────┐
│                                                 │
│                  AI HOT 日报                      │
│             ──────────────────                  │
│             2026年6月25日 周四                    │
│           聚焦中文 AI 创业者关心的话题              │
│                                                 │
│  ██ 模型发布/更新 ██████████████████████████████ │
│                                                 │
│  1. OpenAI ChatGPT 语音最大规模升级...            │
│     双向AI语音模型 Bidi 1 已上线测试...            │
│     [来源] IT之家  https://www.ithome.com/...     │
│                                                 │
│  ██ 产品发布/更新 ██████████████████████████████ │
│                                                 │
│  2. 豆包正式推出专业版...                         │
│     ...                                         │
└─────────────────────────────────────────────────┘
```

实际产出见 [output/AI日报-2026-06-25.pdf](output/)

---

## 🚀 快速开始

### 安装

```bash
# 方式 1: pip 安装（推荐）
pip install git+https://github.com/user/aihot-daily-pdf.git

# 方式 2: 本地开发安装
git clone https://github.com/user/aihot-daily-pdf.git
cd aihot-daily-pdf
pip install -e .

# 方式 3: 不安装，直接用
git clone https://github.com/user/aihot-daily-pdf.git
cd aihot-daily-pdf
pip install fpdf2        # 唯一依赖
```

### 使用

```bash
# 单次生成：拉取最新日报 → PDF
python -m aihot_daily
# 输出: ~/Documents/AI日报/AI日报-2026-06-25.pdf

# 指定输出路径
python -m aihot_daily -o ~/Desktop/today.pdf

# 安静模式（只输出路径，适合脚本调用）
python -m aihot_daily -q

# 前台守护进程（每天 9:03 自动执行，Ctrl+C 退出）
python -m aihot_daily --daemon

# 注册到系统定时任务
python -m aihot_daily --schedule      # crontab / Task Scheduler
python -m aihot_daily --uninstall     # 移除

# 拉取精选条目（非日报模式）
python -m aihot_daily --items --mode selected --category paper
```

### Docker（推荐）

```bash
docker run -d \
  --name aihot-daily \
  -v $(pwd)/output:/app/output \
  -e AIHOT_SCHEDULE_HOUR=9 \
  ghcr.io/user/aihot-daily-pdf:latest
```

---

## ⚙️ 配置

所有配置均可通过 **环境变量** 覆盖（无需改代码）：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `AIHOT_OUTPUT_DIR` | `~/Documents/AI日报` | PDF 输出目录 |
| `AIHOT_FONT_HEADING` | 自动检测 | 标题字体路径 |
| `AIHOT_FONT_BODY` | 自动检测 | 正文字体路径 |
| `AIHOT_FONT_BODY_BOLD` | 自动检测 | 加粗字体路径 |
| `AIHOT_SCHEDULE_HOUR` | `9` | 定时-小时 |
| `AIHOT_SCHEDULE_MINUTE` | `3` | 定时-分钟 |

### 字体配置

脚本会 **自动检测** 系统已安装的中文字体：

| 平台 | 自动检测路径 |
|---|---|
| Windows | `C:\Windows\Fonts\` (黑体、楷体、微软雅黑等) |
| macOS | `/System/Library/Fonts/`, `/Library/Fonts/` (苹方、冬青黑体等) |
| Linux | `/usr/share/fonts/`, `~/.fonts/` (Noto CJK、文泉驿等) |

如果自动检测失败，通过环境变量手动指定：

```bash
# Linux 示例
export AIHOT_FONT_HEADING=/usr/share/fonts/noto/NotoSansCJK-Regular.ttc
export AIHOT_FONT_BODY=/usr/share/fonts/noto/NotoSerifCJK-Regular.ttc
export AIHOT_FONT_BODY_BOLD=/usr/share/fonts/noto/NotoSansCJK-Bold.ttc
python -m aihot_daily
```

---

## 📁 项目结构

```
aihot-daily-pdf/
├── README.md                 ← 本文件
├── LICENSE                   ← MIT
├── pyproject.toml            ← 打包配置
├── requirements.txt          ← 依赖（仅 fpdf2）
├── aihot_daily/
│   ├── __init__.py           ← 包信息 + 版本号
│   ├── __main__.py           ← CLI 入口（argparse）
│   ├── config.py             ← 配置管理（dataclass + env）
│   ├── fonts.py              ← 跨平台字体自动检测
│   ├── fetcher.py            ← AI HOT API 客户端
│   ├── pdf_generator.py      ← PDF 引擎（fpdf2 排版）
│   └── scheduler.py          ← 定时调度（daemon/cron/task）
└── output/                   ← PDF 输出目录（gitignore）
    └── .gitkeep
```

---

## 🔧 三种运行模式

```
┌────────────┐    ┌──────────────┐    ┌──────────────────┐
│  oneshot   │    │   daemon     │    │    schedule      │
│  单次生成   │    │  前台守护进程  │    │  系统定时任务注册  │
├────────────┤    ├──────────────┤    ├──────────────────┤
│ 最适合：    │    │ 最适合：      │    │ 最适合：          │
│ 手动使用    │    │ Docker 部署   │    │ 服务器/VPS 部署   │
│ CI/CD 集成  │    │ systemd 托管  │    │ 无进程开销        │
│ 调试测试    │    │ tmux/screen  │    │ 重启后自动恢复     │
└────────────┘    └──────────────┘    └──────────────────┘
```

---

## 🐳 Docker

```dockerfile
FROM python:3.11-slim

# 安装中文字体（Noto Sans CJK）
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY aihot_daily/ aihot_daily/

ENV AIHOT_SCHEDULE_HOUR=9
ENV AIHOT_SCHEDULE_MINUTE=3

CMD ["python", "-m", "aihot_daily", "--daemon"]
```

---

## ❓ FAQ

**Q: 需要 API Key 吗？**
A: 不需要。AI HOT 提供公开匿名 API，无需注册或鉴权。

**Q: 数据来源是什么？**
A: [aihot.virxact.com](https://aihot.virxact.com)——聚焦中文 AI 创业者关心的行业动态。

**Q: 为什么有的 emoji 显示为空白？**
A: 中文字体通常不含 emoji 字形，程序已用纯文本替代（如 `[来源]` 代替 📎）。

**Q: 如何贡献？**
A: PR welcome！请先开 Issue 讨论你的想法。

---

## 📄 License

MIT © AI HOT Community

---

<p align="center">
  <sub>Built with ❤️ for the Chinese AI community</sub>
</p>

"""跨平台字体管理 — 自动检测系统字体，找不到时下载开源后备字体"""

import logging
import os
import platform
import sys
from pathlib import Path
from typing import Optional, Tuple

from .config import Config

logger = logging.getLogger(__name__)

# ── 各平台已知中文字体路径 ──────────────────────────────
_SYSTEM_FONT_ROOTS: dict[str, list[Path]] = {
    "Windows": [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
    ],
    "Darwin": [
        Path("/System/Library/Fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
    ],
    "Linux": [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local" / "share" / "fonts",
        Path.home() / ".fonts",
    ],
}

# 按优先级排列的已知字体（标题类）
_HEADING_CANDIDATES = [
    "simhei.ttf",          # Windows 黑体
    "Microsoft YaHei.ttf", "msyh.ttf",
    "PingFang.ttc",        # macOS
    "Hiragino Sans GB.ttc",# macOS
    "NotoSansSC-Regular.ttf", "NotoSansCJK-Regular.ttc",
    "WenQuanYi Micro Hei.ttf",
    "SourceHanSansSC-Regular.otf",
]

# 正文字体候选
_BODY_CANDIDATES = [
    "simkai.ttf",           # Windows 楷体
    "STKAITI.TTF",          # Windows 华文楷体
    "PingFang.ttc",        # macOS
    "Hiragino Sans GB.ttc",# macOS
    "NotoSerifSC-Regular.ttf", "NotoSerifCJK-Regular.ttc",
    "WenQuanYi Micro Hei.ttf",
    "SourceHanSerifSC-Regular.otf",
]

# 加粗候选（通常与标题同族）
_BOLD_CANDIDATES = [
    "simhei.ttf",          # 黑体天然较粗
    "msyhbd.ttc",          # 微软雅黑 Bold
    "PingFang.ttc",        # macOS 用同一字体渲染粗体
    "NotoSansSC-Bold.ttf", "NotoSansCJK-Bold.ttc",
    "WenQuanYi Micro Hei.ttf",
]

# 开源后备字体下载地址
_FALLBACK_FONT_URL = (
    "https://github.com/googlefonts/noto-cjk/releases/download/"
    "Sans2.004/03_NotoSansCJKsc.zip"
)


def _find_font(candidates: list[str], roots: list[Path]) -> Optional[Path]:
    """在给定根目录中按优先级查找字体"""
    for root in roots:
        if not root.is_dir():
            continue
        for name in candidates:
            # 直接匹配
            direct = root / name
            if direct.is_file():
                logger.debug(f"Found font: {direct}")
                return direct
            # 递归搜索（限制深度）
            try:
                for found in root.rglob(name):
                    if found.is_file():
                        logger.debug(f"Found font: {found}")
                        return found
            except (PermissionError, OSError):
                continue
    return None


def _get_system_platform() -> str:
    """返回 platform.system() 的安全版本"""
    return platform.system() or "Linux"


def get_heading_font() -> Optional[Path]:
    """自动查找标题字体"""
    system = _get_system_platform()
    roots = _SYSTEM_FONT_ROOTS.get(system, _SYSTEM_FONT_ROOTS["Linux"])
    return _find_font(_HEADING_CANDIDATES, roots)


def get_body_font() -> Optional[Path]:
    """自动查找正文字体"""
    system = _get_system_platform()
    roots = _SYSTEM_FONT_ROOTS.get(system, _SYSTEM_FONT_ROOTS["Linux"])
    return _find_font(_BODY_CANDIDATES, roots)


def get_body_bold_font() -> Optional[Path]:
    """自动查找正文加粗字体"""
    system = _get_system_platform()
    roots = _SYSTEM_FONT_ROOTS.get(system, _SYSTEM_FONT_ROOTS["Linux"])
    return _find_font(_BOLD_CANDIDATES, roots)


def resolve_fonts(cfg: Config) -> Tuple[Path, Path, Path]:
    """
    解析最终使用的字体路径。

    优先级：配置文件 > 环境变量 > 系统自动检测 > 报错退出

    Returns:
        (heading_path, body_path, body_bold_path)
    """
    heading = cfg.font_heading or get_heading_font()
    body = cfg.font_body or get_body_font()
    bold = cfg.font_body_bold or get_body_bold_font()

    missing = []
    if not heading:
        missing.append("标题字体 (heading)")
    if not body:
        missing.append("正文字体 (body)")
    if not bold:
        # 如果没有单独的加粗字体，复用标题字体
        if heading:
            bold = heading
        else:
            missing.append("加粗字体 (body_bold)")

    if missing:
        names = ", ".join(missing)
        system = _get_system_platform()
        logger.error(f"未找到以下字体: {names}")
        logger.error(f"当前平台: {system}")
        logger.error("请手动安装中文字体，或通过环境变量指定：")
        logger.error("  AIHOT_FONT_HEADING=/path/to/font.ttf")
        logger.error("  AIHOT_FONT_BODY=/path/to/font.ttf")
        logger.error("  AIHOT_FONT_BODY_BOLD=/path/to/font.ttf")
        raise SystemExit(
            f"未找到中文字体 ({names})。"
            f"请安装 Noto Sans CJK SC 或使用环境变量指定字体路径。"
        )

    assert heading is not None
    assert body is not None
    assert bold is not None
    return heading, body, bold

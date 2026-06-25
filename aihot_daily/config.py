"""配置管理 — 支持配置文件 + 环境变量覆盖"""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# ── 默认值 ────────────────────────────────────────────
def _default_output_dir() -> Path:
    """根据平台返回默认输出目录"""
    if sys.platform == "win32":
        return Path(os.environ.get("USERPROFILE", ".")) / "Documents" / "AI日报"
    elif sys.platform == "darwin":
        return Path.home() / "Documents" / "AI日报"
    else:
        return Path.home() / "Documents" / "AI日报"


@dataclass
class Config:
    """全局配置，所有字段均可通过环境变量 AIHOT_<FIELD> 覆盖"""

    # API
    api_base_url: str = "https://aihot.virxact.com"
    api_daily_path: str = "/api/public/daily"
    api_timeout: int = 20
    user_agent: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36 aihot-daily-pdf/1.0"
    )

    # 输出
    output_dir: Path = field(default_factory=_default_output_dir)
    filename_template: str = "AI日报-{date}.pdf"

    # 字体（None = 自动检测）
    font_heading: Optional[Path] = None   # 标题字体
    font_body: Optional[Path] = None      # 正文字体
    font_body_bold: Optional[Path] = None # 正文加粗

    # 排版
    paper_size: str = "A4"
    body_font_size: float = 10.5
    summary_font_size: float = 8.5

    # 定时（daemon 模式）
    schedule_hour: int = 9
    schedule_minute: int = 3

    def __post_init__(self):
        # 确保 output_dir 是 Path
        if isinstance(self.output_dir, str):
            self.output_dir = Path(self.output_dir)

        # 环境变量覆盖
        for field_name in self.__dataclass_fields__:
            env_key = f"AIHOT_{field_name.upper()}"
            env_val = os.environ.get(env_key)
            if env_val is not None:
                target_type = type(getattr(self, field_name))
                if target_type == Path:
                    setattr(self, field_name, Path(env_val))
                elif target_type == int:
                    setattr(self, field_name, int(env_val))
                else:
                    setattr(self, field_name, env_val)

    @property
    def api_daily_url(self) -> str:
        return f"{self.api_base_url}{self.api_daily_path}"


# 全局单例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置（懒初始化）"""
    global _config
    if _config is None:
        _config = Config()
    return _config


def set_config(cfg: Config) -> None:
    """覆盖全局配置"""
    global _config
    _config = cfg

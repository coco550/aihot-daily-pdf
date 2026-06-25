"""AI HOT API 数据获取模块"""

import json
import logging
import urllib.request
from datetime import datetime, timezone

from .config import get_config

logger = logging.getLogger(__name__)


def fetch_daily_report() -> dict:
    """
    拉取最新 AI HOT 日报 JSON。

    Returns:
        API 响应 JSON dict

    Raises:
        urllib.error.URLError: 网络错误
        json.JSONDecodeError: 数据解析错误
    """
    cfg = get_config()
    url = cfg.api_daily_url

    logger.info(f"Fetching: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": cfg.user_agent},
    )

    with urllib.request.urlopen(req, timeout=cfg.api_timeout) as resp:
        raw = resp.read().decode("utf-8")
        data = json.loads(raw)

    sections = len(data.get("sections", []))
    items = sum(len(s.get("items", [])) for s in data.get("sections", []))
    logger.info(f"Got {sections} sections, {items} items")
    return data


def fetch_items(
    mode: str = "selected",
    category: str | None = None,
    since: str | None = None,
    take: int = 50,
    query: str | None = None,
) -> dict:
    """
    拉取条目列表（非日报模式）。

    Args:
        mode: "selected" 或 "all"
        category: 分类 slug (ai-models, ai-products, industry, paper, tip)
        since: ISO-8601 时间字符串
        take: 返回条数上限 (1-100)
        query: 关键词搜索
    """
    cfg = get_config()
    import urllib.parse

    params = {"mode": mode, "take": str(min(take, 100))}
    if category:
        params["category"] = category
    if since:
        params["since"] = since
    if query:
        params["q"] = query

    qs = urllib.parse.urlencode(params)
    url = f"{cfg.api_base_url}/api/public/items?{qs}"

    logger.info(f"Fetching items: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": cfg.user_agent},
    )

    with urllib.request.urlopen(req, timeout=cfg.api_timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

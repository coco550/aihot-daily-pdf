"""定时调度模块 — 支持三种运行模式：

1. oneshot: 拉取一次，生成 PDF，退出
2. daemon:  前台守护进程，按配置的时间循环
3. schedule: 注册到系统 cron (Linux/macOS) 或 Task Scheduler (Windows)
"""

import logging
import platform
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from .config import get_config

logger = logging.getLogger(__name__)


# ── 模式 1: 单次 ─────────────────────────────────────
# （由 __main__.py 直接调用 fetcher + pdf_generator）


# ── 模式 2: 守护进程 ─────────────────────────────────
def run_daemon() -> None:
    """
    前台守护模式：每天到配置的时间点执行一次。

    适合 Docker / systemd / screen / tmux 等场景。
    按 Ctrl+C 退出。
    """
    cfg = get_config()
    from .fetcher import fetch_daily_report
    from .pdf_generator import generate_pdf

    target_time = (cfg.schedule_hour, cfg.schedule_minute)
    logger.info(
        f"Daemon started. Will run daily at "
        f"{target_time[0]:02d}:{target_time[1]:02d} local time."
    )

    while True:
        now = datetime.now()
        # 计算下一次触发时间
        next_run = now.replace(
            hour=cfg.schedule_hour,
            minute=cfg.schedule_minute,
            second=0,
            microsecond=0,
        )
        if next_run <= now:
            next_run += timedelta(days=1)

        wait_seconds = (next_run - now).total_seconds()
        logger.info(
            f"Next run at {next_run.strftime('%Y-%m-%d %H:%M:%S')} "
            f"(sleeping {wait_seconds:.0f}s)"
        )

        # 分段 sleep（每 60s 检查一次，便于 Ctrl+C）
        while wait_seconds > 0:
            chunk = min(wait_seconds, 60)
            time.sleep(chunk)
            wait_seconds -= chunk

        # 执行
        logger.info("Triggered! Fetching report...")
        try:
            data = fetch_daily_report()
            path = generate_pdf(data)
            logger.info(f"Done: {path}")
        except Exception as e:
            logger.error(f"Failed: {e}", exc_info=True)


# ── 模式 3: 注册系统定时任务 ──────────────────────────
def _get_python_cmd() -> str:
    """获取当前 Python 解释器路径"""
    return sys.executable


def _get_module_cmd() -> str:
    """获取 -m aihot_daily 命令行"""
    return f'"{_get_python_cmd()}" -m aihot_daily'


def install_cron() -> None:
    """
    安装到系统 crontab (Linux/macOS)。

    会添加一行：每天 HH:MM 执行 python -m aihot_daily
    """
    cfg = get_config()
    system = platform.system()

    if system == "Windows":
        _install_windows_task(cfg)
    elif system in ("Linux", "Darwin"):
        _install_unix_cron(cfg)
    else:
        logger.error(f"不支持的操作系统: {system}")
        logger.error("请使用 --daemon 模式代替")
        raise SystemExit(1)


def _install_unix_cron(cfg) -> None:
    """注册 Unix crontab 条目"""
    cmd = _get_module_cmd()
    log_file = Path.home() / ".aihot-daily.log"
    cron_line = (
        f"{cfg.schedule_minute} {cfg.schedule_hour} * * * "
        f"{cmd} >> {log_file} 2>&1"
    )

    # 读取现有 crontab
    try:
        existing = subprocess.check_output(
            ["crontab", "-l"], text=True, stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError:
        existing = ""

    if cron_line in existing:
        logger.info("Cron 条目已存在，跳过安装。")
        return

    new_crontab = existing.rstrip("\n") + "\n" + cron_line + "\n"
    try:
        proc = subprocess.run(
            ["crontab", "-"],
            input=new_crontab,
            text=True,
            capture_output=True,
        )
        if proc.returncode == 0:
            logger.info(f"已注册 crontab: {cron_line}")
        else:
            logger.error(f"crontab 注册失败: {proc.stderr}")
    except FileNotFoundError:
        logger.error("未找到 crontab 命令，请使用 --daemon 模式")


def _install_windows_task(cfg) -> None:
    """注册 Windows Task Scheduler 任务"""
    cmd = _get_module_cmd()
    task_name = "AIHOT_DailyPDF"

    # 检查是否已存在
    check = subprocess.run(
        ["schtasks", "/query", "/tn", task_name],
        capture_output=True, text=True,
    )
    if check.returncode == 0:
        logger.info("Windows 计划任务已存在，先删除再重建...")
        subprocess.run(
            ["schtasks", "/delete", "/tn", task_name, "/f"],
            capture_output=True,
        )

    # 创建新任务
    schedule_time = f"{cfg.schedule_hour:02d}:{cfg.schedule_minute:02d}"
    result = subprocess.run(
        [
            "schtasks", "/create",
            "/tn", task_name,
            "/tr", cmd,
            "/sc", "DAILY",
            "/st", schedule_time,
            "/f",
        ],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        logger.info(
            f"已注册 Windows 计划任务 '{task_name}'，"
            f"每天 {schedule_time} 执行"
        )
    else:
        logger.error(f"计划任务注册失败: {result.stderr}")
        logger.error("请以管理员身份运行，或使用 --daemon 模式")


def uninstall_cron() -> None:
    """移除系统定时任务"""
    system = platform.system()

    if system == "Windows":
        subprocess.run(
            ["schtasks", "/delete", "/tn", "AIHOT_DailyPDF", "/f"],
            capture_output=True,
        )
        logger.info("已删除 Windows 计划任务")
    else:
        try:
            existing = subprocess.check_output(
                ["crontab", "-l"], text=True, stderr=subprocess.DEVNULL
            )
        except subprocess.CalledProcessError:
            logger.info("无需移除：没有 crontab")
            return

        new_lines = [
            line for line in existing.split("\n")
            if "aihot_daily" not in line
        ]
        proc = subprocess.run(
            ["crontab", "-"],
            input="\n".join(new_lines) + "\n",
            text=True, capture_output=True,
        )
        if proc.returncode == 0:
            logger.info("已从 crontab 移除 AI HOT 条目")
        else:
            logger.error(f"移除失败: {proc.stderr}")

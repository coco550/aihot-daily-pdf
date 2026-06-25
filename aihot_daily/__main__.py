"""CLI 入口 — python -m aihot_daily

用法:
    python -m aihot_daily              单次生成最新日报 PDF
    python -m aihot_daily --daemon     前台守护模式，每天定时生成
    python -m aihot_daily --schedule   注册到系统定时任务（cron / Task Scheduler）
    python -m aihot_daily --uninstall  移除系统定时任务
    python -m aihot_daily --items      拉取精选条目（非日报模式）
    python -m aihot_daily --version    显示版本

环境变量:
    AIHOT_OUTPUT_DIR           PDF 输出目录
    AIHOT_FONT_HEADING         标题字体路径
    AIHOT_FONT_BODY            正文字体路径
    AIHOT_FONT_BODY_BOLD       加粗字体路径
    AIHOT_SCHEDULE_HOUR        定时-小时（默认 9）
    AIHOT_SCHEDULE_MINUTE      定时-分钟（默认 3）
"""

import argparse
import logging
import sys

from . import __version__


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="aihot-daily",
        description="AI HOT 日报 PDF 生成器 — 每天自动生成排版精美的中文 AI 行业日报",
    )
    parser.add_argument(
        "--version", action="version",
        version=f"aihot-daily v{__version__}",
    )
    parser.add_argument(
        "--daemon", action="store_true",
        help="前台守护模式：每天定时拉取并生成 PDF",
    )
    parser.add_argument(
        "--schedule", action="store_true",
        help="注册到系统定时任务（crontab / Task Scheduler）",
    )
    parser.add_argument(
        "--uninstall", action="store_true",
        help="移除系统定时任务",
    )
    parser.add_argument(
        "--output", "-o", type=str, default=None,
        help="指定 PDF 输出路径（默认自动命名到输出目录）",
    )
    parser.add_argument(
        "--quiet", "-q", action="store_true",
        help="安静模式，仅输出 PDF 路径",
    )
    parser.add_argument(
        "--items", action="store_true",
        help="拉取精选条目而非日报（可配合 --mode, --category, --since）",
    )
    parser.add_argument("--mode", type=str, default="selected",
                        choices=["selected", "all"])
    parser.add_argument("--category", type=str, default=None)
    parser.add_argument("--since", type=str, default=None)
    parser.add_argument("--take", type=int, default=50)

    args = parser.parse_args(argv)

    # 日志设置
    log_level = logging.WARNING if args.quiet else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger("aihot_daily")

    # ── 路由 ────────────────────────────────────────
    if args.schedule:
        from .scheduler import install_cron
        install_cron()
        return

    if args.uninstall:
        from .scheduler import uninstall_cron
        uninstall_cron()
        return

    if args.daemon:
        from .scheduler import run_daemon
        try:
            run_daemon()
        except KeyboardInterrupt:
            logger.info("Daemon stopped.")
        return

    # 默认模式：单次生成
    from .config import get_config
    from .fetcher import fetch_daily_report
    from .pdf_generator import generate_pdf

    cfg = get_config()

    if args.output:
        from pathlib import Path
        output_path = Path(args.output)
    else:
        output_path = None

    try:
        if args.items:
            from .fetcher import fetch_items
            data = fetch_items(
                mode=args.mode,
                category=args.category,
                since=args.since,
                take=args.take,
            )
            # 条目模式暂时只打印 JSON（未来可扩展 PDF 生成）
            import json
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            data = fetch_daily_report()
            path = generate_pdf(data, output_path=output_path)

            if args.quiet:
                print(str(path))
            else:
                from .pdf_generator import fmt_date
                date_cn = fmt_date(data.get("date", ""))
                item_count = sum(
                    len(s.get("items", []))
                    for s in data.get("sections", [])
                )
                print("=" * 50)
                print(f"  AI HOT 日报 PDF 已生成")
                print(f"  日期: {date_cn}")
                print(f"  条目: {item_count} 条")
                print(f"  路径: {path}")
                print("=" * 50)
    except Exception as e:
        logger.error(f"生成失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

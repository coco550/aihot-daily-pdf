"""PDF 生成引擎 — 将 AI HOT 日报 JSON 渲染为精美中文 PDF"""

import logging
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

from .config import get_config
from .fonts import resolve_fonts

logger = logging.getLogger(__name__)

# ── 版块配色（RGB 0-255）──────────────────────────────
SECTION_COLORS: dict[str, tuple[int, int, int]] = {
    "模型发布/更新":  (52, 152, 219),
    "产品发布/更新":  (46, 204, 113),
    "行业动态":      (241, 196, 15),
    "论文研究":      (155, 89, 182),
    "技巧与观点":    (230, 126, 34),
}
FALLBACK_COLOR = (100, 100, 100)
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


class AIHotPDF(FPDF):
    """定制 PDF 类：封面 + 彩条版块 + 新闻条目 + 页眉页脚"""

    def __init__(self, heading_font: str, body_font: str, bold_font: str):
        super().__init__("P", "mm", "A4")
        # 注册字体
        self.add_font("H", "", heading_font)   # Heading
        self.add_font("B", "", body_font)      # Body regular
        self.add_font("B", "B", bold_font)     # Body bold
        self.set_auto_page_break(True, 22)

    # ── 页眉 ──────────────────────────────────────
    def header(self):
        if self.page_no() <= 1:
            return
        self.set_font("B", "", 7.5)
        self.set_text_color(150, 150, 150)
        self.cell(0, 5, "AI HOT 日报", align="L")
        self.cell(0, 5, str(self.page_no()), align="R",
                  new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(220, 220, 220)
        self.line(self.l_margin, self.get_y(),
                  self.w - self.r_margin, self.get_y())
        self.ln(4)

    # ── 页脚 ──────────────────────────────────────
    def footer(self):
        self.set_y(-16)
        self.set_font("B", "", 6.5)
        self.set_text_color(170, 170, 170)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.cell(0, 8,
                  f"生成时间: {ts}  |  数据来源: aihot.virxact.com"
                  f"  |  由 AI HOT Daily PDF 自动生成",
                  align="C")

    # ── 封面 ──────────────────────────────────────
    def title_page(self, date_cn: str):
        self.add_page()
        self.ln(35)
        self.set_font("H", "", 34)
        self.set_text_color(25, 25, 25)
        self.cell(0, 14, "AI HOT 日报", align="C",
                  new_x="LMARGIN", new_y="NEXT")
        self.ln(3)
        self.set_draw_color(220, 60, 60)
        self.set_line_width(0.7)
        cx = self.w / 2
        self.line(cx - 28, self.get_y(), cx + 28, self.get_y())
        self.set_line_width(0.2)
        self.ln(8)
        self.set_font("B", "B", 16)
        self.set_text_color(80, 80, 80)
        self.cell(0, 10, date_cn, align="C",
                  new_x="LMARGIN", new_y="NEXT")
        self.ln(6)
        self.set_font("B", "", 9.5)
        self.set_text_color(160, 160, 160)
        self.cell(0, 7, "聚焦中文 AI 创业者关心的话题", align="C")

    # ── 版块标题条 ────────────────────────────────
    def section_block(self, label: str):
        self.ln(5)
        color = SECTION_COLORS.get(label, FALLBACK_COLOR)
        bar_h = 15
        self.set_fill_color(*color)
        self.set_draw_color(*color)
        y0 = self.get_y()
        self.rect(self.l_margin, y0,
                  self.w - self.l_margin - self.r_margin, bar_h, "F")
        self.set_font("H", "", 13)
        self.set_text_color(255, 255, 255)
        self.set_y(y0 + 3)
        self.cell(0, 8, f"    {label}",
                  new_x="LMARGIN", new_y="NEXT")
        self.ln(5)

    # ── 单条新闻 ──────────────────────────────────
    def news_item(self, title: str, summary: str,
                  source_url: str, source_name: str,
                  index: int):
        indent = self.l_margin + 7

        # 序号 + 加粗标题
        self.set_font("B", "B", 10.5)
        self.set_text_color(30, 30, 30)
        self.cell(7, 5.5, f"{index}.", align="R")
        self.multi_cell(self.w - self.r_margin - indent + 7, 5.5,
                        title, new_x="LMARGIN", new_y="NEXT")
        self.ln(0.5)

        # 灰色摘要
        if summary and summary.strip():
            self.set_font("B", "", 8.5)
            self.set_text_color(75, 75, 75)
            self.set_x(indent)
            self.multi_cell(self.w - self.r_margin - indent, 4.8,
                            summary.strip(),
                            new_x="LMARGIN", new_y="NEXT")
            self.ln(0.5)

        # 蓝色来源链接
        self.set_font("B", "", 7)
        self.set_text_color(90, 135, 200)
        self.set_x(indent)
        src = f"[来源] {source_name}"
        if source_url:
            src += f"    {source_url}"
        self.multi_cell(self.w - self.r_margin - indent, 4,
                        src, new_x="LMARGIN", new_y="NEXT")
        self.ln(3.5)


# ── 公开 API ──────────────────────────────────────────

def fmt_date(date_str: str) -> str:
    """2026-06-25 → 2026年6月25日 周四"""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    wd = WEEKDAYS[dt.weekday()]
    return f"{dt.year}年{dt.month}月{dt.day}日 {wd}"


def generate_pdf(data: dict, output_path: Path | None = None) -> Path:
    """
    根据日报 JSON 数据生成 PDF。

    Args:
        data: AI HOT API 返回的日报 JSON
        output_path: 输出路径（None 则使用默认命名规则）

    Returns:
        生成的 PDF 文件路径
    """
    cfg = get_config()

    # 解析字体
    h_font, b_font, bold_font = resolve_fonts(cfg)
    logger.info(f"Heading font: {h_font}")
    logger.info(f"Body font:    {b_font}")
    logger.info(f"Bold font:    {bold_font}")

    # 确保输出目录存在
    cfg.output_dir.mkdir(parents=True, exist_ok=True)

    # 确定输出路径
    date_str = data.get("date", datetime.now().strftime("%Y-%m-%d"))
    if output_path is None:
        filename = cfg.filename_template.format(date=date_str)
        output_path = cfg.output_dir / filename
    output_path = Path(output_path)

    # 构建 PDF
    pdf = AIHotPDF(str(h_font), str(b_font), str(bold_font))

    date_cn = fmt_date(date_str)
    pdf.title_page(date_cn)
    pdf.add_page()

    item_count = 0
    for section in data.get("sections", []):
        items = section.get("items", [])
        if not items:
            continue
        pdf.section_block(section["label"])
        for item in items:
            item_count += 1
            pdf.news_item(
                title=item.get("title", ""),
                summary=item.get("summary", ""),
                source_url=item.get("sourceUrl", ""),
                source_name=item.get("sourceName", ""),
                index=item_count,
            )

    # 落盘
    pdf.output(str(output_path))
    logger.info(f"PDF saved: {output_path} ({item_count} items)")
    return output_path

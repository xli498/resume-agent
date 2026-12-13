"""PDF 导出（学自 ResumeCraftr 的 PyMuPDF 管线）。

ResumeCraftr 用 PyMuPDF 直接排版，无 LaTeX 依赖，输出纯文本可解析 = ATS 友好。
适配中文：Noto Sans SC 字体（/opt/demo/resume/fonts/）。
"""
from __future__ import annotations

import re
from pathlib import Path

FONT_DIR = Path("/opt/demo/resume/fonts")
FONT_REGULAR = str(FONT_DIR / "NotoSansSC-Regular.otf")
FONT_BOLD = str(FONT_DIR / "NotoSansSC-Bold.otf")


def _parse_markdown(md: str) -> list[tuple[str, str]]:
    """Markdown → [(类型, 文本)]，类型: h1/h2/bullet/text。"""
    blocks: list[tuple[str, str]] = []
    for line in md.splitlines():
        line = line.rstrip()
        if not line.strip():
            continue
        # 去 Markdown 标记
        clean = re.sub(r"\*\*(.+?)\*\*", r"\1", line).strip()
        clean = re.sub(r"^#{1,6}\s*", "", clean).strip()
        clean = re.sub(r"^[-*]\s+", "", clean).strip()
        if re.match(r"^#{1}\s", line):
            blocks.append(("h1", clean))
        elif re.match(r"^#{2,3}\s", line):
            blocks.append(("h2", clean))
        elif re.match(r"^[-*]\s", line):
            blocks.append(("bullet", clean))
        else:
            blocks.append(("text", clean))
    return blocks


def _subset_font(font_path: str, text: str) -> bytes:
    """用 fonttools 按文本子集化字体，返回字体字节（几 KB 而非几 MB）。"""
    from fontTools import subset
    from io import BytesIO
    options = subset.Options()
    ss = subset.Subsetter(options)
    ss.populate(text=text)
    font = subset.load_font(font_path, options)
    ss.subset(font)
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()


def verify_pdf(pdf_bytes: bytes, source_text: str = "") -> list[str]:
    """PDF 回归自检：确保导出的 PDF 是 ATS 可解析的。

    学自 Reactive-Resume 的 ats-extraction 测试：自己导出的 PDF 必须拿满分。
    返回问题列表；空列表表示通过。
    """
    import pymupdf
    issues: list[str] = []
    doc = pymupdf.open(stream=pdf_bytes)
    extracted = "".join(page.get_text() for page in doc)
    doc.close()
    if not extracted.strip():
        issues.append("NO_TEXT_LAYER：PDF 无可提取文本")
        return issues
    if "�" in extracted:
        issues.append("REPLACEMENT_CHARACTERS：出现替换字符")
    if source_text:
        src_zh = len(re.findall(r"[\u4e00-\u9fff]", source_text))
        ext_zh = len(re.findall(r"[\u4e00-\u9fff]", extracted))
        if src_zh > 20 and ext_zh < src_zh * 0.5:
            issues.append(f"GARBLED_TEXT：中文丢失（原文{src_zh}字，PDF仅{ext_zh}字）")
    return issues


def render_pdf(markdown_text: str, density: str = "compact") -> bytes:
    """渲染简历 PDF。density: compact（紧凑，默认）/ spacious（疏朗）。
    学自 sadanandpai/resume-builder 的 density 思想。"""
    """渲染简历 PDF，返回字节。"""
    import pymupdf

    # 收集全部字符，子集化字体
    all_text = markdown_text + "• 0123456789.%"
    font_buffers: dict[str, bytes] = {}
    for alias, path in (("sans", FONT_REGULAR), ("sansb", FONT_BOLD)):
        if Path(path).exists():
            try:
                font_buffers[alias] = _subset_font(path, all_text)
            except Exception:
                font_buffers[alias] = Path(path).read_bytes()

    # Use the built-in CJK font when the optional server fonts are absent.
    if not font_buffers:
        font_buffers["sans"] = pymupdf.Font("china-s").buffer
    fonts = {alias: pymupdf.Font(fontbuffer=buf) for alias, buf in font_buffers.items()}

    # 密度设置：compact 0.8 / spacious 1.2（学自 sadanandpai）
    factor = 0.8 if density == "compact" else 1.2
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)  # A4
    margin = int(56 * factor)
    cursor = margin
    max_width = 595 - 2 * margin
    _line_factor = 1.5 * (0.95 if density == "compact" else 1.05)

    def _register(pg) -> None:
        for alias, buf in font_buffers.items():
            pg.insert_font(fontname=alias, fontbuffer=buf)

    _register(page)

    def ensure(extra: float) -> None:
        nonlocal page, cursor
        if cursor + extra < 842 - margin:
            return
        page = doc.new_page(width=595, height=842)
        cursor = margin
        _register(page)

    def write(text: str, size: float, bold: bool = False, indent: float = 0.0,
              gap: float = 4.0, color: tuple[float, float, float] = (0.11, 0.13, 0.16)) -> None:
        nonlocal cursor
        font = "sansb" if bold and "sansb" in fonts else next(iter(fonts))
        # Measure actual advances, including the indent for bullet lines.
        width = 0.0
        chunks = []
        start = 0
        for i, advance in enumerate(fonts[font].char_lengths(text, fontsize=size)):
            if width + advance > max_width - indent - 2 and i > start:
                chunks.append(text[start:i])
                start, width = i, 0.0
            width += advance
        chunks.append(text[start:])
        for chunk in chunks:
            ensure(size * 1.6)
            page.insert_text((margin + indent, cursor), chunk,
                             fontname=font, fontsize=size, color=color)
            cursor += size * _line_factor
        cursor += gap

    for kind, text in _parse_markdown(markdown_text):
        if not text:
            continue
        if kind == "h1":
            write(text, 20, bold=True, gap=6)
        elif kind == "h2":
            cursor += 6
            write(text, 13, bold=True, gap=4, color=(0.07, 0.31, 0.24))
            # 标题下划线
            ensure(2)
            page.draw_line((margin, cursor), (595 - margin, cursor),
                           color=(0.07, 0.31, 0.24), width=1.2)
            cursor += 8
        elif kind == "bullet":
            write("•  " + text, 10.5, indent=12, gap=2)
        else:
            write(text, 10.5, gap=3)

    out = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return bytes(out)

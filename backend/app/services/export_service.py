"""
Spidy AI — Document Export Service
Converts generated Markdown (ATS resumes, corporate invoices, proposals)
into clean, formatted Microsoft Word (.docx) files.
"""
from __future__ import annotations

import io
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

_INLINE_TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
_TABLE_SEP_RE = re.compile(r"^\s*\|?[\s:\-|]+\|?\s*$")


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), hex_color)
    cell._tc.get_or_add_tcPr().append(shading)


def _add_bottom_border(paragraph, hex_color: str = "CBD5E1") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), hex_color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _append_inline_runs(paragraph, text: str, *, base_color: RGBColor | None = None, base_bold: bool = False) -> None:
    cleaned = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    for part in _INLINE_TOKEN_RE.split(cleaned):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
            run.bold = base_bold
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.bold = base_bold
        else:
            run = paragraph.add_run(part)
            run.bold = base_bold
        if base_color is not None:
            run.font.color.rgb = base_color


def _split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _add_markdown_table(doc: Document, table_lines: list[str]) -> None:
    rows = [
        _split_table_row(ln)
        for ln in table_lines
        if not _TABLE_SEP_RE.match(ln)
    ]
    if not rows:
        return

    col_count = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=col_count)
    table.style = "Table Grid"

    for r_idx, row_vals in enumerate(rows):
        is_header = r_idx == 0
        for c_idx in range(col_count):
            cell = table.cell(r_idx, c_idx)
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            if is_header:
                _set_cell_shading(cell, "1E293B")
                _append_inline_runs(
                    p,
                    val,
                    base_color=RGBColor(255, 255, 255),
                    base_bold=True,
                )
            else:
                if r_idx % 2 == 1:
                    _set_cell_shading(cell, "F8FAFC")
                _append_inline_runs(p, val)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def export_markdown_to_docx(
    title: str,
    content: str,
    *,
    task_type: str = "general",
) -> bytes:
    """Render Markdown automation output into a formatted Word (.docx) document."""
    doc = Document()

    margin = Inches(0.6) if task_type == "resume" else Inches(0.75)
    for section in doc.sections:
        section.top_margin = margin
        section.bottom_margin = margin
        section.left_margin = margin
        section.right_margin = margin

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(30, 41, 59)

    lines = content.replace("\r\n", "\n").split("\n")
    if not any(ln.lstrip().startswith("#") for ln in lines[:4]) and title:
        lines.insert(0, f"# {title}")

    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        # Markdown table block
        if "|" in stripped and stripped.startswith("|"):
            table_lines: list[str] = []
            while i < len(lines) and "|" in lines[i].strip():
                table_lines.append(lines[i])
                i += 1
            _add_markdown_table(doc, table_lines)
            continue

        # Horizontal rule
        if stripped in {"---", "***", "___"}:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            _add_bottom_border(p, "CBD5E1")
            i += 1
            continue

        # Headings
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            _append_inline_runs(
                p,
                stripped[2:].strip(),
                base_color=RGBColor(15, 23, 42),
                base_bold=True,
            )
            for run in p.runs:
                run.font.size = Pt(18)
            _add_bottom_border(p, "4F46E5")
            i += 1
            continue

        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            _append_inline_runs(
                p,
                stripped[3:].strip(),
                base_color=RGBColor(30, 41, 59),
                base_bold=True,
            )
            for run in p.runs:
                run.font.size = Pt(12)
            _add_bottom_border(p, "CBD5E1")
            i += 1
            continue

        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            _append_inline_runs(
                p,
                stripped[4:].strip(),
                base_color=RGBColor(51, 65, 85),
                base_bold=True,
            )
            for run in p.runs:
                run.font.size = Pt(11)
            i += 1
            continue

        # Bullet list
        if stripped.startswith(("- ", "* ", "• ")):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            _append_inline_runs(p, stripped[2:].strip())
            i += 1
            continue

        # Normal paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        _append_inline_runs(p, stripped)
        i += 1

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

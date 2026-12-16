"""File exporters: Markdown-ish text to PDF, Word (DOCX), and PowerPoint (PPTX)."""

from __future__ import annotations

import textwrap
from io import BytesIO


def _pdf_escape(value: object) -> str:
    return str(value or "").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrapped_lines(title: str, content: str, width: int = 92) -> list[str]:
    lines = [title.strip() or "Novixa export", ""]
    for raw in (content or "").splitlines():
        text = raw.rstrip()
        if not text:
            lines.append("")
            continue
        prefix = ""
        if text.startswith(("- ", "* ")):
            prefix = "  - "
            text = text[2:]
        lines.extend(textwrap.wrap(text, width=width) or [""])
        if prefix and lines:
            lines[-1] = prefix + lines[-1]
    return lines


def export_pdf(title: str, content: str) -> bytes:
    """Minimal multi-page text PDF (Helvetica), dependency-free."""
    width, height, margin = 612, 792, 72
    lines = _wrapped_lines(title, content)
    per_page = 46
    pages = [lines[index : index + per_page] for index in range(0, len(lines), per_page)]
    pages = pages or [[""]]
    page_ids = [3 + 2 * index for index in range(len(pages))]
    content_ids = [pid + 1 for pid in page_ids]
    font_id = 3 + 2 * len(pages)

    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(f'{pid} 0 R' for pid in page_ids)}] /Count {len(pages)} >>".encode(),
    ]
    for page_lines, _page_id, content_id in zip(pages, page_ids, content_ids, strict=True):
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>"
            ).encode()
        )
        commands = ["BT", "/F1 11 Tf", "14 TL", f"{margin} {height - margin} Td"]
        for index, line in enumerate(page_lines):
            operator = "Tj" if index == 0 else "T* Tj"
            commands.append(f"({_pdf_escape(line)}) {operator}".strip())
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1", errors="replace")
        objects.append(
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"
        )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return bytes(pdf)


def export_docx(title: str, content: str) -> bytes:
    from docx import Document

    document = Document()
    document.add_heading(title.strip() or "Novixa export", level=0)
    for raw in (content or "").splitlines():
        line = raw.rstrip()
        if not line:
            continue
        if line.startswith("### "):
            document.add_heading(line[4:], level=3)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=2)
        elif line.startswith("# "):
            document.add_heading(line[2:], level=1)
        elif line.startswith(("- ", "* ")):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line.startswith(("1. ", "2. ", "3. ")):
            document.add_paragraph(line[3:], style="List Number")
        else:
            document.add_paragraph(line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _slides_from_content(title: str, content: str) -> list[dict]:
    """Split Markdown-ish text into slides: headings start a slide, lines are bullets."""
    slides: list[dict] = []
    current: dict = {"title": title.strip() or "Overview", "bullets": []}
    for raw in (content or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
            if current["bullets"] or current["title"] != title:
                slides.append(current)
            current = {"title": heading or "Untitled", "bullets": []}
            continue
        if line == "---":
            slides.append(current)
            current = {"title": title, "bullets": []}
            continue
        bullet = line[2:] if line.startswith(("- ", "* ")) else line
        current["bullets"].append(bullet)
        if len(current["bullets"]) >= 6:
            slides.append(current)
            current = {"title": f"{title} (continued)", "bullets": []}
    if current["bullets"] or not slides:
        slides.append(current)
    return slides[:40]


def export_pptx(title: str, content: str, slides: list[dict] | None = None) -> bytes:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    prs = Presentation()
    cover = prs.slides.add_slide(prs.slide_layouts[0])
    cover.shapes.title.text = title.strip() or "Novixa presentation"
    cover.placeholders[1].text = "Generated by Novixa AI"

    deck = slides or _slides_from_content(title, content)
    for item in deck:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = str(item.get("title") or "Slide")[:120]
        frame = slide.placeholders[1].text_frame
        frame.word_wrap = True
        bullets = [str(b) for b in (item.get("bullets") or [])][:8] or ["-"]
        for index, bullet in enumerate(bullets):
            paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
            paragraph.text = bullet[:280]
            paragraph.level = 0
            paragraph.font.size = Pt(18)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    buffer = BytesIO()
    prs.save(buffer)
    return buffer.getvalue()


def render_export(
    fmt: str, title: str, content: str, slides: list[dict] | None = None
) -> tuple[bytes, str, str]:
    """Return (bytes, content_type, extension) for a requested format."""
    normalized = (fmt or "pdf").strip().lower()
    if normalized in {"docx", "doc", "word"}:
        return (
            export_docx(title, content),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        )
    if normalized in {"pptx", "ppt", "powerpoint", "slides"}:
        return (
            export_pptx(title, content, slides),
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "pptx",
        )
    return export_pdf(title, content), "application/pdf", "pdf"

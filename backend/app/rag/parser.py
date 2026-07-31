from pathlib import Path

import fitz
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from openpyxl import load_workbook


def parse_document(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".pdf":
        return _parse_pdf(file_path)

    if suffix == ".docx":
        document = DocxDocument(file_path)
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if suffix == ".html":
        html = path.read_text(encoding="utf-8", errors="ignore")
        return BeautifulSoup(html, "html.parser").get_text("\n")

    if suffix == ".htm":
        html = path.read_text(encoding="utf-8", errors="ignore")
        return BeautifulSoup(html, "html.parser").get_text("\n")

    if suffix == ".xlsx":
        wb = load_workbook(file_path, read_only=True, data_only=True)
        lines: list[str] = []
        for sheet in wb.worksheets:
            lines.append(f"Sheet: {sheet.title}")
            for row in sheet.iter_rows(values_only=True):
                values = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                if values:
                    lines.append(" | ".join(values))
        return "\n".join(lines)

    raise ValueError(f"暂不支持的文件格式: {suffix}")


def _parse_pdf(file_path: str) -> str:
    doc = fitz.open(file_path)
    try:
        page_texts: list[str] = []
        total_images = 0
        total_drawings = 0

        for page in doc:
            text = page.get_text("text").strip()
            if text:
                page_texts.append(text)
            total_images += len(page.get_images(full=True))
            total_drawings += len(page.get_drawings())

        content = "\n".join(page_texts).strip()
        if content:
            return content

        if total_images > 0:
            raise ValueError("PDF 未提取到可复制文本，疑似扫描件或图片型 PDF；当前版本未启用 OCR，请上传可复制文本 PDF 或先做 OCR")
        if total_drawings > 0:
            raise ValueError("PDF 未提取到可复制文本，疑似由打印或设计工具生成的矢量 PDF；当前版本未启用 OCR，请上传可复制文本 PDF 或先导出为文本版 PDF")
        raise ValueError("PDF 未提取到可复制文本；请确认文件不是空白、加密或仅包含非文本对象")
    finally:
        doc.close()

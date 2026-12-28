"""Optional local text extraction for trusted, modest-size documents."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

TEXT_LIMIT = 2 * 1024 * 1024
OFFICE_LIMIT = 16 * 1024 * 1024
FORMATS = {".docx", ".pdf"}


class ImportFailure(ValueError):
    pass


def byte_limit(filename):
    return OFFICE_LIMIT if Path(filename).suffix.lower() in FORMATS else TEXT_LIMIT


def _pdf(data):
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data), strict=False)
    if reader.is_encrypted:
        raise ImportFailure("不支持加密 PDF，请提供可直接读取的文件")
    if len(reader.pages) > 500:
        raise ImportFailure("PDF 超过 500 页，请拆分导入")
    for n, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or "").strip()
        if text:
            yield f"# PDF 第 {n} 页\n\n{text}"


def _word(data):
    from docx import Document
    from docx.table import Table

    with ZipFile(BytesIO(data)) as archive:
        files = archive.infolist()
        if len(files) > 2048 or sum(i.file_size for i in files) > 64 * 1024 * 1024:
            raise ImportFailure("DOCX 内文件过多或展开后超过 64 MiB")
    for item in Document(BytesIO(data)).iter_inner_content():
        if isinstance(item, Table):
            for row in item.rows:
                yield " | ".join(cell.text.strip() for cell in row.cells).strip()
        else:
            yield item.text.strip()


def extract(data, filename):
    suffix = Path(filename).suffix.lower()
    if len(data) > byte_limit(filename):
        raise ImportFailure("文件超过 16 MiB" if suffix in FORMATS else "文件超过 2 MiB")
    if suffix == ".doc":
        raise ImportFailure("请先把旧版 .doc 另存为 .docx")
    if suffix not in FORMATS:
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            raise ImportFailure("请提供 UTF-8 Markdown、纯文本、PDF 或 DOCX") from None
    blocks = []
    size = 0
    try:
        extractor = _pdf if suffix == ".pdf" else _word
        for value in extractor(data):
            if not value:
                continue
            size += len(value.encode("utf-8")) + (2 if blocks else 0)
            if size > TEXT_LIMIT:
                raise ImportFailure("提取文本超过 2 MiB，请拆分导入")
            blocks.append(value)
    except ImportFailure:
        raise
    except ImportError:
        raise ImportFailure("PDF 和 DOCX 需要安装可选依赖 jiuliu-knowledge[office]") from None
    except Exception:
        raise ImportFailure("文档解析失败，请检查格式、完整性及是否加密") from None
    if not blocks:
        raise ImportFailure("未提取到正文。扫描件或图片需先在本地完成 OCR")
    return "\n\n".join(blocks)

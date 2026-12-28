"""Real local files built entirely from synthetic text; no fixture downloads."""
import importlib.util
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from jiuliu_knowledge import Library, KnowledgeError


def sample_pdf(*, encrypted=False, blank=False):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject as N

    writer = PdfWriter()
    writer.add_blank_page(400, 500)
    page = writer.add_blank_page(400, 500)
    if not blank:
        font = DictionaryObject({N("/Type"): N("/Font"), N("/Subtype"): N("/Type1"),
                                 N("/BaseFont"): N("/Helvetica")})
        page[N("/Resources")] = DictionaryObject({N("/Font"): DictionaryObject({N("/F1"): font})})
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 30 440 Td (Renewal checklist within 15 days) Tj ET")
        page[N("/Contents")] = stream
    if encrypted:
        writer.encrypt("example")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.kb = Library(":memory:")
        self.addCleanup(self.kb.close)

    def test_without_extras(self):
        with patch.dict(sys.modules, {"pypdf": None, "docx": None}):
            for name in ("example.pdf", "example.DOCX"):
                with self.assertRaisesRegex(KnowledgeError, "office"):
                    self.kb.ingest_bytes("example", b"fake", filename=name)
            self.kb.ingest_bytes("rule", "标签：交接".encode(), filename="rule.md")
            self.assertEqual(self.kb.graph()[0]["target"], "交接")

    def test_invalid_and_oversize(self):
        self.kb.put("rule", "岗位：专员")
        for data, name in [(b"invalid", "a.docx"), (b"legacy", "a.doc"),
                           (b"z" * (16 * 1024 * 1024 + 1), "a.pdf"), (b"data", "")]:
            with self.assertRaises(KnowledgeError):
                self.kb.ingest_bytes("rule", data, filename=name)
        self.assertEqual(self.kb.read("rule"), "岗位：专员")

    @unittest.skipUnless(importlib.util.find_spec("docx"), "requires office extra")
    def test_real_docx(self):
        from docx import Document

        doc = Document()
        doc.add_paragraph("岗位：车队专员")
        doc.add_paragraph("引用：roles")
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "交接材料"
        table.cell(0, 1).text = "上期保单"
        doc.add_paragraph("标签：续保")
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "rules.docx"
            doc.save(file)
            self.assertEqual(self.kb.ingest("rule", file), 1)
        body = self.kb.read("rule")
        self.assertEqual(body, "岗位：车队专员\n\n引用：roles\n\n交接材料 | 上期保单\n\n标签：续保")
        self.assertEqual(self.kb.graph("车队专员")[0]["source"], "rule")
        self.assertEqual(self.kb.search("上期保单")[0]["excerpt"], "交接材料 | 上期保单")

    @unittest.skipUnless(importlib.util.find_spec("pypdf"), "requires office extra")
    def test_real_pdf(self):
        self.kb.ingest_bytes("rule", sample_pdf(), filename="rule.PDF")
        hit = self.kb.search("checklist")[0]
        self.assertEqual(hit["excerpt"], "Renewal checklist within 15 days")
        self.assertIn("PDF 第 2 页", hit["heading_path"])
        self.assertEqual(self.kb.cite(hit["citation"])["excerpt"], hit["excerpt"])
        for data in (sample_pdf(blank=True), sample_pdf(encrypted=True)):
            with self.assertRaises(KnowledgeError):
                self.kb.ingest_bytes("rule", data, filename="rule.PDF")
        self.assertEqual(len(self.kb.history("rule")), 1)

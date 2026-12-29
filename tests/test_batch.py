"""All documents are synthetic. No network, fixtures or shared databases."""
import importlib.util
import json
import sqlite3
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from jiuliu_knowledge import KnowledgeError, Library
from jiuliu_knowledge.batch import import_batch


def entry(name, content, **kwargs):
    data = content.encode("utf-8") if isinstance(content, str) else content
    return dict(filename=name, data=data, **kwargs)


def confirmed(item, row):
    return dict(item, **{key: row[key] for key in ("document", "expected", "source_hash")})


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.kb = Library(":memory:")
        self.addCleanup(self.kb.close)

    def test_purchase_folder_preview_commit_and_evidence(self):
        original = ("\ufeff# 采购制度\r\n\r\n单笔采购达到 5000 元须有两份报价。\r\n\r\n"
                    "公司：青屿办公用品公司\r\n引用：roles\r\n岗位：财务主管\r\n标签：审批\r\n")
        files = [entry("青屿/制度.md", original), entry("青屿/roles.txt", "采购专员负责比价。")]
        before = self.kb.db.total_changes
        rows = import_batch(self.kb, files, preview=True)
        json.dumps(rows)
        self.assertEqual(self.kb.db.total_changes, before)
        self.assertEqual((self.kb.documents(), self.kb.graph(), self.kb.search("采购")), ([], [], []))
        self.assertEqual(rows[0]["tags"], ["审批"])
        self.assertEqual(rows[0]["category"], "管理制度")
        self.assertEqual(rows[0]["relation_count"], 4)
        committed = import_batch(self.kb, [confirmed(f, r) for f, r in zip(files, rows)])
        self.assertEqual([r["status"] for r in committed], ["created", "created"])
        self.assertEqual(self.kb.read("制度"), original)
        self.assertTrue(self.kb.graph(kind="references")[0]["resolved"])
        self.assertEqual(self.kb.search("两份报价")[0]["citation"]["first_line"], 3)
        self.assertEqual({r["target"] for r in rows[0]["relations"]},
                         {r["target"] for r in self.kb.graph("制度")})
        self.assertEqual([r["status"] for r in import_batch(self.kb, files)], ["skipped"] * 2)

    def test_category_is_not_an_edge(self):
        row, = import_batch(self.kb, [entry("采购制度.md", "由财务主管复核。\n\n~~~\n岗位：示例\n~~~")])
        self.assertEqual(row["category"], "管理制度")
        self.assertIn("文件名", row["reason"])
        self.assertEqual(row["relations"], [])
        self.assertEqual(self.kb.graph(), [])

    def test_same_name_in_two_folders_survives_reopen(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "kb.sqlite"
            with Library(path) as kb:
                a, b = import_batch(kb, [entry("一处/制度.md", "一处"), entry("二处/制度.md", "二处")])
                self.assertNotEqual(a["document"], b["document"])
            with Library(path) as kb:
                row, = import_batch(kb, [entry("二处\\制度.md", "二处新制度")])
                self.assertEqual((row["document"], row["version"]), (b["document"], 2))
                self.assertEqual(kb.read(a["document"]), "一处")
                self.assertEqual(kb.read(b["document"]), "二处新制度")

    def test_no_automatic_rollback(self):
        old = entry("采购.md", "岗位：主管")
        new = entry("采购.md", "岗位：经理")
        rows = [import_batch(self.kb, [f])[0] for f in (old, new, old)]
        self.assertEqual([r["status"] for r in rows], ["created", "updated", "skipped"])
        self.assertEqual(rows[2]["version"], 2)
        self.assertEqual(self.kb.graph()[0]["target"], "经理")
        self.assertEqual(self.kb.read("采购", 1), "岗位：主管")
        self.assertEqual(len(self.kb.history("采购")), 2)
        other, = import_batch(self.kb, [entry("历史副本.md", "岗位：主管")])
        self.assertEqual(other["status"], "skipped")
        self.assertEqual(self.kb.documents(), ["采购"])

    def test_dedup_inside_batch_and_same_path_conflicts(self):
        row = entry("前台.md", "来访登记")
        result = import_batch(self.kb, [row, row, entry("副本.md", "来访登记")])
        self.assertEqual([r["status"] for r in result], ["created", "skipped", "skipped"])
        conflicts = import_batch(self.kb, [row, entry("前台.md", "访客登记")])
        self.assertEqual([r["status"] for r in conflicts], ["error", "error"])
        self.assertEqual(self.kb.documents(), ["前台"])
        self.assertEqual(self.kb.read("前台"), "来访登记")

    def test_manual_ids_and_dates_preserved(self):
        self.kb.put("合同", "人工文件")
        row, = import_batch(self.kb, [entry("合同.md", "企业模板")])
        self.assertNotEqual(row["document"], "合同")
        self.assertEqual(self.kb.read("合同"), "人工文件")
        self.kb.put(row["document"], "限定有效期", valid_to="2030-05-01")
        blocked, = import_batch(self.kb, [entry("合同.md", "新版本")])
        self.assertEqual(blocked["status"], "error")
        self.assertEqual(self.kb.read(row["document"]), "限定有效期")

    def test_preview_guard_version_and_content(self):
        import_batch(self.kb, [entry("rule.txt", "v1")])
        item = entry("rule.txt", "v2")
        preview, = import_batch(self.kb, [item], preview=True)
        checked = confirmed(item, preview)
        for change in ({"data": b"new"}, {"document": "other"}, {"expected": True}):
            row, = import_batch(self.kb, [{**checked, **change}])
            self.assertEqual(row["status"], "error")
        self.kb.put("rule", "人工修订")
        row, = import_batch(self.kb, [checked])
        self.assertEqual(row["status"], "error")
        self.assertEqual(self.kb.read("rule"), "人工修订")

    def test_error_rows_are_isolated(self):
        files = [entry("../a.md", "1"), entry("/top.txt", "2"), entry("C:\\top.txt", "3"),
                 entry("x.old", "4"), entry("n.txt", b"\0"), entry("bad.md", b"\xff"),
                 entry("blank.md", "# 只有标题"), entry("a.md", "----\n"),
                 entry("bad.txt", "---\n未闭合"), entry("ok.TXT", "正常文件")]
        rows = import_batch(self.kb, files)
        self.assertEqual([r["status"] for r in rows], ["error"] * 9 + ["created"])
        self.assertEqual(self.kb.documents(), ["ok"])

    def test_input_limits_and_oversize(self):
        with self.assertRaises(KnowledgeError):
            import_batch(self.kb, [entry("a.md", "file")] * 101)
        with self.assertRaises(KnowledgeError):
            import_batch(self.kb, [entry("a.pdf", b"x" * (16 * 1024**2))] * 3)
        row, = import_batch(self.kb, [entry("a.txt", b"x" * (2 * 1024**2 + 1))])
        self.assertEqual(row["status"], "error")
        self.assertEqual(self.kb.documents(), [])

    def test_preview_relation_cap_preserves_committed_graph(self):
        text = "\n".join(f"岗位：负责人{i}" for i in range(75))
        row, = import_batch(self.kb, [entry("a.md", text)])
        self.assertEqual((len(row["relations"]), row["relation_count"]), (50, 75))
        self.assertEqual(len(self.kb.graph()), 75)

    def test_database_failure_is_atomic(self):
        self.kb.db.execute("CREATE TRIGGER stop BEFORE INSERT ON versions WHEN new.document='stop' "
                           "BEGIN SELECT raise(ABORT, '模拟数据库中断'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            import_batch(self.kb, [entry("first.txt", "首次"), entry("stop.txt", "中断")])
        self.assertEqual(self.kb.documents(), [])
        self.assertFalse(self.kb.db.in_transaction)

    def test_no_optional_packages(self):
        with patch.dict(sys.modules, {"pypdf": None, "docx": None}):
            rows = import_batch(self.kb, [entry("a.pdf", b"x"), entry("b.docx", b"x"),
                                         entry("c.txt", "本地可以读取")])
        self.assertEqual([r["status"] for r in rows], ["error", "error", "created"])
        self.assertIn("office", rows[0]["message"])

    @unittest.skipUnless(importlib.util.find_spec("docx") and importlib.util.find_spec("pypdf"),
                         "requires office extra")
    def test_office_original_documents(self):
        from docx import Document
        from test_office import sample_pdf

        doc = Document()
        doc.add_paragraph("岗位：采购专员")
        data = BytesIO()
        doc.save(data)
        rows = import_batch(self.kb, [entry("岗位表.docx", data.getvalue()),
                                     entry("手册.pdf", sample_pdf()),
                                     entry("无文字.pdf", sample_pdf(blank=True))])
        self.assertEqual([r["status"] for r in rows], ["created", "created", "error"])
        self.assertEqual(self.kb.graph()[0]["target"], "采购专员")
        self.assertEqual(self.kb.search("renewal")[0]["citation"]["document"], "手册")

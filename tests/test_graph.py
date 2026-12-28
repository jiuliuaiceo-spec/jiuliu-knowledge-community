"""Graph, schema and local model integration on fictional documents."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from jiuliu_knowledge import KnowledgeError, Library, chat_model, extract_first


OLD = """# 交接

引用：roles
替代：legacy
岗位：车队专员、运营主管
公司：示例车队
标签：续保，交接，交接

提前七天提交。
"""
NEW = "# 简化流程\n\n岗位：值班主管\n\n提前十五天提交。"


class GraphTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "sample.db"
        self.kb = Library(self.db)
        self.addCleanup(self.kb.close)
        self.kb.put("rule", OLD)

    def test_edges_and_reverse_queries(self):
        edges = self.kb.graph("rule", direction="out")
        self.assertEqual(len(edges), 7)
        self.assertEqual({e["kind"] for e in edges},
                         {"references", "supersedes", "company", "role", "tag"})
        for edge in edges:
            self.assertEqual(edge["source"], "rule")
            self.assertEqual(edge["version"], 1)
            self.assertIn(edge["target"], self.kb.cite(edge["citation"])["excerpt"])
            self.assertEqual(edge["resolved"], edge["target_type"] != "document")
        self.assertEqual(self.kb.graph("运营主管", direction="out"), [])
        self.assertEqual(len(self.kb.graph("运营主管", direction="in", kind="role")), 1)
        self.assertEqual(self.kb.graph("rule", direction="in"), [])
        self.assertEqual(len(self.kb.graph(limit=2)), 2)
        self.kb.put("roles", "岗位：车队专员")
        self.assertTrue(self.kb.graph("roles", direction="in")[0]["resolved"])
        self.assertEqual(len(self.kb.graph("车队专员")), 2)
        self.assertFalse(self.kb.graph("legacy")[0]["resolved"])

    def test_commit_restore_and_rebuild(self):
        before = self.kb.graph()
        self.kb.put("rule", NEW, expected=1)
        self.assertEqual(self.kb.graph("roles"), [])
        self.assertEqual(self.kb.graph("值班主管")[0]["version"], 2)
        self.assertIn("roles", self.kb.cite(before[0]["citation"])["excerpt"])
        self.kb.use("rule", 1, expected=2)
        self.assertEqual(self.kb.graph(), before)
        self.kb.db.execute("DROP TABLE graph_edges")
        self.assertEqual(self.kb.rebuild_graph(), 7)
        self.assertEqual(self.kb.graph(), before)
        self.assertEqual(self.kb.read("rule"), OLD)
        self.assertEqual(self.kb.read("rule", 2), NEW)
        with Library(self.db) as other:
            self.assertEqual(other.graph(), before)
            self.assertEqual(other.documents(), ["rule"])

    def test_stale_write_and_tampered_source_do_not_replace_graph(self):
        before = self.kb.graph()
        with self.assertRaises(KnowledgeError):
            self.kb.put("rule", NEW, expected=0)
        self.assertEqual(self.kb.graph(), before)
        self.kb.db.execute("UPDATE versions SET content='edited'")
        with self.assertRaises(KnowledgeError):
            self.kb.rebuild_graph()
        self.assertEqual(self.kb.graph(), before)
        with self.assertRaises(KnowledgeError):
            self.kb.read("rule")

    def test_v1_upgrade(self):
        self.kb.put("rule", NEW)
        self.kb.close()
        # Return the file to the 0.1 schema, with both revisions present.
        db = sqlite3.connect(self.db)
        db.execute("DROP TABLE graph_edges")
        db.execute("PRAGMA user_version=1")
        db.close()
        with Library(self.db) as upgraded:
            self.assertEqual(upgraded.graph()[0]["target"], "值班主管")
            self.assertEqual(len(upgraded.graph()), 1)
            self.assertEqual(upgraded.read("rule", 1), OLD)
            self.assertTrue(upgraded.search("十五天"))

    def test_plain_content_dates_and_metadata(self):
        self.kb.put("新规则", "---\n公司：隐藏\n---\n~~~\n标签：示例\n~~~\n\n"
                    "- 标签: 正文\n引用：无效/编号\n\n普通文字岗位：专员", valid_to="2020-01-01")
        self.assertEqual(self.kb.documents(), ["rule", "新规则"])
        self.assertEqual([e["target"] for e in self.kb.graph("新规则")], ["正文"])
        self.assertFalse(self.kb.search("正文", as_of="2021-01-01"))
        for bad in (dict(kind="invalid"), dict(limit=True), dict(limit=0),
                    dict(node=" "), dict(direction="none")):
            with self.assertRaises(KnowledgeError):
                self.kb.graph(**bad)
        with self.assertRaises(KnowledgeError):
            self.kb.read("missing")

    def test_cli(self):
        def cli(*args):
            result = subprocess.run([sys.executable, "-I", "-B", "-m", "jiuliu_knowledge",
                                     "--db", str(self.db), *args], capture_output=True, check=True)
            return json.loads(result.stdout)
        self.assertEqual(cli("documents")["documents"], ["rule"])
        self.assertEqual(cli("read", "rule", "1")["content"], OLD)
        self.assertEqual(cli("graph", "roles", "--direction", "in")["edges"][0]["source"], "rule")
        self.assertEqual(cli("rebuild-graph")["edge_count"], 7)
        self.assertEqual(cli("ask", "七天")["answer"], "提前七天提交。")


class LocalModelTests(unittest.TestCase):
    def setUp(self):
        self.kb = Library(":memory:")
        self.addCleanup(self.kb.close)
        self.kb.put("rule", OLD)

    def test_hits_cannot_be_rewritten_via_argument(self):
        def local(query, hits):
            self.assertEqual(query, "七天")
            hits[0]["citation"]["version"] = 999
            return "第一条提到七天。"

        result = self.kb.ask("七天", local, limit=1)
        self.assertEqual(result["answer"], "第一条提到七天。")
        self.assertEqual(self.kb.cite(result["hits"][0]["citation"])["excerpt"], "提前七天提交。")
        self.assertEqual(self.kb.ask("七天", extract_first)["answer"], "提前七天提交。")

    def test_no_hits_and_bad_output(self):
        local = Mock()
        self.assertEqual(self.kb.ask("quasar", local), {"answer": None, "hits": []})
        local.assert_not_called()
        for bad in (None, lambda q, h: " "):
            with self.assertRaises(KnowledgeError):
                self.kb.ask("七天", bad)

    def test_injected_chat_protocol(self):
        def local_completion(*, model, messages):
            self.assertEqual(model, "local-demo")
            prompt = json.loads(messages[1]["content"])
            self.assertEqual(prompt["question"], "七天")
            self.assertEqual(prompt["sources"][0]["citation"]["document"], "rule")
            return {"choices": [{"message": {"content": prompt["sources"][0]["text"]}}]}

        result = self.kb.ask("七天", chat_model(local_completion, model="local-demo"))
        self.assertEqual(result["answer"], "提前七天提交。")

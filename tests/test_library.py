"""Run against an installed wheel using python -I -B -m unittest discover -s tests."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jiuliu_knowledge import KnowledgeError, Library


OLD = "# 微光图书角\n\n## 借阅\n\n借阅期限为十四天。\n归还时请在书架旁登记。\n"
NEW = OLD.replace("十四", "二十一")


class CollectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.db = self.folder / "library.sqlite"
        self.kb = Library(self.db)
        self.addCleanup(self.kb.close)

    def test_chinese_query_and_exact_citation(self):
        self.kb.put("书架", OLD)
        hit, = self.kb.search("借阅期限")
        self.assertEqual(hit["match"], "all")
        self.assertEqual(hit["heading_path"], ["微光图书角", "借阅"])
        self.assertEqual(hit["citation"], dict(document="书架", version=1, first_line=5,
                                               last_line=6, source_hash="sha256:" +
                                               hashlib.sha256(OLD.encode()).hexdigest()))
        self.assertEqual(self.kb.cite(hit["citation"])["excerpt"], "\n".join(OLD.splitlines()[4:]))

    def test_relaxed_query(self):
        self.kb.put("reading", OLD)
        hit, = self.kb.search("借阅期限是多少天？")
        self.assertEqual(hit["match"], "relaxed")
        self.assertIn("十四天", hit["excerpt"])

    def test_single_character_and_mixed_language(self):
        self.kb.put("guide", "# Solar Atlas\n\nAtlas2024 观星日记")
        for query in ("星", "atlas2024 观星", "SOLAR", "观星"):
            with self.subTest(query=query):
                self.assertEqual(len(self.kb.search(query)), 1)

    def test_stable_ranking_and_limit(self):
        for key in ("a", "b", "c"):
            self.kb.put(key, "The public garden\n\nThe garden pond")
        results = self.kb.search("garden", limit=10)
        self.assertEqual(len(results), 6)
        self.assertEqual(self.kb.search("garden", limit=3), results[:3])
        self.assertEqual([r["score"] for r in results], sorted((r["score"] for r in results), reverse=True))

    def test_ingest_bom_newlines_front_matter(self):
        file = self.folder / "entry.md"
        raw = "\ufeff---\r\nkey: unpublished\r\n---\r\n# 读书\r\n\r\n摘录内容\r\n".encode()
        file.write_bytes(raw)
        self.kb.ingest("entry", file)
        self.assertEqual(self.kb.search("unpublished"), [])
        hit, = self.kb.search("摘录")
        self.assertEqual(hit["heading_path"], ["读书"])
        self.assertEqual(hit["citation"]["first_line"], 6)
        self.assertEqual(hit["citation"]["source_hash"], "sha256:" + hashlib.sha256(raw).hexdigest())

    def test_version_switch_reopen_and_historical_read(self):
        self.assertEqual(self.kb.put("reading", OLD, expected=0), 1)
        old = self.kb.search("十四")[0]["citation"]
        self.assertEqual(self.kb.put("reading", NEW, expected=1), 2)
        self.assertEqual(self.kb.search("十四"), [])
        self.assertIn("十四", self.kb.cite(old)["excerpt"])
        with Library(self.db) as other:
            self.assertEqual(other.search("二十一")[0]["citation"]["version"], 2)
            other.use("reading", 1, expected=2)
        self.assertEqual(self.kb.search("十四")[0]["citation"], old)
        self.assertEqual(self.kb.search("二十一"), [])
        self.assertEqual(self.kb.put("reading", "全新内容", expected=1), 3)
        self.assertEqual([r["version"] for r in self.kb.history("reading")], [3, 2, 1])

    def test_same_revision_does_not_duplicate(self):
        self.kb.put("reading", OLD)
        self.assertEqual(self.kb.put("reading", OLD, expected=1), 1)
        self.assertEqual(len(self.kb.history("reading")), 1)
        self.assertEqual(self.kb.put("reading", OLD, valid_to="2031-02-01"), 2)

    def test_date_exclusive_end_and_no_implicit_rollback(self):
        self.kb.put("reading", OLD)
        self.kb.put("reading", NEW, valid_from="2030-01-01", valid_to="2030-02-01")
        for day, count in (("2029-12-31", 0), ("2030-01-01", 1), ("2030-01-31", 1), ("2030-02-01", 0)):
            with self.subTest(day=day):
                self.assertEqual(len(self.kb.search("借阅", as_of=day)), count)
                history = self.kb.history("reading", as_of=day)
                self.assertEqual(history[0]["searchable"], bool(count))
                self.assertFalse(history[1]["searchable"])

    def test_incorrect_dates(self):
        for start, end in (("2029-02-29", None), ("20300101", None),
                           ("2030-02-02", "2030-02-01"), ("2030-01-01", "2030-01-01")):
            with self.assertRaises(KnowledgeError):
                self.kb.put("reading", OLD, valid_from=start, valid_to=end)

    def test_compare_current_version(self):
        self.kb.put("reading", OLD)
        with Library(self.db) as other:
            other.put("reading", NEW, expected=1)
        for stale in (0, 1, True):
            with self.assertRaises(KnowledgeError):
                self.kb.put("reading", "修改", expected=stale)
            with self.assertRaises(KnowledgeError):
                self.kb.use("reading", 1, expected=stale)
        self.assertEqual(self.kb.history("reading")[0]["version"], 2)

    def test_failed_update_preserves_index(self):
        self.kb.put("reading", OLD)
        for bad in ("", "# 只有标题\n", "---\nkey: invalid", "\0", "!?"):
            with self.assertRaises(KnowledgeError):
                self.kb.put("reading", bad)
        self.assertEqual(len(self.kb.history("reading")), 1)
        self.assertEqual(self.kb.search("十四")[0]["citation"]["version"], 1)

    def test_invalid_citations(self):
        self.kb.put("reading", OLD)
        citation = self.kb.search("借阅")[0]["citation"]
        for fields in ({"source_hash": "0" * 64}, {"source_hash": None}, {"source_hash": 1},
                       {"version": 2}, {"first_line": 6}, {"last_line": False}, {"document": "other"}):
            with self.assertRaises(KnowledgeError):
                self.kb.cite({**citation, **fields})
        with self.assertRaises(KnowledgeError):
            self.kb.cite({})

    def test_content_check_on_citation_and_restore(self):
        self.kb.put("reading", OLD)
        citation = self.kb.search("借阅")[0]["citation"]
        self.kb.db.execute("UPDATE versions SET content=?", (NEW,))
        with self.assertRaises(KnowledgeError):
            self.kb.cite(citation)
        with self.assertRaises(KnowledgeError):
            self.kb.use("reading", 1, expected=1)

    def test_no_hits_and_invalid_search(self):
        self.kb.put("reading", OLD)
        self.assertEqual(self.kb.search("supernova"), [])
        for query, limit in (("   ", 2), ("!!!!", 2), ("a" * 257, 2), ("x", 0), ("x", 51)):
            with self.assertRaises(KnowledgeError):
                self.kb.search(query, limit=limit)

    def test_invalid_input_size_encoding_and_key(self):
        file = self.folder / "bad.txt"
        for raw in (b"\xff", b"A" * (2 * 1024 * 1024 + 1)):
            file.write_bytes(raw)
            with self.assertRaises(KnowledgeError):
                self.kb.ingest("bad", file)
        with self.assertRaises(KnowledgeError):
            self.kb.put("../bad", "No")
        with self.assertRaises(KnowledgeError):
            self.kb.history("bad")

    def test_other_sqlite_file_untouched(self):
        db = self.folder / "other.sqlite"
        connection = sqlite3.connect(db)
        connection.execute("CREATE TABLE letters(id INT)")
        connection.close()
        before = db.read_bytes()
        with self.assertRaises(KnowledgeError):
            Library(db)
        self.assertEqual(db.read_bytes(), before)

    def test_cli_across_processes(self):
        def call(*args, expected=0):
            p = subprocess.run([sys.executable, "-I", "-B", "-m", "jiuliu_knowledge",
                                "--db", str(self.db), *args], capture_output=True, cwd=self.folder)
            self.assertEqual(p.returncode, expected, p.stderr.decode(errors="replace"))
            return json.loads(p.stdout if expected == 0 else p.stderr)

        file = self.folder / "reading.md"
        file.write_bytes(OLD.encode())
        self.assertEqual(call("add", "reading", str(file))["version"], 1)
        hit, = call("search", "借阅")["hits"]
        self.assertTrue(call("search", "supernova")["insufficient_evidence"])
        self.assertIn("error", call("cite", "reading", "1", "5", "6", "--hash", "bad", expected=2))
        self.assertEqual(call("cite", "reading", "1", "5", "6", "--hash",
                              hit["citation"]["source_hash"])["excerpt"], hit["excerpt"])
        self.assertIn("error", call("add", "reading", str(file), "--expect", "0", expected=2))
        self.assertEqual(call("history", "reading")["versions"][0]["version"], 1)


if __name__ == "__main__":
    unittest.main()

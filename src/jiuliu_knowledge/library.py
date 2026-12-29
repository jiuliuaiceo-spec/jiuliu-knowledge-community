"""An embedded, local document collection. No service or model is required."""
from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from copy import deepcopy
from datetime import date
from pathlib import Path

from . import _graph, _office
from ._core import (effective, embed, fts_document, fts_query, fts_query_relaxed,
                    heading_paths, sha256_hex, verify_source_hash)

MAX_BYTES = _office.TEXT_LIMIT
_APP = 0x4A4B4231
_SCHEMA = (
    """CREATE TABLE versions(
        document TEXT NOT NULL, version INTEGER NOT NULL, source_hash TEXT NOT NULL,
        content TEXT NOT NULL, valid_from TEXT, valid_to TEXT,
        PRIMARY KEY(document, version))""",
    """CREATE TABLE heads(
        document TEXT PRIMARY KEY, version INTEGER NOT NULL,
        FOREIGN KEY(document,version) REFERENCES versions(document,version))""",
    """CREATE VIRTUAL TABLE blocks USING fts5(
        document UNINDEXED, first_line UNINDEXED, last_line UNINDEXED,
        heading UNINDEXED, excerpt UNINDEXED, labels, terms, tokenize='unicode61')""",
)


class KnowledgeError(ValueError):
    """Input or collection state prevented a safe operation."""


def _check(ok, message):
    if not ok:
        raise KnowledgeError(message)


def _doc(key):
    _check(isinstance(key, str) and re.fullmatch(r"[\w][\w.-]{0,79}", key), "文档编号无效")
    return key


def _version(number):
    _check(type(number) is int and 1 <= number < 2**63, "版本号无效")
    return number


def _date(value):
    if value is None:
        return None
    try:
        day = date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise KnowledgeError("日期须为 YYYY-MM-DD") from None
    _check(value == day, "日期须为 YYYY-MM-DD")
    return day


def _lines(text):
    lines = text.splitlines()
    if lines:
        lines[0] = lines[0].removeprefix("\ufeff")
    return lines


def _passages(text):
    """Return paragraph spans in original 1-based line coordinates."""
    lines = _lines(text)
    headings = heading_paths(lines)
    i = 0
    if lines and lines[0].strip() == "---":
        i = next((j + 1 for j in range(1, len(lines)) if lines[j].strip() == "---"), 0)
        _check(i, "开头的元数据未闭合")
    while i < len(lines):
        line = lines[i]
        if not line.strip() or re.match(r"^#{1,6}\s+", line):
            i += 1
            continue
        start = i
        size = 0
        while i < len(lines) and lines[i].strip() and not re.match(r"^#{1,6}\s+", lines[i]):
            if i > start and size + len(lines[i]) > 1200:
                break
            size += len(lines[i]) + 1
            i += 1
        yield start + 1, i, headings[start], "\n".join(lines[start:i])


def _indexed(text):
    # The original bigram tokenizer keeps isolated single characters. Index
    # individual Han characters as well so a one-character query can find a word.
    chars = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]", text)
    return fts_document(text) + " " + " ".join(chars)


class Library:
    """One local collection per SQLite file. Use one connection per thread."""

    def __init__(self, db):
        self.db = sqlite3.connect(str(db), isolation_level=None, timeout=2)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA trusted_schema=OFF")
            app = self.db.execute("PRAGMA application_id").fetchone()[0]
            if not app:
                with self._transaction():
                    _check(self.db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone() is None,
                           "拒绝写入已有的其他数据库")
                    for sql in _SCHEMA:
                        self.db.execute(sql)
                    self.db.execute(f"PRAGMA application_id={_APP}")
                    _graph.ensure_tables(self.db)
                    self.db.execute("PRAGMA user_version=2")
            else:
                schema = self.db.execute("PRAGMA user_version").fetchone()[0]
                _check(app == _APP and schema in (1, 2),
                       "数据库类型或版本不受支持")
                if schema == 1:
                    with self._transaction():
                        self._rebuild()
                        self.db.execute("PRAGMA user_version=2")
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self.db.close()

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def _head(self, key):
        return self.db.execute(
            "SELECT v.* FROM versions v JOIN heads h USING(document,version) WHERE document=?",
            (key,)).fetchone()

    def _get(self, key, version):
        row = self.db.execute(
            "SELECT * FROM versions WHERE document=? AND version=?", (_doc(key), _version(version))
        ).fetchone()
        _check(row, "未找到该文档版本")
        _check(sha256_hex(row["content"]) == row["source_hash"], "版本内容与保存的摘要不符")
        return row

    def _activate(self, key, version, text):
        self.db.execute("DELETE FROM blocks WHERE document=?", (key,))
        count = 0
        for first, last, path, excerpt in _passages(text):
            labels = " ".join(path)
            if not fts_document(excerpt):
                continue
            self.db.execute("INSERT INTO blocks VALUES (?,?,?,?,?,?,?)",
                            (key, first, last, json.dumps(path, ensure_ascii=False), excerpt,
                             _indexed(labels), _indexed(excerpt)))
            count += 1
        _check(count, "没有可索引的正文")
        self.db.execute("INSERT INTO heads VALUES (?,?) ON CONFLICT(document) DO UPDATE "
                        "SET version=excluded.version", (key, version))
        _graph.index(self.db, key, version, _passages(text))

    def put(self, document, content, *, valid_from=None, valid_to=None, expected=None):
        """Append and select a revision. expected=0 means create only."""
        key = _doc(document)
        _check(isinstance(content, str) and "\0" not in content and
               len(content.encode("utf-8")) <= MAX_BYTES, "内容含空字符或超过 2 MiB")
        start, end = _date(valid_from), _date(valid_to)
        _check(not (start and end) or start < end, "失效日必须晚于起始日")
        digest = sha256_hex(content)
        with self._transaction():
            return self._append(key, content, digest, start, end, expected)

    def _append(self, key, content, digest, start, end, expected):
        """Append validated content inside the caller's transaction."""
        head = self._head(key)
        current = head["version"] if head else 0
        if expected is not None:
            _check(type(expected) is int and current == expected, "当前版本已变化")
        if head and (head["source_hash"], head["valid_from"], head["valid_to"]) == (digest, start, end):
            _check(head["content"] == content, "内容校验失败")
            return current
        version = self.db.execute("SELECT coalesce(max(version),0)+1 FROM versions "
                                  "WHERE document=?", (key,)).fetchone()[0]
        self.db.execute("INSERT INTO versions VALUES (?,?,?,?,?,?)",
                        (key, version, digest, content, start, end))
        self._activate(key, version, content)
        return version

    def ingest(self, document, file, **kwargs):
        with Path(file).open("rb") as source:
            raw = source.read(_office.byte_limit(file) + 1)
        return self.ingest_bytes(document, raw, filename=Path(file).name, **kwargs)

    def ingest_bytes(self, document, data, *, filename, **kwargs):
        """Only use filename to choose a parser. Store extracted text, never the binary."""
        _check(isinstance(data, bytes) and isinstance(filename, str) and filename.strip(),
               "请提供文件字节和原文件名")
        try:
            text = _office.extract(data, filename)
        except _office.ImportFailure as exc:
            raise KnowledgeError(str(exc)) from None
        return self.put(document, text, **kwargs)

    def documents(self):
        """All document IDs, including expired or future selections."""
        return [row[0] for row in self.db.execute("SELECT document FROM heads ORDER BY document")]

    def read(self, document, version=None):
        """Read a verified revision as imported text, without filtering by date."""
        if version is None:
            head = self._head(_doc(document))
            _check(head, "未找到文档")
            version = head["version"]
        return self._get(document, version)["content"]

    def _rebuild(self):
        _graph.ensure_tables(self.db)
        self.db.execute("DELETE FROM graph_edges")
        for row in self.db.execute("SELECT document,version FROM heads"):
            key, version = row
            _graph.index(self.db, key, version, _passages(self.read(key, version)))
        return self.db.execute("SELECT count(*) FROM graph_edges").fetchone()[0]

    def rebuild_graph(self):
        """Recreate the graph from selected versions in one atomic write."""
        with self._transaction():
            return self._rebuild()

    def graph(self, node=None, *, direction="both", kind=None, limit=200):
        """Read one-hop declarations in selected versions, regardless of dates."""
        _check(node is None or isinstance(node, str) and 0 < len(node.strip()) <= 120
               and len(node) <= 120 and "\0" not in node, "节点名称无效")
        _check(direction in ("both", "in", "out"), "查询方向应为 both、in 或 out")
        _check(kind is None or kind in _graph.KINDS, "关系类型无效")
        _check(type(limit) is int and 1 <= limit <= 5000, "返回关系数应为 1 到 5000")
        return _graph.query(self.db, node, direction, kind, limit)

    def use(self, document, version, *, expected):
        """Select an archived revision without renumbering or deleting history."""
        with self._transaction():
            row = self._get(document, version)
            _check(self._head(document)["version"] == _version(expected), "当前版本已变化")
            self._activate(document, version, row["content"])
        return version

    def history(self, document, *, as_of=None):
        day = _date(as_of) or date.today().isoformat()
        records = [dict(row) for row in self.db.execute(
            "SELECT v.version,v.source_hash,v.valid_from,v.valid_to,h.version=v.version AS selected "
            "FROM versions v JOIN heads h ON h.document=v.document WHERE v.document=? "
            "ORDER BY v.version DESC", (_doc(document),))]
        _check(records, "未找到文档")
        for record in records:
            record["selected"] = bool(record["selected"])
            record["searchable"] = record["selected"] and effective(record, day)
        return records

    def search(self, query, *, limit=5, as_of=None):
        _check(isinstance(query, str) and query.strip() and len(query) <= 256 and "\0" not in query,
               "查询应为 1 到 256 个可检索字符")
        _check(type(limit) is int and 1 <= limit <= 50, "返回条数应为 1 到 50")
        day = _date(as_of) or date.today().isoformat()
        strict = fts_query(query)
        _check(strict, "查询中没有可检索字符")
        # Different formulations share the same read snapshot, even during a version switch.
        sql = """
            SELECT b.document,b.first_line,b.last_line,b.heading,b.excerpt,h.version,v.source_hash,
                   bm25(blocks,0,0,0,0,0,1.8,1) AS rank_score
            FROM blocks b JOIN heads h ON h.document=b.document
            JOIN versions v ON v.document=h.document AND v.version=h.version
            WHERE blocks MATCH ? AND (v.valid_from IS NULL OR v.valid_from<=?)
                AND (v.valid_to IS NULL OR v.valid_to>?)
            ORDER BY rank_score,b.document,b.first_line LIMIT 150
        """
        self.db.execute("BEGIN")
        try:
            rows = self.db.execute(sql, (strict, day, day)).fetchall()
            method = "all"
            if not rows:
                relaxed = fts_query_relaxed(query)
                if relaxed:
                    rows = self.db.execute(sql, (relaxed, day, day)).fetchall()
                    method = "relaxed"
        finally:
            self.db.rollback()
        vector = embed(query)
        ranked = []
        for rank, row in enumerate(rows):
            path = json.loads(row["heading"])
            passage = row["excerpt"]
            features = embed(" ".join(path + [passage]))
            cosine = sum(x * y for x, y in zip(vector, features))
            score = 0.75 / (1 + 0.12 * rank) + 0.25 * cosine
            ranked.append(dict(score=round(score, 6), match=method, excerpt=passage,
                               heading_path=path, citation=dict(
                                   document=row["document"], version=row["version"],
                                   first_line=row["first_line"], last_line=row["last_line"],
                                   source_hash=row["source_hash"])))
        return sorted(ranked, key=lambda hit: -hit["score"])[:limit]

    def ask(self, query, model, *, limit=5, as_of=None):
        """Invoke a trusted local callable with copies of the selected excerpts."""
        _check(callable(model), "请提供可调用的本地模型")
        hits = self.search(query, limit=limit, as_of=as_of)
        if not hits:
            return {"answer": None, "hits": []}
        answer = model(query, deepcopy(hits))
        _check(isinstance(answer, str) and answer.strip(), "本地模型应返回非空文本")
        return {"answer": answer, "hits": hits}

    def cite(self, citation):
        """Read an exact stored version, including historical or expired versions."""
        _check(isinstance(citation, dict) and all(k in citation for k in
               ("document", "version", "source_hash", "first_line", "last_line")), "引用缺少字段")
        row = self._get(citation["document"], citation["version"])
        _check(isinstance(citation["source_hash"], str) and
               verify_source_hash(citation, row["source_hash"]), "引用摘要不匹配")
        low, high = citation["first_line"], citation["last_line"]
        _check(type(low) is int and type(high) is int, "引用行号无效")
        for first, last, path, excerpt in _passages(row["content"]):
            if (first, last) == (low, high):
                return dict(excerpt=excerpt, heading_path=path, citation=citation.copy())
        raise KnowledgeError("引用行不对应完整段落")

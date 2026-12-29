"""Local file batches. Documents keep their original, directly citable text."""
from __future__ import annotations

import re
import unicodedata
from pathlib import PurePosixPath

from . import _graph, _office
from ._core import fts_document, sha256_hex
from .library import KnowledgeError, _check, _doc, _passages

MAX_FILES = 100
MAX_BYTES = 32 * 1024 * 1024
_EXTENSIONS = {".md", ".markdown", ".txt", ".pdf", ".docx"}
_RULES = (
    ("岗位职责", ("岗位", "职责", "分工", "组织架构")),
    ("合同模板", ("合同", "协议", "范本")),
    ("产品资料", ("产品", "说明书", "规格")),
    ("操作规程", ("操作", "流程", "规程", "指南", "SOP")),
    ("管理制度", ("制度", "规定", "办法", "政策", "审批")),
    ("业务记录", ("日报", "月报", "台账", "记录", "清单")),
)


def _path(filename):
    _check(isinstance(filename, str) and 0 < len(filename) <= 512, "请提供相对路径或文件名")
    name = unicodedata.normalize("NFC", filename.replace("\\", "/"))
    _check(not re.search(r"[:\x00-\x1f\x7f\ud800-\udfff]", name)
           and all(part.strip() not in {"", ".", ".."} for part in name.split("/")),
           "请选择相对路径，不要提交绝对路径或上级目录")
    return name


def _metadata(name, text):
    _check("\0" not in text, "请使用不含空字符的 UTF-8 文本")
    _check(any(fts_document(body) for _, _, _, body in _passages(text)), "没有可索引的正文")
    heading = next((line.strip() for line in text[:1024].lstrip("\ufeff").splitlines()
                    if line.strip() and line.strip() != "---"), "")[:96]
    category, reason = "其他资料", "文件名和首行未匹配分类关键词"
    for label, value in [("首行", heading), ("文件名", PurePosixPath(name).stem)]:
        hit = next(((kind, word) for kind, words in _RULES for word in words if word in value), None)
        if hit:
            category, reason = hit[0], f"{label}含“{hit[1]}”"
            break

    # The same explicit facts as Library.graph. Limit only the preview payload.
    relations = []
    count = 0
    for kind, target, first, last in _graph.edges(_passages(text)):
        count += 1
        if count <= 50:
            relations.append(dict(kind=kind, target=target, first_line=first, last_line=last))
    tags = sorted({r["target"] for r in relations if r["kind"] == "tag"})
    return dict(category=category, reason=reason, tags=tags,
                relations=relations, relation_count=count, source_hash=sha256_hex(text))


def _identify(db, name, reserved):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='batch_sources'").fetchone():
        row = db.execute("SELECT document FROM batch_sources WHERE path=?", (name,)).fetchone()
        if row:
            return row[0]
    # Never claim an existing manual document, even when its ID equals the filename.
    stem = re.sub(r"[^\w.-]+", "-", PurePosixPath(name).stem).strip(".-")[:60] or "doc"
    for key in (stem, f"{stem}-{sha256_hex(name)[-16:]}"):
        if key not in reserved and not db.execute(
                "SELECT 1 FROM heads WHERE document=?", (key,)).fetchone():
            return key
    raise KnowledgeError("自动编号冲突，请更改文件名")


def _apply(kb, item, row, text, reserved, seen, preview):
    db = kb.db
    name, digest = row["filename"], row["source_hash"]
    key = _doc(_identify(db, name, reserved))
    head = kb._head(key)
    current = head["version"] if head else 0
    row.update(document=key, version=current, expected=current)
    if "expected" in item or "document" in item:
        _check(type(item.get("expected")) is int and item["expected"] == current
               and item.get("document") == key, "预览后编号或版本已变化，请重新预览")
    if "source_hash" in item:
        _check(item["source_hash"] == digest, "文件内容已变化，请重新预览")

    duplicate = db.execute(
        "SELECT document,version FROM versions WHERE source_hash=? "
        "ORDER BY document=? DESC,version DESC LIMIT 1", (digest, key)).fetchone()
    if duplicate or digest in seen:
        other, number = duplicate or seen[digest]
        if not current:
            row.update(document=other, version=number)
        old = other == key and number != current
        row.update(status="skipped", message=(f"已保留当前版本，历史第 {number} 版未恢复" if old
                                            else f"内容与 {other} 第 {number} 版相同，已跳过"))
        return

    _check(not head or not (head["valid_from"] or head["valid_to"]),
           "已有生效日期，请在版本管理中核对有效期后更新")
    number = db.execute("SELECT coalesce(max(version),0)+1 FROM versions WHERE document=?",
                        (key,)).fetchone()[0]
    if not preview:
        db.execute("SAVEPOINT batch_file")
        try:
            number = kb._append(key, text, digest, None, None, current)
            if not head:
                db.execute("INSERT INTO batch_sources(path,document) VALUES (?,?)", (name, key))
        except BaseException:
            db.execute("ROLLBACK TO batch_file")
            raise
        finally:
            db.execute("RELEASE batch_file")
    seen[digest] = (key, number)
    reserved.add(key)
    operation = "更新" if current else "新增"
    row.update(status="updated" if current else "created", version=number,
               message=f"{'将' if preview else '已'}{operation}为第 {number} 版")


def import_batch(kb, files, *, preview=False):
    """Preview or import ordered dicts with a relative filename and bytes in data.

    To confirm a preview safely, return document, expected and source_hash for
    each accepted item. Errors on individual files do not cancel valid files.
    A fatal database error rolls back the whole batch.
    """
    _check(type(preview) is bool, "预览标记必须是布尔值")
    _check(isinstance(files, list) and 0 < len(files) <= MAX_FILES, "每批请选择 1 到 100 个文件")
    _check(sum(len(f["data"]) for f in files if isinstance(f, dict)
               and isinstance(f.get("data"), bytes)) <= MAX_BYTES, "单批原始文件合计不能超过 32 MiB")
    results, prepared, paths = [], [], {}
    total = 0
    for item in files:
        row = dict(filename="", document="", version=0, expected=0, status="error",
                   message="", tags=[], relations=[], relation_count=0, category="", reason="", source_hash="")
        results.append(row)
        try:
            _check(isinstance(item, dict) and isinstance(item.get("data"), bytes), "缺少文件字节")
            name = row["filename"] = _path(item.get("filename"))
            ext = PurePosixPath(name).suffix.lower()
            _check(ext != ".doc", "请先把旧版 .doc 另存为 .docx")
            _check(ext in _EXTENSIONS, "仅支持 Markdown、TXT、DOCX 和文字型 PDF")
            text = _office.extract(item["data"], name)
            total += len(text.encode("utf-8"))
            _check(total <= MAX_BYTES, "单批提取正文合计不能超过 32 MiB，请拆分导入")
            row.update(_metadata(name, text))
            if name in paths:
                first = paths[name]
                if first["source_hash"] == row["source_hash"] and not first["message"]:
                    row.update(status="skipped", message="同批重复文件，已跳过")
                else:
                    row["message"] = first["message"] = "同一路径存在不同内容，请保留一份后重试"
                continue
            paths[name] = row
            prepared.append((item, row, text))
        except (KnowledgeError, _office.ImportFailure) as exc:
            row["message"] = str(exc)

    if not prepared:
        return results
    db = kb.db
    db.execute("BEGIN" if preview else "BEGIN IMMEDIATE")
    try:
        if not preview:
            db.execute("CREATE TABLE IF NOT EXISTS batch_sources("
                       "path TEXT PRIMARY KEY, document TEXT UNIQUE NOT NULL REFERENCES heads(document))")
            db.execute("CREATE INDEX IF NOT EXISTS batch_hash ON versions(source_hash)")
        reserved, seen = set(), {}
        for item, row, text in prepared:
            if row["message"]:
                continue
            try:
                _apply(kb, item, row, text, reserved, seen, preview)
            except KnowledgeError as exc:
                row["message"] = str(exc)
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return results

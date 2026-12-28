"""One-hop projections from explicit lines in selected document bodies."""
import re

TYPES = {"引用": "references", "替代": "supersedes", "岗位": "role",
         "公司": "company", "标签": "tag"}
KINDS = tuple(TYPES.values())
_DOC = re.compile(r"[\w][\w.-]{0,79}")
_FIELD = re.compile(r"(?:[-*+]\s+)?(引用|替代|岗位|公司|标签)\s*[:：]\s*(.+)")
_SPLIT = re.compile(r"[,，、;；]")
_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS graph_edges(
        source TEXT NOT NULL, version INTEGER NOT NULL, kind TEXT NOT NULL,
        target TEXT NOT NULL, first_line INTEGER NOT NULL, last_line INTEGER NOT NULL,
        PRIMARY KEY(source,kind,target,first_line),
        FOREIGN KEY(source,version) REFERENCES versions(document,version))""",
    "CREATE INDEX IF NOT EXISTS graph_target ON graph_edges(target,kind)",
)


def ensure_tables(db):
    for sql in _SCHEMA:
        db.execute(sql)


def edges(passages):
    # Only explicit declarations inside citable body paragraphs become facts.
    fence = None
    for first, last, _, text in passages:
        seen = set()
        for line in text.splitlines():
            line = line.strip()
            if fence:
                if line.startswith(fence) and not line.rstrip(fence[0]):
                    fence = None
                continue
            marker = re.match(r"^(\x60{3,}|~{3,})", line)
            if marker:
                fence = marker[1]
                continue
            field = _FIELD.fullmatch(line)
            if not field:
                continue
            kind = TYPES[field[1]]
            for obj in _SPLIT.split(field[2]):
                name = obj.strip()
                if not name or len(name) > 120 or (kind, name) in seen:
                    continue
                if kind in ("references", "supersedes") and not _DOC.fullmatch(name):
                    continue
                seen.add((kind, name))
                yield kind, name, first, last


def index(db, key, version, passages):
    db.execute("DELETE FROM graph_edges WHERE source=?", (key,))
    db.executemany("INSERT INTO graph_edges VALUES (?,?,?,?,?,?)",
                   ((key, version, *edge) for edge in edges(passages)))


def query(db, node, direction, kind, limit):
    predicates, args = [], []
    if node is not None:
        side = {"out": "e.source=?", "in": "e.target=?",
                "both": "(e.source=? OR e.target=?)"}[direction]
        predicates.append(side)
        args.extend([node] * side.count("?"))
    if kind is not None:
        predicates.append("e.kind=?")
        args.append(kind)
    where = " AND ".join(predicates) or "1"
    rows = db.execute(f"""
        SELECT e.*,v.source_hash,h.document IS NOT NULL AS target_found
        FROM graph_edges e
        JOIN heads s ON s.document=e.source AND s.version=e.version
        JOIN versions v ON v.document=e.source AND v.version=e.version
        LEFT JOIN heads h ON h.document=e.target
        WHERE {where}
        ORDER BY e.source,e.first_line,e.kind,e.target LIMIT ?
        """, (*args, limit))
    result = []
    for row in rows:
        target_type = "document" if row["kind"] in ("references", "supersedes") else row["kind"]
        citation = dict(document=row["source"], version=row["version"],
                        first_line=row["first_line"], last_line=row["last_line"],
                        source_hash=row["source_hash"])
        result.append(dict(source=row["source"], version=row["version"], kind=row["kind"],
                           target=row["target"], target_type=target_type,
                           resolved=target_type != "document" or bool(row["target_found"]),
                           citation=citation))
    return result

"""Compare literal search and document retrieval on the same fictional handbook."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from jiuliu_knowledge import Library

DOCUMENTS = {
    "reading": "# 微光图书角\n\n## 借阅\n\n借阅期限为十四天。\n归还时请在书架旁登记。\n",
    "hours": "# 微光图书角\n\n## 开放时间\n\n每周六上午九点开门。\n",
    "card": "# 微光图书角\n\n## 借阅证\n\n办证时请携带一张照片。\n",
    "donation": "# 微光图书角\n\n## 图书捐赠\n\n捐赠图书请交给值班志愿者。\n",
    "printer": "# 创客工坊\n\n## 设备借用\n\n3D printer requires a reservation.\n",
}

# The final column is the expected source, or None for an unanswered query.
CASES = (
    ("借阅期限", "借阅期限", "reading"),
    ("借阅期限是多少天", "借阅期限", "reading"),
    ("借阅证 照片", "照片", "card"),
    ("开放时间 周六", "周六", "hours"),
    ("PRINTER reservation", "printer", "printer"),
    ("捐赠图书", "捐赠图书", "donation"),
    ("书能借多久", "借阅期限", "reading"),
    ("借阅期限可以延长吗", "借阅期限", None),
    ("停车收费", "停车", None),
)


def literal(query):
    """Whole contiguous string, case-insensitive. No ranking."""
    return [doc for doc, text in DOCUMENTS.items() if query.casefold() in text.casefold()]


def compare(library):
    rows = []
    for query, keyword, expected in CASES:
        hits = library.search(query, limit=1)
        first = hits[0] if hits else None
        rows.append(
            dict(
                query=query,
                expected=expected,
                literal=literal(query),
                keyword=keyword,
                with_keyword=literal(keyword),
                top1=first["citation"]["document"] if first else None,
                match=first["match"] if first else None,
                excerpt=first["excerpt"] if first else None,
            )
        )

    answerable = [row for row in rows if row["expected"] is not None]
    unsupported = [row for row in rows if row["expected"] is None]
    return dict(
        documents=len(DOCUMENTS),
        answerable=len(answerable),
        located=dict(
            literal=sum(row["expected"] in row["literal"] for row in answerable),
            with_keyword=sum(row["expected"] in row["with_keyword"] for row in answerable),
            knowledge_top1=sum(row["expected"] == row["top1"] for row in answerable),
        ),
        unsupported=len(unsupported),
        unsupported_with_a_hit=sum(row["top1"] is not None for row in unsupported),
        cases=rows,
    )


def revise(library):
    query = "借阅期限"
    old = library.search(query, limit=1)[0]
    updated = DOCUMENTS["reading"].replace("十四天", "二十一天")
    library.put("reading", updated, expected=1)
    current = library.search(query, limit=1)[0]
    archived = library.cite(old["citation"])
    library.use("reading", 1, expected=2)
    restored = library.search(query, limit=1)[0]
    if (old["citation"]["version"] != 1 or current["citation"]["version"] != 2
            or "二十一天" not in current["excerpt"] or archived["excerpt"] != old["excerpt"]
            or restored["citation"] != old["citation"]):
        raise RuntimeError("Unexpected version or citation result")
    return dict(
        current_v2=current["excerpt"],
        old_citation=old["citation"],
        old_quote=archived["excerpt"],
        restored_version=restored["citation"]["version"],
    )


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with TemporaryDirectory() as folder, Library(Path(folder) / "example.sqlite") as library:
        for key, text in DOCUMENTS.items():
            library.put(key, text, expected=0)
        report = compare(library)
        report["version_check"] = revise(library)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

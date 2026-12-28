"""CLI for the local knowledge collection."""
import argparse
import json
import sqlite3
import sys

from . import KnowledgeError, Library, __version__, extract_first
from ._graph import KINDS


def _parser():
    parser = argparse.ArgumentParser(prog="jiuliu-knowledge", description="在本机管理、检索和核对文本版本")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--db", default="knowledge.sqlite", help="SQLite 文件，默认为 knowledge.sqlite")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="导入 UTF-8、PDF 或 DOCX 文件，选中该版本")
    add.add_argument("document")
    add.add_argument("file")
    add.add_argument("--valid-from")
    add.add_argument("--valid-to")
    add.add_argument("--expect", type=int)
    search = commands.add_parser("search", help="检索当前选中且有效的版本")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=5)
    search.add_argument("--as-of")
    ask = commands.add_parser("ask", help="示范本地接口，原样摘录首条命中，不调用生成模型")
    ask.add_argument("query")
    ask.add_argument("--limit", type=int, default=5)
    ask.add_argument("--as-of")
    commands.add_parser("documents", help="列出所有文档编号")
    read = commands.add_parser("read", help="读取导入的正文")
    read.add_argument("document")
    read.add_argument("version", nargs="?", type=int)
    graph = commands.add_parser("graph", help="查看当前选中版本的显式关系，不过滤有效期")
    graph.add_argument("node", nargs="?")
    graph.add_argument("--direction", choices=("in", "out", "both"), default="both")
    graph.add_argument("--kind", choices=KINDS)
    graph.add_argument("--limit", type=int, default=200)
    commands.add_parser("rebuild-graph", help="按当前选中版本重建关系")
    history = commands.add_parser("history", help="查看文档历史")
    history.add_argument("document")
    history.add_argument("--as-of")
    use = commands.add_parser("use", help="切换到已有版本")
    use.add_argument("document")
    use.add_argument("version", type=int)
    use.add_argument("--expect", type=int, required=True)
    cite = commands.add_parser("cite", help="按摘要与行号核对原版本")
    cite.add_argument("document")
    cite.add_argument("version", type=int)
    cite.add_argument("first_line", type=int)
    cite.add_argument("last_line", type=int)
    cite.add_argument("--hash", required=True)
    return parser


def _run(kb, args):
    if args.command == "add":
        return {"version": kb.ingest(args.document, args.file, valid_from=args.valid_from,
                                     valid_to=args.valid_to, expected=args.expect)}
    if args.command == "search":
        hits = kb.search(args.query, limit=args.limit, as_of=args.as_of)
        return {"hits": hits, "insufficient_evidence": not hits}
    if args.command == "ask":
        return {"mode": "first_excerpt", **kb.ask(args.query, extract_first,
                                                  limit=args.limit, as_of=args.as_of)}
    if args.command == "documents":
        return {"documents": kb.documents()}
    if args.command == "read":
        return {"content": kb.read(args.document, args.version)}
    if args.command == "graph":
        return {"edges": kb.graph(args.node, direction=args.direction, kind=args.kind,
                                  limit=args.limit)}
    if args.command == "rebuild-graph":
        return {"edge_count": kb.rebuild_graph()}
    if args.command == "history":
        return {"versions": kb.history(args.document, as_of=args.as_of)}
    if args.command == "use":
        return {"version": kb.use(args.document, args.version, expected=args.expect)}
    return kb.cite(dict(document=args.document, version=args.version, first_line=args.first_line,
                        last_line=args.last_line, source_hash=args.hash))


def main(argv=None):
    args = _parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        with Library(args.db) as kb:
            output = _run(kb, args)
    except (OSError, sqlite3.Error, KnowledgeError, UnicodeError) as error:
        if isinstance(error, KnowledgeError):
            message = str(error)
        elif isinstance(error, sqlite3.Error):
            message = "数据库操作失败，请检查数据库、写入权限和 SQLite FTS5 支持"
        else:
            message = "无法读取文件或编码无效"
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

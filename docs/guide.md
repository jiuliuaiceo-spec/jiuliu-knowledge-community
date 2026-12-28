# LIVING KNOWLEDGE 使用指南

**玖陆AI · 企业记忆系统**　/　LIVING OS · 企业生命系统　/　可追溯知识库社区版

Python 包名为 `jiuliu-knowledge`，导入名为 `jiuliu_knowledge`。

[项目首页](../README.md) · [九条查询实测](field-test.md) · [v0.1.0 下载页](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/tag/v0.1.0)

本文用图书角的两版借阅说明，完整演示建库、检索、修订、回查、切回和冲突处理。只想看对比结果，请先运行 [compare_search.py](../examples/compare_search.py)，它会创建并自动清理临时数据库。

## 1. 安装

准备 Python 3.11 或更高版本、带 FTS5 的 SQLite 和一份可写的本地目录。以下命令使用 `python`。如果系统只提供 `python3` 或 `py -3.11`，创建虚拟环境时请换成可用命令。

```sh
python -m venv .venv
```

Windows PowerShell 激活环境可运行 `.\.venv\Scripts\Activate.ps1`。Linux 和 macOS 可运行 `. .venv/bin/activate`。不方便激活时，直接用 `.\.venv\Scripts\python.exe` 或 `.venv/bin/python` 替代后文的 `python`。

检查 Python 与 SQLite 版本，并在内存里尝试创建一个 FTS5 索引。

```sh
python -c "import sys, sqlite3; print(sys.version, sqlite3.sqlite_version); sqlite3.connect(':memory:').execute('CREATE VIRTUAL TABLE t USING fts5(body)')"
```

到 [Releases](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/tag/v0.1.0) 下载 `jiuliu_knowledge-0.1.0-py3-none-any.whl`，在该文件所在目录运行下列命令。安装时不会查找在线包索引。

```sh
python -m pip install --no-index --no-deps jiuliu_knowledge-0.1.0-py3-none-any.whl
python -m jiuliu_knowledge --version
```

版本应为 `0.1.0`。下文使用的 `python -m jiuliu_knowledge` 与激活虚拟环境后的 `jiuliu-knowledge` 等效。

## 2. 建立第一个文件库

下载 [同版源码 ZIP](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/archive/refs/tags/v0.1.0.zip) 并解压，进入能看到 `examples/` 的根目录。也可以把 [reading-v1.md](../examples/reading-v1.md) 和 [reading-v2.md](../examples/reading-v2.md) 按原名放入自己的 `examples/` 目录。

全程在同一目录执行。请使用新的 `reading.sqlite` 文件。如果已有同名库，给下列所有命令换一个新库名，保留原库。

```sh
python -m jiuliu_knowledge --db reading.sqlite add reading examples/reading-v1.md --expect 0
python -m jiuliu_knowledge --db reading.sqlite search "借阅期限是多少天？" --limit 1
```

第一条命令把文件存为文档 `reading` 的第 1 版。`--expect 0` 要求文档此前不存在。第二条命令返回一段原文。下面是其中一部分字段。

```json
{
  "match": "relaxed",
  "excerpt": "借阅期限为十四天。\n归还时请在书架旁登记。",
  "heading_path": ["微光图书角", "借阅"],
  "citation": {
    "document": "reading",
    "version": 1,
    "first_line": 5,
    "last_line": 6,
    "source_hash": "sha256:ab5bb4dc4e4f65fffad08b9b114c751c86f4d8eb1db90d5c2ec76a997a3fda7f"
  }
}
```

请保存结果中完整的 `hits[0].citation`。换行、空格、编码标记的差异都可能改变原文摘要。若本机摘要和示例不同，后文请用本机第一次检索返回的值。

### 如何判断结果可不可信

| 字段 | 应当怎么读 |
| --- | --- |
| `excerpt` 和 `heading_path` | 先读原段和标题，确认有没有回答问题，特别留意限定条件 |
| `match=all` | 查询词元全部匹配，可能分布在标题和正文中，不要求整句话原样出现 |
| `match=relaxed` | 全词元检索无命中，放宽为部分匹配。相关段落可能缺少关键条件 |
| `score` | 用于同次查询内排序。不同问题之间不要比较分数，也不能据此推断答案正确概率 |
| `insufficient_evidence` | 命令行在没有命中时返回 `true`。即便返回 `false`，仍须读原文判断证据是否足够 |
| `citation` | 按文档编号、版本、完整段落起止行及内容摘要回查，行号从 1 开始且包含两端 |

检索先将中文双字和英文词元送入 SQLite FTS5，也支持单汉字查询。标题词元权重更高。全词元查询没有命中时，程序尝试去掉部分常见疑问词，放宽匹配。最多取 150 条候选，以 BM25 排名和本地哈希向量相似度重排。词面差别很大的同义表达可能落在候选集之外。

## 3. 发布第二版，核对上一版

```sh
python -m jiuliu_knowledge --db reading.sqlite add reading examples/reading-v2.md --expect 1
python -m jiuliu_knowledge --db reading.sqlite search "借阅期限"
python -m jiuliu_knowledge --db reading.sqlite history reading
```

第 2 版把借阅期限改为二十一天。搜索现在命中新版。`history` 中的 `selected` 表示当前选中，`searchable` 表示当前选中且在指定日期有效。版本号从大到小排列，选中的版本可能位于列表中段。

要复核之前的答复，使用第一次保存的完整引用。在示例原始字节未改变时可执行以下命令。

```sh
python -m jiuliu_knowledge --db reading.sqlite cite reading 1 5 6 --hash sha256:ab5bb4dc4e4f65fffad08b9b114c751c86f4d8eb1db90d5c2ec76a997a3fda7f
```

返回“借阅期限为十四天”。回查依赖此数据库中的历史版本，不需要保留同名外部文件。摘要帮助发现内容不一致，不能证明材料的发布人身份或授权状态。

### 看一次冲突如何被拦下

此时当前版本为 2。下面的命令故意仍以 1 为预期版本，模拟另一位编辑者拿着过期副本提交。**此步预期失败，退出码为 2**，提示“当前版本已变化”。

```sh
python -m jiuliu_knowledge --db reading.sqlite add reading examples/reading-v1.md --expect 1
```

遇到此提示先查 `history` 和当前原文，再决定是否写入。若确实要切回历史版本，使用以下命令。

```sh
python -m jiuliu_knowledge --db reading.sqlite use reading 1 --expect 2
python -m jiuliu_knowledge --db reading.sqlite search "十四天"
python -m jiuliu_knowledge --db reading.sqlite history reading
```

现在第 1 版重新参与检索，第 2 版仍留在历史中。需要恢复新版时运行 `python -m jiuliu_knowledge --db reading.sqlite use reading 2 --expect 1`。

## 4. 按日期限制检索

另建一个示例库，给文档设置有效期。

```sh
python -m jiuliu_knowledge --db calendar.sqlite add winter examples/reading-v2.md --expect 0 --valid-from 2030-01-01 --valid-to 2030-02-01
python -m jiuliu_knowledge --db calendar.sqlite search "借阅期限" --as-of 2030-01-31
python -m jiuliu_knowledge --db calendar.sqlite search "借阅期限" --as-of 2030-02-01
python -m jiuliu_knowledge --db calendar.sqlite history winter --as-of 2030-02-01
```

有效期含起始日、不含失效日。1 月 31 日有结果，2 月 1 日无结果。省略 `--as-of` 时按本机当天判断。

**日期筛选只检查当前选中的版本。** 选中新版后，即使查询日期早于其生效日，系统也不会自动检索旧版。历史复核请用原引用。过期文档的完整内容仍保存在文件中，有效期不能替代访问控制。

## 5. 接入 Python 程序

在示例根目录保存以下代码并运行，可观察文件导入、输入冲突和引用校验。为便于重复运行，示例使用内存库。业务程序要持久化时请提供本地数据库路径。

```python
from jiuliu_knowledge import KnowledgeError, Library

with Library(":memory:") as kb:
    kb.ingest("reading", "examples/reading-v1.md", expected=0)
    hits = kb.search("借阅期限", limit=1)
    if not hits:
        raise RuntimeError("缺少支持该问题的资料")
    saved = hits[0]["citation"]
    kb.ingest("reading", "examples/reading-v2.md", expected=1)
    print(kb.cite(saved)["excerpt"])

    try:
        kb.put("reading", "一份过期的修订", expected=1)
    except KnowledgeError as exc:
        print(exc)

    print([(v["version"], v["selected"]) for v in kb.history("reading")])
    kb.use("reading", 1, expected=2)
```

| 接口 | 约定 |
| --- | --- |
| `put(document, content, *, valid_from=None, valid_to=None, expected=None)` | 写 UTF-8 可编码的字符串，返回版本号。内容和生效窗口都与当前版本相同时复用当前版本号 |
| `ingest(document, file, **kwargs)` | 从本地文件导入，其他参数同 `put` |
| `search(query, *, limit=5, as_of=None)` | 返回命中列表。无结果返回空列表，区别于命令行带 `hits` 字段的外层对象 |
| `history(document, *, as_of=None)` | 返回版本、摘要、日期区间和有效状态 |
| `cite(citation)` | 回查指定历史段落，校验原文摘要和段落边界。不要自行拼接行号 |
| `use(document, version, *, expected)` | 按当前版本号校验后切换，返回选中的版本号 |

日期使用 `YYYY-MM-DD` 字符串。`expected` 检查当前所选版本号。省略时写入不检查预期版本，多人修改时请主动提供。若经历“1 → 2 → 1”，当前仍为 1，单凭预期版本号无法检测中间那次切换。

## 6. 输入限制与常见问题

| 看到的情况 | 建议 |
| --- | --- |
| 数据库操作失败 | 检查父目录可写、本机 SQLite 支持 FTS5、文件为本工具新建的库。一个工作线程使用一个连接 |
| 无法读取文件 | 确认路径正确、编码为 UTF-8，每份不超过 2 MiB。PDF、扫描件、网页和 Office 文件需要先转换 |
| 文档编号无效 | 长度 1–80 个字符。首字符用字母、汉字、数字或下划线，后续还可以用点号、连字符 |
| 没有可索引的正文 | 检查是否只有标题或元数据。段落按空行、标题划分，长段按行拆分，开头由两行 `---` 包围的元数据不参与检索 |
| 内容找不到 | 先确认当前版本和有效期。再使用原文词汇，避免只给同义改写。查询长度上限 256 个字符，`--limit` 为 1–50，默认 5 |
| 引用摘要不匹配 | 检查是否使用同一库、同一版本和检索时的完整摘要。不要用新版摘要替换旧引用 |
| 想撤销写入 | 先核对历史，用 `use` 切回。它不会删除任何版本，不能用于清除敏感资料 |

数据库包含历史全文。请使用可信的本地磁盘和文件权限，备份时先让所有写入方关闭连接并核对备份可读。不要将敏感数据库随代码公开。命令行命中和空结果均以 UTF-8 JSON 输出。输入错误、版本冲突等通常返回退出码 2。

## 7. 复现测试与构建

安装同版 wheel 后，从源码根目录执行以下命令。

```sh
python -I -B -m unittest discover -s tests -p "test_*.py" -v
python examples/compare_search.py
```

要从源码构建，可使用具备相匹配 `uv_build` 后端的 uv。构建环境与运行环境分开，运行时只使用 Python 标准库。

```sh
uv build --offline --no-python-downloads --out-dir dist
```

构建产物在 `dist/` 下。离线构建前请按 `pyproject.toml` 备好工具。离线使用现成 wheel 无需安装 uv。

![LIVING KNOWLEDGE · 玖陆AI · 企业记忆系统](docs/header.svg)

# LIVING KNOWLEDGE · 玖陆AI 企业记忆系统

LIVING OS · 企业生命系统　/　知识库 V2 · 可追溯知识库社区版

`jiuliu-knowledge`　·　Python 3.11+　·　SQLite FTS5　·　Apache-2.0

[下载安装包](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/tag/v0.1.0) · [使用指南](docs/guide.md) · [九条查询实测](docs/field-test.md) · [运行对比脚本](examples/compare_search.py)

借阅规则从十四天改成二十一天。今天搜索，应该看到二十一天。上周发给读者的答复写着十四天，今天还能找回当时的原文吗？

**LIVING KNOWLEDGE 让检索结果带着出处走。** 每条命中都附有文档编号、版本、原文行号和内容摘要。把这份引用和答复一起保存，日后即使文档已修订，也能从同一数据库中取回原段落。

这里的“企业记忆”指团队主动收录的制度、手册和技术文档，以及修订前后可核对的版本。单个 Agent 的对话记忆往往服务于一段会话。需要让同事或另一个 Agent 复核判断时，可以把当时保存的引用交给有权访问同一数据库的人，双方对照同一段原文。

社区版提供本地的文档存取与检索能力。由人或应用显式写入资料、保存引用。它不会自动采集对话、推断决策理由或自主学习。检索与回查无需模型账号或第三方 Python 运行依赖。

## 一分钟看见新旧版本

建议在新建的虚拟环境中运行。已离线下载 wheel 的读者可将下面的网址换成本地文件路径。

```sh
python -m pip install --no-index --no-deps https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.1.0/jiuliu_knowledge-0.1.0-py3-none-any.whl
python -m jiuliu_knowledge --version
```

把下列代码保存为 UTF-8 文件 `demo.py`，执行 `python demo.py`。示例仅用内存，重复执行也从空库开始。

```python
from jiuliu_knowledge import Library

with Library(":memory:") as kb:
    kb.put("reading", "# 借阅\n\n借阅期限为十四天。", expected=0)
    first = kb.search("借阅期限", limit=1)[0]
    citation = first["citation"]

    kb.put("reading", "# 借阅\n\n借阅期限为二十一天。", expected=1)
    print("当前规则", kb.search("借阅期限", limit=1)[0]["excerpt"])
    print("旧引用", kb.cite(citation)["excerpt"])
    print("引用位置", citation["document"], citation["version"], citation["first_line"])
```

预期输出如下。

```text
当前规则 借阅期限为二十一天。
旧引用 借阅期限为十四天。
引用位置 reading 1 3
```

要把数据留到下次使用，把内存库换为文件路径，例如 `Library("team.sqlite")`。首次写入可用 `expected=0` 防止覆盖同名文档。再次更新前请先读当前版本。

## 它能帮你做什么

| 场景 | 操作 | 能得到什么 |
| --- | --- | --- |
| 只记得标题和正文里的几个词 | 搜索“借阅证 照片” | 可同时使用标题和正文定位同一段，返回标题路径和原文 |
| 给问答工具补上出处 | 保存完整的 `citation`，随后调用 `cite` | 按段落回查指定版本，核对行号和 SHA-256 摘要 |
| 两个人同时修订手册 | 在写入时声明预期版本 | 发现当前版本已变化时拒绝本次写入，便于重新核对 |
| 新规则有生效窗口 | 设定 `valid_from`、`valid_to` | 检索按日期过滤当前所选版本，旧引用仍可回查 |
| 新稿有误 | 通过 `history` 核对后用 `use` 切回 | 旧版重新参与检索，新版仍保留在历史中 |

## 用九个问题测一测

下载 [v0.1.0 源码](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/archive/refs/tags/v0.1.0.zip)，解压并进入含 `examples/` 的根目录。在已安装本包的环境中运行下列命令。

```sh
python examples/compare_search.py
```

脚本自带五份虚构材料。七条有答案的问题中，直接查找完整字符串能定位两条，LIVING KNOWLEDGE 首条命中定位六条，事先人工选好关键词能定位七条。另两条没有答案，其中一条仍会返回相关段落。**这些数字描述的是这组例子中的文档定位效果。** [实测文章](docs/field-test.md)列出了每条问题、对照方法、漏检和容易误读的地方。

## 使用边界

- 输入为 UTF-8 Markdown 或纯文本，每份最多 2 MiB。中文双字和英文词元参与索引，候选段落按关键词排名及本地哈希向量相似度重排。
- 命中表示找到相关原文。`relaxed` 表明采用了宽松匹配，需要进一步核实。程序不生成答案，也不保证同义改写能命中。
- 适合可信的单机环境。数据库保留历史原文，文件访问者可能读取旧版和过期版本。请保护数据库及其备份。社区版不含身份认证、租户隔离或外部模型服务。

## 文档与许可

- [从安装到命令行、Python 接口和故障排查](docs/guide.md)
- [借阅期限改了，旧答案如何核对？](docs/field-test.md)
- [Apache License 2.0 全文](LICENSE) · [署名与声明](NOTICE)

## 项目信息

[快速使用与接口](docs/guide.md) · [实测与对比](docs/field-test.md) · [第三方组件说明](THIRD_PARTY.md) · [版本记录](CHANGELOG.md)

Copyright 2026 玖陆智能科技（内蒙古）有限公司

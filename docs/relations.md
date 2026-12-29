# 从岗位找到制度，再核对来源

[LIVING KNOWLEDGE · 玖陆AI 企业记忆系统](../README.md)　/　[基础安装与版本指南](guide.md)　/　[从自己的企业开始](quickstart.md)

一份办法换了复核人，交接时有两个问题。今天哪些制度提到运营主管？上个月岗位调整前，手册写的是谁？

第一层保存导入的文本和每次修订。第二层图谱只记录正文明确声明的关系。一个关系对应一条可回查的引用。丢失关系索引时可从第一层重建。下面只用虚构资料，可在安装基础包后直接运行。

## 按岗位反查与切回

~~~python
from jiuliu_knowledge import Library

old = """# 交接办法

引用：roles
替代：rule_2024
公司：示例车队
岗位：车队专员、运营主管
标签：续保，交接

车队专员提交上期保单，由运营主管复核。"""

with Library(":memory:") as kb:
    kb.put("roles", "岗位：车队专员\n\n负责整理材料。")
    kb.put("rule", old)
    print(kb.documents())                       # ['roles', 'rule']
    print(kb.graph("rule", direction="out", kind="references")[0]["target"])  # roles
    edge, = kb.graph("运营主管", direction="in", kind="role")
    print(edge["source"], edge["version"])      # rule 1
    print(kb.cite(edge["citation"])["excerpt"])
    v2 = kb.put("rule", old.replace("运营主管", "值班主管"), expected=1)
    assert kb.graph("运营主管") == []
    assert "运营主管" in kb.cite(edge["citation"])["excerpt"]
    assert "值班主管" in kb.read("rule")
    assert kb.read("rule", 1) == old
    kb.use("rule", 1, expected=v2)
    print(kb.rebuild_graph())                   # 8，分工表一条，交接办法七条
    assert kb.graph("运营主管") == [edge]
~~~

如果希望在不同进程间查看同一份资料，把示例中的内存库改为一个新的本地文件名，如 `handover.sqlite`。运行上述脚本一次，再执行以下命令。

~~~sh
python -m jiuliu_knowledge --db handover.sqlite documents
python -m jiuliu_knowledge --db handover.sqlite read rule 1
python -m jiuliu_knowledge --db handover.sqlite graph rule --direction out
python -m jiuliu_knowledge --db handover.sqlite graph 运营主管 --direction in --kind role
python -m jiuliu_knowledge --db handover.sqlite rebuild-graph
~~~

### 如何写关系

一行声明一种关系，在正文行首写中文字段名和全角或半角冒号。可在行首加列表符号。多值用逗号、顿号或分号分隔。同一段落内重复的相同关系合为一条。标题、开头的元数据块以及常规围栏代码示例不作为关系来源。解析器按行处理，不解释自然语言或完整的 Markdown 语法。请核对导入后提取的文字和关系，避免把案例中的声明当成当前规则。

| 正文示例 | kind | 指向的节点 |
| --- | --- | --- |
| 引用：roles | references | 已有或待补的文档编号 |
| 替代：rule_2024 | supersedes | 被替代的文档编号 |
| 岗位：运营主管 | role | 岗位名称 |
| 公司：示例车队 | company | 公司名称 |
| 标签：续保、交接 | tag | 两个标签 |

文档编号长 1 至 80 个字符，可含中文、字母、数字及下划线。除首字符外还允许连字符和点。普通实体名最多 120 个字符。超长名称和非法目标编号会跳过。对文档引用，请使用入库时的编号，文件名和标题不会自动匹配。`替代`只记录声明，不会使旧文档失效。要变更同一文件的版本，请用 `put` 或 `use`。

### 如何读关系

`kb.graph(node=None, direction="both", kind=None, limit=200)` 返回一跳关系列表。`out` 查询发出关系的文档，`in` 反查目标，`both` 同时匹配两端。节点按名称精确匹配。遇到同名实体，请结合方向、`kind` 和 `target_type` 判断。未给节点时列出所有符合类型条件的边，最多 5000 条。每项包括以下字段。

- `source`、`version` 指明来源文档和选中版本。
- `kind`、`target`、`target_type` 说明关系、目标名称和类型。类型为 `document`、`role`、`company` 或 `tag`。
- `resolved` 对文档表示目标编号已入库。其他实体记录声明即为真，不能据此断言岗位真实存在、具备权限或已经履职。
- `citation` 保存来源文档、版本、正文起止行及文本摘要。`kb.cite` 可回读当时的完整段落。目标编号不锁定目标版本。需留存被引用的具体条款时，另外保存对应段落的引用。

图谱只跟随当前选中版本，包含已过期和未生效的选中版本。`documents`、`read` 及历史引用也不限制日期。要判断指定日期是否有效，请检查 `history(..., as_of="2030-01-01")` 的 `searchable` 或使用 `search`。图谱不改变检索排序，也不自动查找多跳路径。切换版本与改写索引在同一事务完成。`rebuild_graph()` 校验当前版本的正文摘要后重建关系，返回边数。重建不能恢复已丢失的原始资料。

## 导入 PDF 和 Word

只处理来源可信、大小适中的本地文件。基础包无需第三方运行依赖。需要 PDF 或 DOCX 时，若在 Windows 轻量版工作台体验，可先[准备文档解析组件](quickstart.md)。使用 Python SDK 的开发者请从[开发包](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.4.0/Jiuliu-Studio-0.4.0-developer.zip)解压出 `JiuliuStudio/packages/` 目录，在该目录安装可选依赖。下面第一条命令使用本机配置的软件源获取依赖，不上传文档。离线环境请提前在同平台准备依赖 wheel。

~~~sh
python -m pip install "./jiuliu_knowledge-0.4.0-py3-none-any.whl[office]"
python -m jiuliu_knowledge --db local.sqlite add policy policy.pdf --expect 0
python -m jiuliu_knowledge --db local.sqlite add roles roles.docx --expect 0
python -m jiuliu_knowledge --db local.sqlite read roles
~~~

如已在 `wheels` 中备齐当前平台的依赖及其间接依赖，可改用以下离线安装命令。

~~~sh
python -m pip install --no-index --find-links ./wheels "./jiuliu_knowledge-0.4.0-py3-none-any.whl[office]"
~~~

Python 可直接使用 `kb.ingest("roles", "roles.docx", expected=0)` 或 `kb.ingest_bytes("roles", data, filename="roles.docx", expected=0)`。后者的 `data` 是文件字节，文件名仅用于选择解析器。两种接口均返回版本号。上传文件时请保留正确扩展名。

| 内容 | 实际读取范围 |
| --- | --- |
| PDF | pypdf 按页提取文字，跳过空白页，插入页码标题。上限 500 页。加密文件不支持，不做 OCR，混合扫描件可能遗漏图像页 |
| DOCX | python-docx 按正文顺序提取段落和顶层表格的行。不保证完整保留合并单元格、嵌套表格、文本框、页眉和批注。旧版 .doc 请先另存 |
| 限额 | 单个 PDF 或 DOCX 最多 16 MiB，DOCX 包内最多 2048 项、展开总量最多 64 MiB。纯文本和提取后的 UTF-8 文本最多 2 MiB |

保存的是提取后的文本。引用中的行号与摘要对应这份文本。请另存原始文件，重要证据仍应核对版面和附件。两份二进制文件只改版式而提取正文与日期完全相同，可能返回同一版本号。文件大小限制无法保证解析时的内存或耗时上限。勿将导入入口直接暴露给不受信任的上传者。

## 使用本地模型函数

`ask` 先按有效期检索。无命中时返回 `{"answer": None, "hits": []}`，不调用函数。有命中时，函数收到问题和命中结果的副本，须返回非空字符串。调用方负责处理函数异常。返回的 `hits` 始终保留原始检索结果。

~~~python
from jiuliu_knowledge import Library, chat_model

def local_answer(question, hits):
    return "供核对的原文：" + hits[0]["excerpt"]

with Library(":memory:") as kb:
    kb.put("rule", "车队专员提交上期保单。")
    result = kb.ask("上期保单", local_answer, limit=1)
    print(result["answer"])
    print(kb.cite(result["hits"][0]["citation"]))
~~~

若已有可信的本地对话函数 `create(model=..., messages=...)`，可以传入 `kb.ask(question, chat_model(create, model="local-demo"))`。适配器读取返回字典或对象的 `choices[0].message.content`，只支持同步文本，不处理流式片段。它把问题、命中段落和引用一并交给该函数。库本身不创建网络客户端，也没有内置模型权重。只注入可信、符合数据处理要求的函数。第三方函数可自行读写文件和联网，库不会替你隔离它。

命令行 `ask` 直接原样返回首条摘录，便于检查接口，不运行生成模型。

~~~sh
python -m jiuliu_knowledge --db handover.sqlite ask 上期保单
~~~

**有命中不等于有答案。** 例如资料写了提交材料的人，却未写谁能批准延期。检索可能返回相关的提交条款，模型也可能给出错误推断。请查看引用，缺少依据时保留待核实状态。

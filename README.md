# LIVING KNOWLEDGE · 玖陆AI 企业记忆系统

**可追溯知识库社区版 0.3.0**　·　LIVING OS 企业生命系统　·　`jiuliu-knowledge`　·　[Apache-2.0](LICENSE)

[下载 Windows 轻量版](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.3.0/Jiuliu-Studio-0.3.0-windows-light.zip)　·　[下载开发包](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.3.0/Jiuliu-Studio-0.3.0-developer.zip)　·　[安装与使用指南](docs/guide.md)

两个压缩包都包含知识库和 LIVING FLOW 协作工作台，**选一个即可**。从另一个项目下载过同版联合包，也可以直接用。Python wheel 位于解压后的 `JiuliuStudio/packages/`，无需单独下载。

**制度改了，怎样查清当时依据哪一条？** 把制度、手册和岗位表存到本机，按问题查找原文，沿图谱核对关联文件。把引用与当时的判断一起保存，改版后仍能回查原段落、版本和行号。这里的企业记忆来自团队主动收录的资料，程序不会自动采集聊天记录。

![玖陆AI 联合工作台首页](docs/screenshots/home.png)

## 从一条制度到一张完成的任务单

演练里有两位 Agent。查证 Agent 找到本单适用的制度和岗位，核验 Agent 对照材料给出缺项或齐备的结果。老板可以打开引用核实原文，再决定退回或验收。默认由本地规则完成演练，模型建议是可选项。

[企业架构深度版 PDF](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/raw/refs/tags/v0.3.0/docs/depth/enterprise-architecture.pdf)　·　[企业记忆系统 PDF](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/raw/refs/tags/v0.3.0/docs/depth/living-knowledge.pdf)　·　[企业神经系统 PDF](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/raw/refs/tags/v0.3.0/docs/depth/living-flow.pdf)

## 老板手记（0.2.0 存档） · 如果老板不催，公司靠什么运转？

我管着三家公司，同时用着好几个 AI。后来我发现，负责在几个窗口之间跑腿的那个人，是我。

1. [如果老板不催，公司靠什么运转？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/01-without-reminders.md)
2. [去年我特批了一次，怎么就成了公司规定？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/02-living-knowledge.md)
3. [AI 干到一半，系统报超时，老板该不该再派一次？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/03-living-flow.md)
4. [企业的事都进了 ERP，为什么还要靠老板追？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/04-living-os.md)

[图文目录](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/README.md)　·　[下载完整 PDF](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/raw/refs/heads/main/docs/stories/jiuliu-living-os-0.2.0.pdf)　·　[在线阅读](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/jiuliu-living-os-0.2.0.pdf)

## 先用示例资料走一遍

1. **打开工作台。** Windows 用户把压缩包完整解压到可写目录。已有 Python 3.11+ 和 SQLite FTS5，可双击 `JiuliuStudio/Start.cmd`。Windows x64 还可先运行 `Prepare-Windows.cmd` 按提示准备环境，该步骤需确认后联网下载组件。开发者可按[安装指南](docs/guide.md)安装两个包，运行 `jiuliu-studio`。
2. **查原文。** 在知识库查找“续保”。虚构的《续保交接办法》要求到期前 15 天提交，历史资料写的是 7 天。打开命中段落，核对标题、版本和行号。即使两份文件都命中，也能沿替代关系辨认新旧规则。
3. **查职责。** 从关系图谱选择 `renewal`，沿“引用”找到岗位分工表 `roles`，再反向查找哪些文档引用了它。打开关系来源，可核对声明这条关系的原文。
4. **试一次改版。** 新建一份练习文档，写入“借阅期限为十四天”，再修订为“二十一天”。从版本历史打开第一版，选择“切回此版本”。再次搜索“借阅期限”，检查当前结果。第二版仍保留在历史中。

![从中心文档查看引用、替代和岗位关系](docs/screenshots/graph.png)

## 用自己的资料

| 想做什么 | 如何开始 |
| --- | --- |
| 导入文件 | 直接读取 UTF-8 Markdown 和纯文本。文字版 PDF、Word DOCX 要先[准备可选解析组件](docs/relations.md#导入-pdf-和-word)。库里保留提取文本，原文件请另存 |
| 查某个岗位关联的制度 | 在正文独立一行写 `岗位：运营主管`。图谱支持引用、替代、岗位、公司、标签，随选中版本更新，可[从正文重建](docs/relations.md) |
| 接入自己的模型 | 默认离线检索。在工作台“模型设置”里填写自己的兼容服务，核对目标地址、问题和摘录后再确认发送。可随时切回离线。详见[模型使用说明](docs/guide.md#工作台与模型) |
| 接入现有程序 | [命令行与 Python 示例](docs/guide.md)演示版本管理、检索与回查。[九条查询实测](docs/field-test.md)展示命中、漏检和没有充分依据的情况 |

**旧库请先备份。** 退出所有使用旧库的进程，完整备份，在副本上升级。首次打开会把 0.1.0 数据库迁移至格式 2，旧客户端无法打开升级后的副本。文档“切回”只切换选中版本，不能降级数据库。

适用范围为可信的本机环境。工作台在本地明文保存资料和历史，请保护数据目录及备份。社区版没有用户认证或租户隔离。检索结果和模型回答均需对照来源核实。

[版本记录](CHANGELOG.md)　·　[第三方组件](THIRD_PARTY.md)　·　[版权声明](NOTICE)　·　[项目发布页](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/tag/v0.3.0)

Copyright 2026 玖陆智能科技（内蒙古）有限公司

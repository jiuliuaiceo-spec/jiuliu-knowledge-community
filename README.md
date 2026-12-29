# LIVING KNOWLEDGE · 玖陆AI 企业记忆系统

**可追溯知识库社区版 0.3.0**　·　LIVING OS 企业生命系统　·　`jiuliu-knowledge`　·　[Apache-2.0](LICENSE)

## 续保到底要提前 7 天，还是 15 天？

同事翻出旧办法，说提前 7 天就够了。车队专员拿着新办法，说要提前 15 天。对我来说，搜索框能搜出两份文件，事情才办了一半。**我要知道现在按哪份办，上次又是依据哪份办的。**

在玖陆AI 企业记忆系统里，员工和 Agent 可以查阅同一份制度。选中一条引用，就能回到当时的原文、版本和行号。

### 01　先分清哪一份是现行办法

下面用 **0.3.0 社区版 · 栖云示例车队** 演练。打开「关系图谱」，选中《续保交接办法》。沿着“替代”能找到历史版，沿着“引用”能找到《岗位分工表》。图里的第二轮材料单，则指回了办理时用的制度。

![续保交接办法居中，连接历史版、岗位分工表、车队专员和第二轮材料单](docs/screenshots/graph.png)

这就是知识库的两层。**第一层保存文档文本和历次修订，第二层把正文里明确写出的关系连起来。** 图谱可以从原文重建。没有写明的关系仍要请业务人员核实。

### 02　让 AI 回答，也让人能核对

我问“续保提前多少天？请用数字回答。”接入本地模型后，这次得到的答案是 **15**。点开第一条引用，就能看到《续保交接办法》v1 第 3 行写的是“保单到期前 15 天提交材料”。同一条款还列出了要交的两份材料。

![实机问答返回 15，下面显示续保交接办法第 3 行与岗位分工表第 3 至 4 行](docs/screenshots/ask-15.png)

默认离线就能查原文和图谱。上图演示的是可选模型功能，工作台会先展示准备发送的内容，等你确认。

### 03　岗位调整了，哪些文件要复查？

把《岗位分工表》选作中心，点「反向查找」。示例里有 **两份** 文件明确引用了它。除了《续保交接办法》，还有《车辆交接检查表》。交接时，运营主管就能据此逐份检查职责有没有变化。

![以岗位分工表为中心反向查找，两条引用分别来自车辆交接检查表和续保交接办法](docs/screenshots/roles-incoming.png)

### 04　再追一步，看看这条关系从哪里来

我点开《车辆交接检查表》的「查看原文」，系统定位到 v1 第 5 行。高亮的 `引用：roles` 就是表单和岗位文件的连接依据。谁来复核写在上面的业务条款里，两处都能当场核对。

![车辆交接检查表原文弹窗，高亮第 5 行对岗位分工表的引用](docs/screenshots/check-source.png)

## 在我们公司，怎样判断检索有没有改善？

员工要找的是一本账，搜索结果却先给了他一份提到这本账的日报。我们把 **同一组 73 条内部问法** 跑了两遍，逐条核对要找的原件排在第几位。

| 指定原件的位置 | 调整前 | 调整后 |
| --- | ---: | ---: |
| 排在第一位 | 43 / 73 | **72 / 73** |
| 排在前五位 | 69 / 73 | **73 / 73** |

这是玖陆内部 12 月 23 日的历史检索记录，衡量的是指定原件的排序。它不能说明社区版的模型答对了多少问题。详见[知识分册第 15 页](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/depth/living-knowledge.pdf)。想自己验证，可以看[社区版九条查询的命中与漏检](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/docs/field-test.md)。

## 把你公司的制度接进来

1. **先选一件经常说不清的事。** 比如“谁来复核交接单”。收齐一份现行制度、一份历史版和一份岗位表，分别留好原文件。用脱敏副本试建库。
2. **把关系写在资料里。** 给岗位表指定文档 ID `roles`，在引用它的制度中独立写一行 `引用：roles`。如果新规明确替代旧规，写入 `替代：旧文档ID`，再到图谱核对。详见[从岗位反查制度](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/docs/relations.md)。
3. **让三方核对同一份依据。** 员工按条款备料，Agent 引用具体版本，老板从任务记录打开当时的引用。修订前后各试一次，检查旧引用能否回到原段落。

[看这条制度怎样用于退回补件 → 企业神经系统](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community)　·　[星空首页实拍](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/docs/screenshots/home.png)

<details>
<summary>安装细节、开发接口和使用边界</summary>

### 文件、检索与接口

| 想做什么 | 如何开始 |
| --- | --- |
| 导入文件 | 直接读取 UTF-8 Markdown 和纯文本。文字版 PDF、Word DOCX 要先[准备可选解析组件](docs/relations.md#导入-pdf-和-word)。库里保留提取文本，原文件请另存 |
| 查某个岗位关联的制度 | 在正文独立一行写 `岗位：运营主管`。图谱支持引用、替代、岗位、公司、标签，随选中版本更新，可[从正文重建](docs/relations.md) |
| 接入自己的模型 | 默认离线检索。在工作台“模型设置”里填写自己的兼容服务，核对目标地址、问题和摘录后再确认发送。可随时切回离线。详见[模型使用说明](docs/guide.md#工作台与模型) |
| 接入现有程序 | [命令行与 Python 示例](docs/guide.md)演示版本管理、检索与回查。[九条查询实测](docs/field-test.md)展示命中、漏检和没有充分依据的情况 |

**旧库请先备份。** 退出所有使用旧库的进程，完整备份，在副本上升级。首次打开会把 0.1.0 数据库迁移至格式 2，旧客户端无法打开升级后的副本。文档“切回”只切换选中版本，不能降级数据库。

适用范围为可信的本机环境。工作台在本地明文保存资料和历史，请保护数据目录及备份。社区版没有用户认证或租户隔离。检索结果和模型回答均需对照来源核实。

[版本记录](CHANGELOG.md)　·　[第三方组件](THIRD_PARTY.md)　·　[版权声明](NOTICE)

**想测试版本切换？** 新建一份练习文档，写入“借阅期限为十四天”，再改成“二十一天”。从版本历史打开第一版，选择“切回此版本”。重新检索“借阅期限”，然后确认第二版仍留在历史里。

</details>

### 继续阅读

[老板手记 · 四篇图文](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/stories/README.md)　·　[企业架构深度版](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/depth/enterprise-architecture.pdf)　·　[知识分册](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/depth/living-knowledge.pdf)　·　[协作分册](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/depth/living-flow.pdf)

[使用指南](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/docs/guide.md)　·　[Windows 环境准备](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/windows-local.md)　·　[模型配置与发送范围](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/model.md)　·　[版本记录](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/CHANGELOG.md)

<details>
<summary>展开四篇老板手记目录</summary>

1. [如果老板不催，公司靠什么运转？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/01-without-reminders.md)
2. [去年我特批了一次，怎么就成了公司规定？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/02-living-knowledge.md)
3. [AI 干到一半，系统报超时，老板该不该再派一次？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/03-living-flow.md)
4. [企业的事都进了 ERP，为什么还要靠老板追？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/04-living-os.md)

[0.2.0 老板手记合订本](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.3.0/docs/stories/jiuliu-living-os-0.2.0.pdf)

</details>

Copyright 2026 玖陆智能科技（内蒙古）有限公司　·　[Apache-2.0](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/LICENSE)

## 下载联合工作台 · 0.3.0

两个项目提供**同一套工作台**，选一个包就能体验知识库和协作引擎。默认离线运行，使用虚构资料。模型问答需自行配置服务并逐次确认发送。

- **Windows 轻量版**　完整解压到可写目录。已有 Python 3.11+ 和 SQLite FTS5，双击 `JiuliuStudio/Start.cmd`。Windows x64 缺少环境时先运行 `Prepare-Windows.cmd`，确认后联网获取所选组件。
- **开发包**　包含两个项目的源码、wheel、源码分发包、测试、示例和容器配置。先读[开发指南](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/blob/v0.3.0/docs/guide.md)。

首次打开，点「关系图谱」，把《岗位分工表》设为中心，选择「反向查找」。数据保存在本机，社区版没有企业账号和租户隔离。升级前请先停用旧副本并完整备份数据，解压到新目录体验。

[版本说明与 SHA-256](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/tag/v0.3.0)

[**下载 Windows 轻量版**](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.3.0/Jiuliu-Studio-0.3.0-windows-light.zip)　·　[**下载开发包**](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.3.0/Jiuliu-Studio-0.3.0-developer.zip)

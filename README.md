# LIVING KNOWLEDGE · 玖陆AI 企业记忆系统

[生命系统 · LIVING OS](https://github.com/jiuliuaiceo-spec/living-os) · [企业记忆系统 · LIVING KNOWLEDGE](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community) · [企业神经系统 · LIVING FLOW](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community)

Copyright 2026 玖陆智能科技（内蒙古）有限公司 · [Apache-2.0](LICENSE)

**0.4.2 · 查制度、看图谱、回到手头的单子，全程留在星球首页。**

![实机动图，星球让出工作区，依次展开知识库、关系图谱，收起后再打开协作工作台和任务记录](docs/screenshots/v042/living-os.gif)

**15 秒实机演示**　首页点「知识库」查续保制度，切到「关系图谱」核对引用，收起回到星球，再打开协作工作台看任务记录。动图自动循环，实际操作请启动本地工作台。

**怎么收起**　点右上角的 ×、底部小星球或按 Esc。查看原文或放大图谱时，先按 Esc 退出这一层。 在同一企业里临时收起，重新打开可以继续操作。

一笔 6800 元的设备采购，采购专员只拿到一份报价。谁来判断还缺什么？财务主管依据哪条制度复核？老板下个月抽查，还能找回当时的原文吗？

打开联合工作台，新建一家自己的企业，导入制度和岗位表。两位 Agent 分别查依据、核材料。员工按提示补件，复核人作出决定，老板可以从回执沿着同一个任务号检查两轮记录。

[跟着实机截图做一次，目标 10 分钟，全程不用写代码](docs/quickstart.md) · [选择安装包](#下载联合工作台) · [查看开发接口](docs/guide.md)

## 从两份资料到一张能复核的采购单

以下实拍使用虚构的**青屿办公用品公司**。Windows 包内的 `JiuliuStudio/试用资料` 备好了采购制度和岗位表。准备好自己企业的脱敏资料后，可以换用自己的名称、材料、金额和岗位。

### 第一步　让制度有出处

选择 **创建我的企业**，填写企业、部门、经办岗位和复核岗位。进入空白工作区，点击 **导入制度**，整批选择文件或文件夹。系统列出准备新增、更新或跳过的文件，给出分类建议。先看清会改动什么，再确认写入。

![青屿办公用品公司的导入预览，核对文件与关系](docs/screenshots/v042/preview.png)

搜索“两份报价”，点回摘录，核对这句话在第几版、第几行。重复导入相同文本会跳过。用相同路径导入修订版会保留原版本，再次误传已经存过的旧文本，也不会自动把旧版切回来。

![从企业知识库搜索结果回到采购制度](docs/screenshots/v042/search.png)

### 第二步　从“制度写了什么”追到“谁负责”

企业资料的第一层是可以打开、校对和追溯的原文与版本。第二层是关系图谱。制度写明引用岗位表，图谱就能顺着这条关系找到分工。反向查找“财务主管”，还可以看哪些制度涉及这个岗位。

![采购制度、岗位职责和企业之间的知识图谱](docs/screenshots/v042/graph.png)

图谱读取正文明确写出的**引用、替代、岗位、公司、标签**。首行或文件名给出的分类建议仅供预览。没有写明的关系需要人补充，文档里出现某个岗位也不会自动授予它权限。[了解关系写法与原文核对](docs/relations.md)

### 第三步　把查证与核验交给两位 Agent

| 分工 | 这笔采购中实际要做的事 | 交付给下一位的结果 |
| --- | --- | --- |
| 采购专员 | 提交申请和已收到的材料 | 金额 6800 元，已有报价 A |
| 制度查证 Agent | 在授权范围内查采购制度和岗位表 | 办理依据、版本和原文位置 |
| 材料核验 Agent | 对照已确认的金额条件核对清单 | 尚缺报价 B |
| 财务主管 | 核对两份报价和办理依据 | 人工确认或退回 |
| 老板 | 打开任务回执 | 查看前后两轮、依据和结果 |

两个岗位的名称、职责和授权资料都可以改。流程只能使用两位 Agent 都获准读取的资料。默认用本地规则执行，接入自有兼容模型后可选用模型建议，发送前能查看地址和摘录。

![两位 Agent 的岗位名称、工作职责与授权资料](docs/screenshots/v042/agents.png)

### 第四步　用一笔缺材料的申请检验规则

制度规定“单笔采购达到 5000 元须有两份报价”。工作台可以从制度提取建议，负责人核对后才启用。这里把报价 A 设为常规材料，金额达到 5000 元时再要求报价 B。低于门槛仍须一份报价是本次演练的配置，实际使用请按本企业制度确定。

![核对采购制度与金额条件，再由人确认启用](docs/screenshots/v042/rule.png)

第一轮只交报价 A，系统提示缺报价 B。补齐后用原号重新提交，申请人自批和错误岗位复核都会被拒绝。由另一位模拟财务主管确认后，打开回执核对两轮记录。

![首次提交缺一份报价，清单明确指出缺项](docs/screenshots/v042/missing.png)

![第二轮补齐，由复核人确认后查看同号回执](docs/screenshots/v042/passed.png)

## 换成你的行业，先测试一个条件

| 想先解决的事 | 先交给知识库的资料 | 第一笔测试怎么做 |
| --- | --- | --- |
| 采购比价 | 采购审批制度、岗位职责 | 用 4999 元、5000 元和 6800 元检查边界 |
| 场地验收 | 验收规范、项目分工表 | 约定 3000 元起追加现场照片，先故意少交一项 |
| 售后返修 | 返修制度、售后岗位表 | 约定 800 元起追加材料，提交一笔 910 元的申请 |

这三种练习都采用制度查证、条件核验、人工复核的流程。每次只改一个条件，分别验证正常、缺项与拒绝自批。在本地独立复测中，会展案例使用 Markdown 与 DOCX，自建工作区、授权资料和流程，重启后还能找回原单。

**十分钟是首次操作目标。** 可按 2 分钟下载安装、1 分钟创建企业、2 分钟导入查证、2 分钟配置 Agent、1 分钟确认规则、2 分钟做两轮申请来安排。实际时间受网络、运行环境、资料准备和操作熟悉程度影响。[逐步操作、计时方法与验证边界](docs/quickstart.md)

## 适用范围

- 适合在可信电脑上，用非敏感资料试搭企业知识库和单机审批演练。工作区分别保存各企业的资料与记录。岗位身份由本机操作人模拟，无法替代企业账号认证和多人权限管理。
- 材料清单只记录是否收到，附件真伪、报价差异和付款均需另行处理。当前流程围绕查证、条件核验与人工确认展开。
- 不接模型也可查原文、看图谱、运行流程。对资料访问范围和模型建议有疑问时，以原文与人核定的规则为准。

## 进一步了解企业知识如何运转

[批量导入、文件上限与版本保护](docs/batch.md) · [检索、引用、CLI 与 Python](docs/guide.md) · [九条查询的命中与漏检](docs/field-test.md)

<details>
<summary>实操案例 · 续保究竟要提前 7 天还是 15 天？展开核对版本和引用</summary>

## 续保到底要提前 7 天，还是 15 天？

同事翻出旧办法，说提前 7 天就够了。车队专员拿着新办法，说要提前 15 天。对我来说，搜索框能搜出两份文件，事情才办了一半。**我要知道现在按哪份办，上次又是依据哪份办的。**

在玖陆AI 企业记忆系统里，员工和 Agent 可以查阅同一份制度。选中一条引用，就能回到当时的原文、版本和行号。

### 01　先分清哪一份是现行办法

打开 **0.4.2 社区版 · 栖云示例车队** 的「关系图谱」，选《续保交接办法》。沿着“替代”找到历史版，沿着“引用”找到《岗位分工表》。

![星球缩到下方，点图谱右侧「查看原文」即可核对制度和行号](docs/screenshots/v042/demo-graph.png)

这就是知识库的两层。**第一层保存文档文本和历次修订，第二层把正文里明确写出的关系连起来。** 图谱可以从原文重建。没有写明的关系仍要请业务人员核实。

### 02　搜出两个答案，先看版本

我搜“续保提前多少天？”，结果里同时有 **7 天** 和 **15 天**。先看文档名称和版本，再点开引用。《续保交接办法》v1 第 3 行写的是“保单到期前 15 天提交材料”。7 天出自历史版。

![离线检索同时列出历史版、现行办法和岗位分工表，可按版本与行号核对](docs/screenshots/v042/ask-15.png)

图中是离线检索，未调用模型。配置自己的兼容模型后，还可以核对准备发送的内容，再决定是否请模型整理回答。

### 03　岗位调整了，哪些文件要复查？

把《岗位分工表》选作中心，点「反向查找」。示例里有 **两份** 文件明确引用了它。除了《续保交接办法》，还有《车辆交接检查表》。交接时，运营主管就能据此逐份检查职责有没有变化。

![以岗位分工表为中心反向查找，两条引用分别来自车辆交接检查表和续保交接办法](docs/screenshots/v042/roles-incoming.png)

### 04　再追一步，看看这条关系从哪里来

我点开《车辆交接检查表》的「查看原文」，系统定位到 v1 第 5 行。高亮的 `引用：roles` 就是表单和岗位文件的连接依据。谁来复核写在上面的业务条款里，两处都能当场核对。

![车辆交接检查表原文弹窗，高亮第 5 行对岗位分工表的引用](docs/screenshots/v042/check-source.png)

</details>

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

[老板手记 · 四篇图文](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.4.2/docs/stories/README.md)　·　[企业架构深度版](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.4.2/docs/depth/enterprise-architecture.pdf)　·　[知识分册](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.4.2/docs/depth/living-knowledge.pdf)　·　[协作分册](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.4.2/docs/depth/living-flow.pdf)

[使用指南](docs/guide.md)　·　[零代码上手](docs/quickstart.md)　·　[批量导入](docs/batch.md)　·　[版本记录](CHANGELOG.md)

<details>
<summary>展开四篇老板手记目录</summary>

1. [如果老板不催，公司靠什么运转？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/01-without-reminders.md)
2. [去年我特批了一次，怎么就成了公司规定？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/02-living-knowledge.md)
3. [AI 干到一半，系统报超时，老板该不该再派一次？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/03-living-flow.md)
4. [企业的事都进了 ERP，为什么还要靠老板追？](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/main/docs/stories/04-living-os.md)

[0.2.0 老板手记合订本](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community/blob/v0.4.2/docs/stories/jiuliu-living-os-0.2.0.pdf)

</details>

## 下载联合工作台

两个仓库提供同一套 **0.4.2** 联合工作台。选一个包即可同时使用知识库和协作中心。

- **Windows 轻量版**适合直接体验。将整个 ZIP 解压到可写的新目录，双击 `JiuliuStudio/Start.cmd`。没有合适的 Python 3.11+ 与 SQLite FTS5 时，按提示确认下载所需运行组件。仅导入示例 Markdown 无需另外准备 Office 组件。
- **开发包**含源码、测试、示例、Python 安装包和容器配置。开发者可按[安装说明](docs/guide.md)接入已有应用。升级前请关闭旧程序并完整备份数据，保留原目录。

[下载 Windows 轻量版](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.4.2/Jiuliu-Studio-0.4.2-windows-light.zip) · [下载开发包](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/download/v0.4.2/Jiuliu-Studio-0.4.2-developer.zip) · [版本说明与校验值](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community/releases/tag/v0.4.2)

---

[生命系统 · LIVING OS](https://github.com/jiuliuaiceo-spec/living-os) · [企业记忆系统 · LIVING KNOWLEDGE](https://github.com/jiuliuaiceo-spec/jiuliu-knowledge-community) · [企业神经系统 · LIVING FLOW](https://github.com/jiuliuaiceo-spec/jiuliu-agent-flow-community)

Copyright 2026 玖陆智能科技（内蒙古）有限公司 · [Apache-2.0](LICENSE)

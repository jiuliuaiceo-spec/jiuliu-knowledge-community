# LIVING KNOWLEDGE 的组件边界

本项目通过 Python 的 sqlite3 接口使用 SQLite 的 FTS5 功能。文本切分、查询、引用与版本示例随项目提供。不含向量数据库服务、模型权重、企业数据源、PDF 解析服务或外部重排服务。

## 运行与构建

- 基础安装只使用本包和 Python 标准库，没有第三方 Python 运行依赖。Python 解释器与 SQLite 由用户的环境提供，未打入本仓发行包。
- 解释器和数据库的上游说明见 [Python 许可](https://docs.python.org/3/license.html) 与 [SQLite 的版权说明](https://www.sqlite.org/copyright.html)。
- 源码构建使用 [uv_build](https://github.com/astral-sh/uv)。构建工具不随本项目分发。
- 样例使用虚构材料。Apache-2.0 适用于本项目有权许可的内容，不改变其他软件或用户数据的授权。

## 可选文件导入

安装 `office` 扩展时，包管理器分别获取 [pypdf](https://pypi.org/project/pypdf/)（版本 5 至 8 之前）和 [python-docx](https://pypi.org/project/python-docx/)（版本 1.2 至 2 之前），用于在本机解析 PDF 与 DOCX。间接依赖可能包括 [lxml](https://pypi.org/project/lxml/) 和 [typing-extensions](https://pypi.org/project/typing-extensions/)。这些项目的代码均未嵌入本项目的 Python wheel。单独分发依赖包时，请保留对应版本自带的版权与许可文件。

## 外部函数与界面

知识库 Python 对话适配器只调用使用者传入的函数。联合工作台由同版 `jiuliu-agent-flow` 提供，支持按次确认后向用户配置的兼容服务发送问题和引用摘录。基础库可单独使用。联合包没有模型权重、推理服务或账号。

0.4.2 的 Windows 轻量版不捆绑 Python 解释器，开发包中的项目安装文件也不包含可选的文档解析库。可选准备工具列出要获取的组件、下载地址、许可链接与摘要，确认后才会下载。已有可用环境时可直接启动工作台。准备组件后请保留各组件随附的许可与版权声明，安装与本地数据保护详见[上手指南](docs/quickstart.md)。

## 生命系统星球首页

星球首页由同版本的 jiuliu-agent-flow 联合工作台提供，知识库单独使用时无需加载图形资源。 文档动图录自本地工作台，使用虚构企业和演示角色。

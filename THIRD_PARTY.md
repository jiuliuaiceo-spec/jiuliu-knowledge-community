# LIVING KNOWLEDGE 的组件边界

本项目通过 Python 的 sqlite3 接口使用 SQLite 的 FTS5 功能。文本切分、查询、引用与版本示例随项目提供。不含向量数据库服务、模型权重、企业数据源、PDF 解析服务或外部重排服务。

## 运行与构建

- 0.1.0 的 Python 安装包仅使用本包和 Python 标准库，没有第三方 Python 运行依赖。Python 解释器与 SQLite 由用户的环境提供，未打入本仓发行包。
- 解释器和数据库的上游说明见 [Python 许可](https://docs.python.org/3/license.html) 与 [SQLite 的版权说明](https://www.sqlite.org/copyright.html)。
- 源码构建使用 [uv_build](https://github.com/astral-sh/uv)。构建工具不随本项目分发。
- 样例使用虚构材料。Apache-2.0 适用于本项目有权许可的内容，不改变其他软件或用户数据的授权。

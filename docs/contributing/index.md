<!-- SPDX-License-Identifier: Apache-2.0 -->
# 如何贡献教程

遇到不清楚的命令、过期的界面或可复现的引擎问题时，先选对仓库。每次提交解决一个具体问题。

## 1　选择仓库

| 你要改什么 | 在哪里改 | 如何验证 |
| --- | --- | --- |
| 章节、Agent 步骤、练习和站点 | [tech_blog](https://github.com/Micheal024-WiCi/tech_blog) | 构建教程，检查受影响的平台和页面 |
| 引擎、运行时、模型支持和官方文档 | [InferSSD](https://github.com/wici-ai/inferssd) | 按[引擎贡献指南](https://github.com/wici-ai/inferssd/blob/main/CONTRIBUTING.md)复现并测试 |

## 2　从页面进入修改

1. 在对应仓库的 Issues 和 PR 中搜索关键词，确认问题仍然存在。只有练习结果时保留本地记录。
2. 在教程页底部点「编辑此页」，用自己的分支或 fork 修改 Markdown。共享的本地服务准备步骤在 [Agent 总览](../agents/index.md)。
3. 按[教程贡献指南](https://github.com/Micheal024-WiCi/tech_blog/blob/main/CONTRIBUTING.md)在本机构建。切换系统，检查例子能复制、链接能打开、刷新后正文仍在。
4. 提交 PR，用[模板](https://github.com/Micheal024-WiCi/tech_blog/blob/main/.github/PULL_REQUEST_TEMPLATE.md)写明读者在哪一步卡住、修改后能看到什么、验证了哪些环境。

## 3　把引擎问题交给上游

如果教程操作无误，且最小请求仍能触发引擎异常，按[第 02 章](../chapters/02-replay.md)准备脱敏记录。在 [InferSSD Issues](https://github.com/wici-ai/inferssd/issues) 查重。提交引擎修复时在引擎仓库运行相关测试，按[引擎 PR 模板](https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md)逐项填写。

不要公开个人路径、机器标识、密钥、模型文件或未获许可的会话。特别留意截图里的终端提示符和历史记录。

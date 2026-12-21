<!-- SPDX-License-Identifier: Apache-2.0 -->
# 如何贡献教程

遇到不清楚的命令、过期的界面或可复现的引擎问题时，先选对仓库。每次提交解决一个具体问题。

## 1　选择仓库

| 你要改什么 | 在哪里改 | 如何验证 |
| --- | --- | --- |
| 结课作业 PR（可选） | 当前教程仓库 | 标明章节、自己的改动、真实或模拟证据以及希望评审的问题 |
| 章节、Agent 步骤、练习和站点 | [tech_blog](https://github.com/Micheal024-WiCi/tech_blog) | 构建教程，检查受影响的平台和页面 |
| 引擎、运行时、模型支持和官方文档 | [InferSSD](https://github.com/wici-ai/inferssd) | 按[引擎贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)复现并测试 |

## 2　从页面进入修改

1. 结课作业见[第 07 章](../chapters/07-contribution.md)。若要修复真实问题，先在对应仓库的 Issues 和 PR 中查重。
2. 在教程页底部点「编辑此页」，用自己的分支或 fork 修改 Markdown。共享的本地服务准备步骤在 [Agent 总览](../agents/index.md)。
3. 按[教程贡献指南](https://github.com/Micheal024-WiCi/tech_blog/blob/main/CONTRIBUTING.md)在本机构建。检查各系统的命令能复制、链接能打开、刷新后正文仍在。
4. 提交 PR，用[模板](https://github.com/Micheal024-WiCi/tech_blog/blob/main/.github/PULL_REQUEST_TEMPLATE.md)写明读者在哪一步卡住、修改后能看到什么、验证了哪些环境。

## 3　把引擎问题交给上游

如果教程操作无误，且最小请求仍能触发引擎异常，按[第 02 章](../chapters/02-replay.md)准备脱敏记录。在 [InferSSD Issues](https://github.com/wici-ai/inferssd/issues) 查重。提交引擎修复时在引擎仓库运行相关测试，按[引擎 PR 模板](https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md)逐项填写。

在任意页面点「在 AI 中打开」→「准备 PR」。先告诉助手哪一步出现偏差。助手会按课程指南逐步帮你判断问题归属。无法联网时，可以复制指南，并自行核对已有讨论。

例如，Windows 安装成功后，新终端从中文目录启动失败。直接运行同一份程序却成功，排查范围就缩小到了启动器。对照终端编码，在原版复现、修复后复测，最终形成了 [InferSSD PR #844](https://github.com/wici-ai/inferssd/pull/844)。遇到相同现象先看已有进展，避免重复提交。

不要公开个人路径、机器标识、密钥、模型文件或未获许可的会话。特别留意截图里的终端提示符和历史记录。

## 4　先挑一个值得解决的小问题

回到你差点放弃的那一步。下一位读者会在哪个按钮、哪行命令或哪段日志停住？用自己的话写下“照着这一步，我以为会看到什么，实际看到了什么”。这是草稿的第一段。

先在最新版复查，再看下方的未解决问题、已合并改动和正在评审的 PR。换用错误原文、文件名或函数名搜索。已有修复就帮忙验证。若能补上别人缺的系统或版本证据，在原讨论里报告即可。

[Issues](https://github.com/wici-ai/inferssd/issues?q=is%3Aissue+is%3Aopen) · [PR · merged](https://github.com/wici-ai/inferssd/pulls?q=is%3Apr+is%3Amerged) · [PR · open](https://github.com/wici-ai/inferssd/pulls?q=is%3Apr+is%3Aopen)

第一份文档改动可以很小。把“运行脚本”改成“在下载目录打开终端，确认看得到脚本名，再执行下方命令”。请一位没看过旧稿的人照做，记录他能否找到文件。这个例子只演示验证方法，真正的改动要来自你发现的缺口。

## 5　把真实改动送到 InferSSD

初次用 GitHub 时，Fork 会给你一份个人副本。分支让你单独保存这次修改。提交记录一次修改，PR 邀请原项目比较你的分支。先在网页 Fork 最新代码，确认自己的副本已同步。以下命令在新的空目录中运行，把 YOUR_NAME 换成自己的 GitHub 用户名。

```sh
git clone https://github.com/YOUR_NAME/inferssd.git
cd inferssd
git remote -v
git switch -c reader-note
```

只修改自己核实的一处。在仓库根目录检查差异。git add -p 会逐块询问，y 选入，n 跳过。新文件用 git add -- 文件名。先看暂存内容，再在本地提交。下方标题只演示格式，请按实际改动改写。

```sh
git status --short
git diff
git add -p
git diff --cached --check
git diff --cached
git commit -m "docs: clarify the working directory"
```

在同一个开发环境里运行当前自检。把命令里的标题换成自己的。Python 或 bench 改动还需按框架指南装好依赖并追加 --python。原生代码要编译并跑相关测试。运行时、模型、服务、放置策略和性能变更还要按验证指南做同机对照和端到端验证。

<!-- os:win -->

**Windows · PowerShell**

```powershell
python scripts/dev/preflight.py --title "docs: clarify the working directory"
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
python3 scripts/dev/preflight.py --title "docs: clarify the working directory"
```

<!-- endos -->

[AGENTS.md](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md#pre-pr-self-check) · [Python](https://github.com/wici-ai/inferssd/blob/main/framework/README.md#development-checks) · [CI / E2E](https://github.com/wici-ai/inferssd/blob/main/docs/development/pr-verification.md) · [PR](https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md)

准备公开时，先核对 origin 是自己的副本，执行 git push -u origin HEAD。到 GitHub 比较工作分支和 wici-ai/inferssd 的 main，检查 Files changed。按当前模板写清问题、根因、沿用的机制、验证和限制。迭代时用 Draft，本地检查通过再选 Ready for review。外部贡献可能需要维护者先查看。

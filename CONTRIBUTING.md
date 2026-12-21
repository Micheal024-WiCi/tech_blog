# 参与 InferSSD 贡献者教程

课堂作业可以在本地完成。若希望得到评审，可从教程首页的 GitHub 链接进入当前教程仓库，基于默认分支新建分支或使用 fork。将个人脱敏报告与补丁放在独立目录，例如 `submissions/<alias>/chapter-07.md`，避免覆盖公共示例。选择教程仓库为 PR 目标，标明作业、章节、证据性质和需要反馈的一点。公开前请检查差异。站点不自动收录作业。

教程改进先在[已有问题](https://github.com/Micheal024-WiCi/tech_blog/issues)和[拉取请求](https://github.com/Micheal024-WiCi/tech_blog/pulls)中查重。一个 PR 解决一个问题。课堂模拟不要投给上游。真实引擎问题请参考[课程 agent.md](agent.md)，单独在上游复现、查重和验证。

## 修改什么

- `agent.md` 是课程的贡献指南，`AGENTS.md` 是自动发现入口。修改后检查五语提问摘要、站点、练习包和学习 Skill 的内置副本。迁移时更新 `scripts/community.py` 中的仓库和站点地址，复核文档及指南中的固定链接。

- `docs/chapters/` 对应 00–07 章。每章开头用 `<!-- lesson answer=2 -->` 标出入门题的正确选项序号，保留两个选项和可展开的解释。调整答案时同步更新 `tests/browser.py`。
- `<!-- investigate -->` 后写源码实验。紧接着用对应的 `<a id="c00-kernel"></a>` 和三级标题引出两条路线共用的内核对照。修改标题时同步更新 `docs/compare.md` 和译文。保留源码版本，区分示例、函数预测与真机测量。
- `<!-- journal -->` 和 `<!-- /lesson -->` 之间依次保留笔记标题、入门提示和源码提示。输入框示例在 `scripts/paths.py`。每章末尾保留贡献练习、三个自检项和下一章链接。
- `docs/agents/` 每个客户端一份文档。公共的服务准备说明来自 `index.md`。保留系统标记和共享说明占位符。
- `skills/learn-inferssd/` 是学习助教的源文件。维护者将章节练习改写为独立题面放在 `references/tasks/`，把提示与核对依据单独放入 `references/review/` 的同名文件。网页和 ZIP 共用题面。修改时同步复核对应章节及四种译文，避免复制选项序号、折叠答案和读者笔记。`scripts/coach.py` 只打包列出的文本文件。安装包和提示带有相同的内容指纹，便于核对版本。
- `examples/` 放练习与脱敏示例。`theme/` 控制样式和交互，`scripts/` 负责构建。不要手动提交 `dist/`。
- 修改图片与视频实验时，在[示例环境](docs/guide/media.md)中运行 `python tests/media_lab.py`。它模拟本机 API，实际编码并解码 PNG 和 MP4，检查帧序和输出文件保护。模型效果需要另外实测。
- `locales/` 保存英语、日语、法语和韩语。以中文原文为键，更新受影响的译文，并保留 `⟦0⟧` 等内联元素占位符。可设置 `INFERSSD_COLLECT_TRANSLATIONS=1` 后执行构建，在 `dist/messages.json` 查找当前需要翻译的文案。查看译文时取消该环境变量，再重新构建。
- 运行时、模型和设备兼容性问题请查阅 [InferSSD 的流程](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)。

## 提交和验收

1. Fork 后创建独立分支，或通过页面底部的「编辑此页」修改 Markdown。先在本地阅读改动，新增图片时注明来源与授权。
2. 按 [英文说明](README.md)或[中文说明](README.zh-CN.md) 构建。修改过脚本时运行对应示例。修改过阅读器时还可以运行下方浏览器测试。
3. 打开修改过的页面，检查手机宽度、三个平台的命令、复制和刷新。说明哪些客户端做过实机验证，哪些只核对了文档。
4. 向 main 提交 PR，按[模板](.github/PULL_REQUEST_TEMPLATE.md)附上复现步骤和结果。请勿提交凭据、真实对话、账号、模型文件、绝对路径或本地配置。

```sh
python -m pip install -r tests/requirements.txt
python -m playwright install chromium --only-shell
python tests/browser.py
```

浏览器测试会在本机回环地址启动临时 HTTP 服务。CI 使用只读权限构建和检查 PR。合入 main 后，独立部署任务才会获得 Pages 发布权限。

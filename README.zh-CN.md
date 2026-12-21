# InferSSD 贡献者教程

[English](README.md) · **简体中文** · [日本語](https://micheal024-wici.github.io/tech_blog/ja/) · [Français](https://micheal024-wici.github.io/tech_blog/fr/) · [한국어](https://micheal024-wici.github.io/tech_blog/ko/)

[在线阅读](https://micheal024-wici.github.io/tech_blog/zh-CN/) · [接入 Agent](https://micheal024-wici.github.io/tech_blog/zh-CN/#agents) · [贡献指南](CONTRIBUTING.md) · [InferSSD 主仓库](https://github.com/wici-ai/inferssd)

用一台普通电脑，怎样运行比内存更大的模型？从同一个缓存问题出发，两条路线都可以从第 00 章开始。每章还能展开完整的 macOS、Windows 和 Linux 实操。

初次使用可以先看[入门指南](https://micheal024-wici.github.io/tech_blog/zh-CN/#quickstart)，跟着[安装与启动](docs/guide/install.md)、[模型和客户端](docs/guide/usage.md)、[本地 API](docs/guide/api.md)完成一次对话。了解引擎可读 [SSD 按需读取](docs/guide/features.md)与[专家缓存和设备调度](docs/guide/scheduling.md)。遇到问题可查[命令与接口](docs/guide/reference.md)和[排查步骤](docs/guide/troubleshooting.md)。

每章都在贡献笔记前讲解一项内核行为。[八章内核对照索引](https://micheal024-wici.github.io/tech_blog/zh-CN/#compare)可以按问题跳读。试试[第 02 章的权重复用](https://micheal024-wici.github.io/tech_blog/zh-CN/#c02-kernel)、[第 04 章的读取时间轴](https://micheal024-wici.github.io/tech_blog/zh-CN/#c04-kernel)和[第 05 章的 CPU / GPU 调度](https://micheal024-wici.github.io/tech_blog/zh-CN/#c05-kernel)。[C++17 示例](examples/compare_placement.cpp)用 InferSSD 代价模型复核后两项，无需模型和显卡。

- [零基础体验](https://micheal024-wici.github.io/tech_blog/zh-CN/#c00-start)　用四张纸理解按需读取。跟着八个问题拆解一次对话，学会为下一位读者改好一处说明。浏览器即可。
- [源码研究](https://micheal024-wici.github.io/tech_blog/zh-CN/#c00-source)　从 InferSSD 已合并的缓存 PR 追到真实估算函数，给三层输入写一个回归测试，验证它能发现一字节的误差。仅需 Git 和 Python 3.12。
- [贡献笔记](https://micheal024-wici.github.io/tech_blog/zh-CN/#c07-journal)　按路线导出八章证据。可在本地结课，也可向当前托管教程的仓库提交结课作业 PR。课堂模拟请勿投给内核仓库。

| 章节 | 实践 | 贡献练习 |
| --- | --- | --- |
| [00 下载前做判断](docs/chapters/00-readiness.md) | 估算存储空间 | 选题和查重 |
| [01 第一次对话](docs/chapters/01-first-chat.md) | 启动服务 | 写出可复现的反馈 |
| [02 可重放的请求](docs/chapters/02-replay.md) | 重放 API 请求 | 最小复现 |
| [03 从路由到文件](docs/chapters/03-routing.md) | 计算文件偏移 | 限定改动范围 |
| [04 一次缓存未命中](docs/chapters/04-cache-miss.md) | 比较两种容量 | 补充失败用例 |
| [05 权重在哪里计算](docs/chapters/05-placement.md) | 核对运行后端 | 列出验证边界 |
| [06 读懂请求耗时](docs/chapters/06-timing.md) | 统计不同阶段吞吐 | 审核性能证据 |
| [07 结课实验与 PR](docs/chapters/07-contribution.md) | 完成对照实验 | 提交补丁并回应评审 |

[客户端部署目录](docs/agents/index.md)收录 16 个入口。Gemini CLI、Antigravity 和 Cursor 的面板连接仍标记为即将支持。具体实测范围见[验证记录](docs/verification.md)。

## 图片与视频

[准备环境](docs/guide/media.md) · [图片识别](docs/guide/image-read.md) · [视频理解](docs/guide/video-read.md) · [图片生成](docs/guide/image-gen.md) · [视频生成](docs/guide/video-gen.md)

InferSSD 加载 Qwen3-VL 识别图片和按顺序提取的视频帧。图片生成通过 InferSSD 转发到本机 SD-Turbo，视频生成用 stable-diffusion.cpp 单独运行 Wan。每次只准备一条路线所需的模型。

## 用 AI 陪我学

默认推荐 **WiCi Infer**。在 macOS 或 Windows 上加载模型，也可以在同一台电脑上[启动 InferSSD CLI](https://micheal024-wici.github.io/tech_blog/zh-CN/#install)。点击「在 AI 中打开」，选好练习或小节后核对任务和本机端口。「发送到本机完整对话」会打开本机聊天页并立即提问，任务可能保留在浏览器历史中。「打开空白对话」不会发送任务。

进入实操时，第一道问题可离线查看。点「获取本机提示」后，教程才会查询指定的本机端口。只有加载了一个模型时才会把预览里的任务发送给它。可随时停止，等候超过 45 秒可重试或复制任务。章节与 PR 材料均省去折叠的参考解答。

遇到问题时，选择「在 AI 中打开」→「准备 PR」。本机任务直接附上[课程 agent.md](agent.md) 摘要，外部提问优先引导助手阅读完整指南，离线也能复制全文。若脱离教学示例仍能在最新引擎复现，先核对已有 Issue 和 PR，再向 [wici-ai/inferssd](https://github.com/wici-ai/inferssd) 提独立修复。页面不会代发。

想在桌面端学习，可把任务复制到 Local Assistant 新对话。长材料可选择一个小节，或复制全文后粘贴。离线练习请关闭助手的联网工具。教程不会扫描端口，也不会自动切换到外部服务。要使用 ChatGPT、Claude、Cursor 或 Scira，请选择「其他助手」。

下载[完整练习包](https://micheal024-wici.github.io/tech_blog/zh-CN/exercises/InferSSD-exercises.zip)，解压到新文件夹后再运行示例。「继续」按所选路线的章节和笔记定位，写完八条笔记进入草稿整理。24 项进阶 PR 自检单独计数。

每页顶栏的「在 AI 中打开」支持讲解、实操和排错。选助手前可检查将放入外部链接的提问。内容取自公开教材，不读取笔记、实验报告或自填进度。「复制并打开 ChatGPT」先备份当前提问到剪贴板，再打开预填链接。发送前请核对首行的页面和任务。若出现其他草稿，先保存草稿，再粘贴刚复制的提问。浏览器禁止复制时可手动复制选中文字，再点「打开 ChatGPT」。可从[课程索引](https://micheal024-wici.github.io/tech_blog/zh-CN/llms.txt)读取单页或分路线的材料，也可查阅[完整文本](https://micheal024-wici.github.io/tech_blog/zh-CN/llms-full.txt)。每种语言分别生成，练习分支文件省去折叠的参考答案。

「用 AI 陪我学」与「在 AI 中打开」使用同一面板。点「选章与补充进度」可选择章节和路线，复制带有脱敏进度的学习任务。导出草稿时，选择教程或引擎即可附上对应仓库的 PR 模板。

想持续用同一套提示规则，可在弹窗展开「安装学习 Skill」，或者从仓库复制 [learn-inferssd](skills/learn-inferssd/SKILL.md) 所在的整个目录。构建产物为 `dist/learn-inferssd.zip`。先查看内容，在独立练习项目中解压，避免覆盖已有文件。

| 客户端 | 项目内的入口文件 |
| --- | --- |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md) | `.agents/skills/learn-inferssd/SKILL.md` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/learn-inferssd/SKILL.md` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/learn-inferssd/SKILL.md` |

启用客户端的本地技能支持，在练习项目新开会话，输入「请用 learn-inferssd 带我做第 04 章零基础体验，只问第一步」。如果直接拿到答案，检查是否载入技能和题卡。客户端负责权限控制，建议限制在练习目录内并关闭写入和执行。发给云模型前请删除私人内容。要卸载时移走本次加入的 `learn-inferssd` 目录并重开会话。

## 在本地阅读

使用 Python 3.12，在仓库根目录的虚拟环境中运行以下命令。使用 macOS 或 Linux 时可将 `python` 换成 `python3`。

```sh
python -m pip install -r requirements.txt
python scripts/build.py
python tests/check.py
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

打开[中文预览](http://127.0.0.1:8000/zh-CN/)，也可以直接打开 `dist/zh-CN/index.html`。根目录首次访问默认使用英文，以后会记住你在语言菜单中的选择。静态页面不需要运行推理服务。模型、练习记录与报告保留在读者设备上。清除浏览器数据会清掉勾选和笔记，请先导出草稿。

### 实测素材

[苹果原图](docs/assets/media/apple-4.png)由 InferSSD 调用 SD-Turbo 生成。[黄鸭短片](docs/assets/media/wan-duck.mp4)由独立运行的 Wan 2.1 生成，再用 FFmpeg 合成。编号图卡和红球视频是为 Qwen3-VL 实验制作的输入素材。离线复制网站时，请同时保留各语言目录和 `dist/assets/media/`。

## 贡献与发布

教程文档、示例和阅读器的修改请向本仓库提交。引擎问题请按 [InferSSD 贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)处理。

[Pages 工作流](.github/workflows/pages.yml)在 PR 上执行构建和测试，合入 main 并通过检查后才部署。发布目录只含生成的阅读页。

## 授权

教程文字与代码沿用 [Apache-2.0](LICENSE)。引擎资料及相关许可见 [NOTICE](NOTICE)。[应用面板截图](docs/assets/agent-panel.png)来自 WiCi Infer，用于说明操作与识别客户端，图中商标、图标和产品名称归各自权利人所有。仓库不分发模型、客户端或完整的引擎源码。

<!-- SPDX-License-Identifier: Apache-2.0 -->
# Connect your agent

选择一个客户端，在它的页面中查看安装、连接和验证步骤。先在 [WiCi Infer](https://wici.ai/wici-infer) 加载模型，或按[第 01 章](../chapters/01-first-chat.md)启动命令行服务。连接设置在实际应用中完成，教程只提供指引，不会扫描电脑或改变配置。

## 桌面端接入

1. 在 macOS 或 Windows 的 WiCi Infer 中找到 **On this computer**。先用内置的 Local Assistant 确认模型可以回复。
2. 找到目标应用，查看卡片上的信息提示。若它还在 **Also works with**，先确认已安装对应客户端，再回到面板查看是否被识别。
3. 打开该应用的开关，按面板提示完成连接。新开会话发送一条不涉及私人数据的测试消息，同时在 **See the engine log** 核对这次请求。若要停止使用，关闭对应开关，检查客户端当前选择的模型。

## 命令行与 Linux

Linux 使用 InferSSD CLI。macOS 和 Windows 也可选择这条路线。只有在客户端明确支持自定义 OpenAI 兼容接口时，才可尝试手动连接。桌面面板中的支持状态不能用来推断某个客户端有 Linux 版或允许自定义地址。

| 配置项 | 本课默认值或取值方法 |
| --- | --- |
| Base URL | `http://127.0.0.1:8080/v1`，端口不同请同步调整 |
| 模型 ID | 读取 `GET /v1/models` 返回的 `data[].id`，使用原值 |
| 服务检查 | 先检查 `GET /health`，再按[第 02 章](../chapters/02-replay.md)重放聊天请求 |

以上地址用于同一台机器上的本课 CLI 服务。不要在 Base URL 后重复添加 `/v1`。桌面应用管理的端口以实际面板为准。若只有云服务登录入口，不要把云端密钥填进本地示例。

## 怎样确认连对了

先暂停其他测试请求，记下发送时间。用下方的短问题测试，核对同一时段的引擎日志与客户端模型选择。仅有正确回复不能证明请求经过本机。分享排错记录时去掉个人路径、密钥、原始对话和机器标识。

如果内置助手正常而外部客户端没有请求，优先检查应用版本、接入开关、会话和所选模型。若内置助手也无法生成，先回到[第 01 章](../chapters/01-first-chat.md)排查模型加载。工具调用、文件访问和联网检索应单独验证。

## 本地服务准备

在运行客户端的同一系统里打开终端。已有本地服务时直接检查地址。首次使用可按[第 01 章](../chapters/01-first-chat.md)核对磁盘和内存，再在终端 A 安装 InferSSD。下面的脚本会联网下载并运行，请先核对来源。

[InferSSD · GitHub](https://github.com/wici-ai/inferssd) · [InferSSD · Releases](https://github.com/wici-ai/inferssd/releases)

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsSL https://github.com/wici-ai/inferssd/releases/latest/download/install.sh | sh
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
irm https://github.com/wici-ai/inferssd/releases/latest/download/install.ps1 | iex
```

<!-- endos -->

在终端 A 按[版本检查](../guide/install.md#install-2)设置当前窗口的命令路径。首次运行下方命令会下载约 35.2 GB。已有模型可用第 01 章的 `-m` 命令指定文件。服务启动后保持终端 A 开启。

```console
inferssd serve -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M --port 8080 --context 8192
```

另开终端 B。等健康检查通过后，记录要用的模型 ID。

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/v1/models
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
Invoke-RestMethod 'http://127.0.0.1:8080/health'
(Invoke-RestMethod 'http://127.0.0.1:8080/v1/models').data.id
```

<!-- endos -->

如果没有模型 ID，先检查终端 A 的加载进度、端口与报错。可在[本机聊天页](http://127.0.0.1:8080/)发一条消息作为对照。WSL、容器与远程连接可能有各自的回环地址，建议先在同一系统内完成实验。完成后只在自己启动服务的终端 A 按 `Ctrl+C` 停止。


<!-- directory -->

## 客户端目录

- [Local Assistant](local-assistant.md) · 内置
- [Claude Code (CLI)](claude-code.md) · AI Coding
- [ChatGPT](chatgpt.md) · AI Agent
- [Claude Desktop](claude-desktop.md) · AI Coding
- [Grok Build](grok-build.md) · AI Coding
- [OpenCode](opencode.md) · AI Coding
- [OpenClaw](openclaw.md) · AI Agent
- [Hermes](hermes.md) · AI Agent
- [Pi](pi.md) · AI Coding
- [MiniMax Code](minimax-code.md) · AI Coding
- [Kimi Code](kimi-code.md) · AI Coding
- [DeepSeek Harness](deepseek-harness.md) · AI Coding
- [Oh My Pi](oh-my-pi.md) · AI Coding
- [Gemini CLI](gemini-cli.md) · 即将支持
- [Antigravity](antigravity.md) · 即将支持
- [Cursor](cursor.md) · 即将支持

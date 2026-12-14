<!-- SPDX-License-Identifier: Apache-2.0 -->
# Claude Code (CLI)

在终端里运行 Claude Code。手动部署使用 InferSSD 的 Anthropic Messages 接口。

### 1　安装 Claude Code (CLI)

按 [Claude Code 安装文档](https://code.claude.com/docs/en/setup)选择系统。Windows 建议先装 Git for Windows。

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
irm https://claude.ai/install.ps1 | iex
```

<!-- endos -->

重开终端并执行 `claude --version`。如果 WiCi Infer 在 Windows 运行，先用原生 PowerShell 里的 Claude Code 测试。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **Claude Code (CLI)**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 在新终端的空目录中运行 `claude`，按提示完成首次启动。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

在没有预设云端密钥的新终端中，按 [Claude Code 网关配置](https://code.claude.com/docs/en/llm-gateway)只为这次会话设置服务根地址。客户端会拼接 `/v1/messages`，所以这里不带 `/v1`。

<!-- os:mac linux -->

**macOS / Linux**

```sh
ANTHROPIC_BASE_URL=http://127.0.0.1:8080 ANTHROPIC_AUTH_TOKEN=local-only claude --model "MODEL_ID"
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$env:ANTHROPIC_BASE_URL = 'http://127.0.0.1:8080'
$env:ANTHROPIC_AUTH_TOKEN = 'local-only'
claude --model "MODEL_ID"
```

<!-- endos -->

若出现模型校验失败，检查客户端是否接受自定义模型名。若日志路径有两个 `/v1`，去掉地址末尾的 `/v1`。先验证文本回复，再测工具调用。

### 3　验证本地推理

```text
不要执行命令或读写文件。只解释 git diff --stat 显示什么。
```

预期回答涉及文件改动统计。若本地没有对应请求，先确认终端与桌面应用是否在同一个系统环境中，尤其注意 WSL、SSH 和容器。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 Claude Code (CLI) 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　退出 Claude Code 并关闭本次终端。重新开终端运行 `claude`，检查原来的模型和登录方式。

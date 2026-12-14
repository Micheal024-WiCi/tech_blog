<!-- SPDX-License-Identifier: Apache-2.0 -->
# Grok Build

用 Grok Build 的终端程序 grok 连接本机的 Chat Completions 接口。

### 1　安装 Grok Build

按照 [Grok Build 终端安装指南](https://docs.grok.com/build/overview)安装 CLI。

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsSL https://x.ai/cli/unified/install.sh | bash
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
irm https://x.ai/cli/unified/install.ps1 | iex
```

<!-- endos -->

重开终端，在测试目录执行 `grok --help`，确认命令可用。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **Grok Build**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 从空目录启动 `grok`，如有登录提示，按客户端要求完成首次设置。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

按 [Grok 配置示例](https://docs.grok.com/build/settings)编辑 `~/.grok/config.toml`。设置过 `GROK_HOME` 时使用该目录。将下列模型追加到文件，保留原有默认项。

```toml
[model."inferssd"]
name = "InferSSD"
model = "MODEL_ID"
base_url = "http://127.0.0.1:8080/v1"
env_key = "INFERSSD_GROK_KEY"
api_backend = "chat_completions"
supports_backend_search = false
```

<!-- os:mac linux -->

**macOS / Linux**

```sh
INFERSSD_GROK_KEY=local-only grok
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$env:INFERSSD_GROK_KEY = 'local-only'
grok
```

<!-- endos -->

在模型选择器中选择 **InferSSD**。找不到时核对读取的配置目录和表名 `model`，再重启 grok。

### 3　验证本地推理

```text
不运行代码。Python 中 len([1, 3, 3]) 等于多少？为什么？
```

答案应为 3。若返回工具权限提示，改用纯文字提问，将工具权限与连接故障分开排查。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 Grok Build 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　切回原模型，退出 grok，移除新增的 `[model."inferssd"]` 配置段，关闭测试终端。

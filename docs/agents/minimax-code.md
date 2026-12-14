<!-- SPDX-License-Identifier: Apache-2.0 -->
# MiniMax Code

通过 mcode 注册并测试自定义提供方。连接测试通过后再进入对话。

### 1　安装 MiniMax Code

使用 [MiniMax Code 官方安装脚本](https://github.com/MiniMax-AI/minimax-code#readme)。

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsSL https://filecdn.minimax.chat/public/install.sh | bash
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
irm https://filecdn.minimax.chat/public/install.ps1 | iex
```

<!-- endos -->

重开终端执行 `mcode provider add --help`，确认支持 `--api-format` 和 `--use`。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **MiniMax Code**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 运行 `mcode`，用 `/model` 检查当前提供方和模型。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

在 [mcode 自定义提供方](https://github.com/MiniMax-AI/minimax-code/blob/main/docs/examples.md)中使用 `openai-completions`。先运行 `mcode provider list --json`，确保测试名 `inferssd` 还未使用。下面的 `--use` 会测试连接并切换默认模型。

<!-- os:mac linux -->

**macOS / Linux**

```sh
export INFERSSD_MCODE_KEY=local-only
mcode provider add --name inferssd --base-url http://127.0.0.1:8080/v1 --api-format openai-completions --model "MODEL_ID" --api-key-env INFERSSD_MCODE_KEY --use
mcode
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$env:INFERSSD_MCODE_KEY = 'local-only'
mcode provider add --name inferssd --base-url http://127.0.0.1:8080/v1 --api-format openai-completions --model "MODEL_ID" --api-key-env INFERSSD_MCODE_KEY --use
mcode
```

<!-- endos -->

确认添加成功后在 `/model` 查找 `inferssd`。测试失败时先查本机日志和模型名。后续在其他终端启动前，需要重新设置同名环境变量。

### 3　验证本地推理

```text
请指出 Python 表达式 128 / (t256 - t128) 在哪种情况下会除以零。
```

预期指出两个时间点相等。若普通回复可用而文件操作失败，分别记录模型与工具权限检查结果。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 MiniMax Code 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　在 `/model` 选回原模型，进入 `/provider` 管理新添加的提供方，退出并关闭测试终端。

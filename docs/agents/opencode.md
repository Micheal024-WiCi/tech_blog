<!-- SPDX-License-Identifier: Apache-2.0 -->
# OpenCode

在独立测试目录为 OpenCode 增加一个 InferSSD 提供方，保留原项目的设置。

### 1　安装 OpenCode

先安装 [Node.js](https://nodejs.org/)，按 [OpenCode 安装指南](https://opencode.ai/docs/)安装终端版。

```console
npm install -g @opencode/cli
opencode --version
```

以下配置适用于官方文档使用 `providers` 和 `package` 的版本。若已装旧版本，先核对版本对应的配置格式。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **OpenCode**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 在测试目录启动 `opencode`，用 `/models` 核对 WiCi Infer 提示的模型。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

在空目录新建 `opencode.jsonc`，按 [OpenCode 自定义提供方](https://opencode.ai/docs/providers/)写入下面的内容。模型 ID 是 `models` 的键，显示名可自定。

```json
{
  "$schema": "https://opencode.ai/config.json",
  "providers": {
    "inferssd": {
      "name": "InferSSD",
      "env": ["INFERSSD_OPENCODE_KEY"],
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": { "baseURL": "http://127.0.0.1:8080/v1" },
      "models": { "MODEL_ID": { "name": "Local model" } }
    }
  }
}
```

在这个文件所在目录运行以下命令。

<!-- os:mac linux -->

**macOS / Linux**

```sh
INFERSSD_OPENCODE_KEY=local-only opencode
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$env:INFERSSD_OPENCODE_KEY = 'local-only'
opencode
```

<!-- endos -->

输入 `/models`，搜索 `InferSSD`，选择 **Local model**。找不到时，检查当前目录是否正确、文件是否保存成了 `.txt`，以及版本是否支持上述字段。

### 3　验证本地推理

```text
只输出下面这段 Python 的结果，不执行命令：sorted([3, 1, 2])
```

预期为 [1, 2, 3]。若模型列表里有同名项，核对提供方与服务地址，不要只按显示名判断。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 OpenCode 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　先在 `/models` 里切回原模型，退出并关闭终端。将新建的测试配置移出该目录，已有文件则恢复备份。

<!-- SPDX-License-Identifier: Apache-2.0 -->
# Kimi Code

给 Kimi Code CLI 添加一个本机模型别名，在启动时指定它。

### 1　安装 Kimi Code

按 [Kimi Code CLI 安装指南](https://moonshotai.github.io/kimi-code/en/guides/getting-started)安装。

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsSL https://code.kimi.ai/kimi-code/install.sh | bash
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
irm https://code.kimi.ai/kimi-code/install.ps1 | iex
```

<!-- endos -->

重开终端执行 `kimi --version`。以下示例针对使用 `~/.kimi-code/config.toml` 的 Kimi Code CLI。旧版 Kimi CLI 的目录和协议名称可能不同。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **Kimi Code**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 运行 `kimi`，在新会话里检查当前模型，再做下方测试。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

在 `~/.kimi-code/config.toml` 追加以下两个表。按[提供方文档](https://moonshotai.github.io/kimi-code/en/configuration/providers)用 `openai` 对接 Chat Completions。`max_context_size` 是示例值，根据本次服务启动日志里的实际上下文容量调整，不能超过它。

```toml
[providers.inferssd]
type = "openai"
base_url = "http://127.0.0.1:8080/v1"
api_key = "local-only"

[models."local-test"]
provider = "inferssd"
model = "MODEL_ID"
max_context_size = 8192
```

在测试目录用[会话参数](https://moonshotai.github.io/kimi-code/en/reference/kimi-command)指定别名。

```console
kimi --model local-test
```

若报别名不存在，检查配置目录和 `[models."local-test"]`。若服务返回模型找不到，检查 `model` 的实际值。

### 3　验证本地推理

```text
输出一条 Python 断言，验证列表 slots 等于 [1, 3]。不要修改文件。
```

预期类似 assert slots == [1, 3]。若短请求成功但长输入失败，记录输入长度和上下文限制，再检查引擎日志中的错误。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 Kimi Code 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　退出后直接运行 `kimi`，不加 `--model`。确认原模型正常后，可移除新增的两个配置表。

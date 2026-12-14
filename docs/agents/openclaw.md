<!-- SPDX-License-Identifier: Apache-2.0 -->
# OpenClaw

让同机的 OpenClaw 网关调用 InferSSD，从本地控制台发第一条消息。

### 1　安装 OpenClaw

按 [OpenClaw 安装说明](https://github.com/openclaw/openclaw#readme)准备合适版本的 Node.js，例如 24.22.1 或更高的 24.x。运行安装和版本检查。

```console
npm install -g openclaw@latest --allow-scripts=openclaw
openclaw --version
```

首次使用运行 `openclaw onboard`，按向导配置本机网关。暂时跳过外部渠道与自动任务。已有网关先检查 `openclaw gateway status`。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **OpenClaw**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 确认网关和面板在同一系统里。运行 `openclaw dashboard`，从控制台新建测试对话。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

打开 `~/.openclaw/openclaw.json`。按[官方自定义提供方示例](https://docs.openclaw.ai/gateway/config-tools/custom-providers)合并 `models.providers.inferssd` 和 `agents.defaults.model.primary`，保存原默认模型。下例只列模型相关字段，不要覆盖向导生成的网关设置。

```json
{
  "models": {
    "mode": "merge",
    "providers": {
      "inferssd": {
        "baseUrl": "http://127.0.0.1:8080/v1",
        "api": "openai-completions",
        "auth": "none",
        "models": [{ "id": "MODEL_ID", "name": "InferSSD" }]
      }
    }
  },
  "agents": {
    "defaults": { "model": { "primary": "inferssd/MODEL_ID" } }
  }
}
```

执行 `openclaw config validate`。通过后，若网关已运行，确认配置已重载。若未运行，执行 `openclaw gateway run` 并保留窗口。另开终端执行 `openclaw dashboard`，新建对话，核对当前模型的前缀为 `inferssd/`。已有模型白名单时，还需在 `agents.defaults.models` 允许同一个完整模型名。

### 3　验证本地推理

```text
只在本对话回复“本地测试完成”，不要调用工具或发消息。
```

核对本轮日志。若客户端在另一个容器或主机中，回环地址指向客户端所在环境，不能直接照搬宿主机地址。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 OpenClaw 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　恢复原默认模型和白名单，移除新增的提供方，再验证配置。只对本次手动启动的前台网关按 `Ctrl+C`。

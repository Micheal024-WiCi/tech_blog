<!-- SPDX-License-Identifier: Apache-2.0 -->
# Hermes

通过 Hermes 的交互式模型向导接入本机服务，不需要手写 YAML。

### 1　安装 Hermes

按 [Hermes Agent 安装说明](https://github.com/NousResearch/hermes-agent#readme)执行对应命令。

<!-- os:mac linux -->

**macOS / Linux**

```sh
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
iex (irm https://hermes-agent.nousresearch.com/install.ps1)
```

<!-- endos -->

重开终端，执行 `hermes --help`。若你使用多个 Hermes 配置，先确认当前配置和原有模型。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **Hermes**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 在终端启动 `hermes`。第一次测试使用全新对话，不接入消息平台。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

按 [Hermes 提供方指南](https://hermes-agent.nousresearch.com/docs/integrations/providers)运行模型向导。

```console
hermes model
```

1. 选择 **Custom endpoint**，在接口地址填入 `http://127.0.0.1:8080/v1`。协议选 OpenAI Chat Completions（若有此选项）。
2. 本课无鉴权服务如需填 Key，使用 `local-only`。从列表选本机 ID，或在自定义模型名处输入 `MODEL_ID`，保存。
3. 退出向导，运行 `hermes`，检查会话显示的模型。若自动发现失败，回到上面的模型列表命令核对端口与 ID。辅助模型如图像和摘要可能另走其他提供方，先只测纯文本。

### 3　验证本地推理

```text
只根据这句话提取容量数字，不调用工具：缓存有 3 个槽位。
```

预期回答 3。若只有旧会话失败，用新会话重放同一输入，比较两次是否都到达引擎。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 Hermes 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　再次执行 `hermes model`，选回之前的提供方和模型，重开会话。

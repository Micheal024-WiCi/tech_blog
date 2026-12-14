<!-- SPDX-License-Identifier: Apache-2.0 -->
# Pi

用 Pi 的 models.json 注册本机模型。Pi 和 Oh My Pi 分别读取自己的配置。

### 1　安装 Pi

先安装 Node.js 22.19 或更高版本，再按 [Pi 快速开始](https://docs.pi.dev/latest/quickstart)安装。

```console
node --version
npm install -g --ignore-scripts @earendil-works/pi-coding-agent
pi --version
```

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **Pi**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 运行 `pi`，输入 `/model` 确认选中的模型。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

按 [Pi 模型文档](https://docs.pi.dev/latest/models)创建或编辑 `~/.pi/agent/models.json`。已有 `providers` 时只合并其中的 `inferssd` 项。

```json
{
  "providers": {
    "inferssd": {
      "baseUrl": "http://127.0.0.1:8080/v1",
      "api": "openai-completions",
      "apiKey": "local-only",
      "models": [{ "id": "MODEL_ID" }]
    }
  }
}
```

运行 `pi`，输入 `/model` 重新加载列表。搜索 `inferssd` 并选中本次的 ID。若列表为空，检查 JSON 是否多了尾逗号，以及配置是否放在 `.pi/agent` 下。

### 3　验证本地推理

```text
只读这段表达式，给出结果：128 / (33 - 17)。
```

预期为 8。若没有对应日志，确认启动的客户端与所选卡片一致，再核对本次会话的模型。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 Pi 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　用 `/model` 切回原模型，移除 `providers.inferssd`，再打开一次模型列表确认已生效。

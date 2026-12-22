<!-- SPDX-License-Identifier: Apache-2.0 -->
# DeepSeek Harness

运行 DeepSeek Harness 的本地 Web 界面，通过自定义模型表单接入 InferSSD。

### 1　安装 DeepSeek Harness

准备 [Node.js](https://nodejs.org/)，在空白测试目录按 [DeepSeek Harness 快速开始](https://github.com/deepseek-ai/deepseek-harness#run)启动开发预览版。首次运行 npx 会下载工具。

```console
npx @deepseek-ai/dsh web
```

保留这个终端。打开终端打印的网址，默认是 [本机 3080 端口](http://127.0.0.1:3080/)。这是 Harness 界面，模型服务另用 8080 端口。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **DeepSeek Harness**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 回到 Harness 页面，通过 **Choose workspace** 选择空白测试目录，再新建会话。若临时运行的 npx 实例没有被识别，可走下方手动配置。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

按[模型配置指南](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/providers.md)打开 **Settings → Models → Add model provider → Custom model API**。

| 表单字段 | 填入内容 |
| --- | --- |
| Provider ID | `inferssd`，保存后不可改名 |
| Display name | `InferSSD` |
| Base URL | `http://127.0.0.1:8080/v1` |
| API protocol | OpenAI Chat Completions |
| API key | `local-only` |

点击 **Fetch available models**，勾选 `MODEL_ID`。列表为空时手工添加同一个 ID，保存提供方。用 **Choose workspace** 选择空白目录，在模型选择器切到 InferSSD 后创建新会话。旧会话可能继续使用原模型。

### 3　验证本地推理

```text
从 96 MiB 降到 64 MiB，减少了多少 MiB？只给数值和单位。
```

预期为 32 MiB。客户端名称与实际加载的模型是两件事，排查时分别记录两者。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 DeepSeek Harness 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　从模型选择器切回原模型，在 Models 中移除新建的提供方。用 `Ctrl+C` 停止本次启动的 Harness。

<!-- SPDX-License-Identifier: Apache-2.0 -->
# Oh My Pi

单独为 omp 写一份 YAML 模型配置，和 Pi 的 JSON 配置分开管理。

### 1　安装 Oh My Pi

按 [Oh My Pi 安装说明](https://github.com/can1357/oh-my-pi#readme)准备 [Bun](https://bun.sh/) 1.4.4 或更新版本。

```console
bun --version
bun install -g @oh-my-pi/pi-coding-agent
omp --version
```

确认能执行的是 `omp`。

<!-- os:mac win -->

### 2A　通过 WiCi Infer 连接

1. 在 [WiCi Infer](https://wici.ai/wici-infer) 加载本地模型，用 **Local Assistant → Open** 确认能回复。
2. 在 **On this computer** 找到 **Oh My Pi**，查看卡片的提示并开启开关。如果仍在 **Also works with**，确认客户端已安装在同一系统并重新打开面板。
3. 运行 `omp`，用 `/model` 检查当前对话的默认模型。连接完成后直接跳到第 3 步。若改走手动配置，先关闭本卡片的开关。

<!-- endos -->

### 2B　手动连接 InferSSD

先启动本机服务，查询 `/v1/models`，将下方的 `MODEL_ID` 换成返回的 `data[].id`。如有多个模型，只选一个。

<!-- setup -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

按 [Oh My Pi 模型配置](https://github.com/can1357/oh-my-pi/blob/main/docs/models.md)编辑 `~/.omp/agent/models.yml`。若已用 `models.yaml` 或自定义配置目录，就在原文件中合并。缩进用空格。

```yaml
providers:
  inferssd:
    baseUrl: http://127.0.0.1:8080/v1
    api: openai-completions
    apiKey: INFERSSD_OMP_KEY
    models:
      - id: "MODEL_ID"
        name: "InferSSD"
```

<!-- os:mac linux -->

**macOS / Linux**

```sh
INFERSSD_OMP_KEY=local-only omp
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$env:INFERSSD_OMP_KEY = 'local-only'
omp
```

<!-- endos -->

在 `/model` 里为默认对话选择 **InferSSD**。若只改了其他角色的模型，普通对话仍可能走原来的提供方。

### 3　验证本地推理

```text
只回答数字：两个槽位都受到保护时，还剩几个空槽位？
```

预期为 0。若只有 Pi 的请求能到达，不要将它计作 Oh My Pi 的验证结果。

对照发送时间和模型名，在 **See the engine log** 或运行 InferSSD 的终端确认收到本轮生成请求。

### 4　恢复原配置

<!-- os:mac win -->

**桌面接入**　在 WiCi Infer 中关闭 Oh My Pi 的开关，再重新打开客户端。

<!-- endos -->

**手动接入**　恢复原默认对话模型，退出 omp，移除新增的 `inferssd` 段并关闭测试终端。

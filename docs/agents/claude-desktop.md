<!-- SPDX-License-Identifier: Apache-2.0 -->
# Claude Desktop

macOS 和 Windows 可通过 WiCi Infer 面板连接 Claude Desktop 桌面客户端。

<!-- os:mac win -->

### 1　安装并启动桌面应用

1. 从 [WiCi Infer 官网](https://wici.ai/wici-infer)安装与你的系统匹配的版本。启动后选择一个本机模型，等模型加载完成，用 **Local Assistant → Open** 测试一轮。
2. 从 [Claude Desktop 官方下载页](https://claude.com/download)选择桌面应用安装包。macOS 打开磁盘映像并将应用拖到“应用程序”，Windows 运行安装包。启动后按提示完成登录或首次设置，确认能打开空白对话。
3. 回到 WiCi Infer，在 **On this computer** 找到 **Claude Desktop**。若仍在 **Also works with**，检查安装位置和系统用户，重启客户端与 WiCi Infer 再看一次。

### 2　启用 Claude Desktop

找到 **Claude Desktop** 卡片，查看 ⓘ 的提示，开启接入。按提示重新打开桌面应用，创建一个无附件的新对话。终端的 **Claude Code (CLI)** 开关保持原样。

这里走桌面面板。不要把推理地址写进 MCP 工具配置，也无需给桌面应用设置终端变量。

### 3　验证本地推理

```text
把“先检查模型，再打开对话”改写为两条简短步骤。
```

如果终端请求可以到达而桌面对话没有记录，分别检查两张卡片。桌面与 CLI 的验证结果需要分开记录。

同时核对本次请求的时间、模型和本机日志。

### 4　恢复原连接

关闭 **Claude Desktop** 的开关，完全退出并重新启动桌面应用。单独确认原会话及模型选择。

<!-- endos -->

<!-- os:linux -->

### Linux 上的接入范围

本页的 Claude Desktop 接入依赖 WiCi Infer 桌面面板。Linux 下暂时没有这条面板路径。若只想验证本机推理，可以在下面启动 InferSSD，打开[本机聊天页](http://127.0.0.1:8080/)发送同一个问题。此步骤只能验证引擎，无法证明 Claude Desktop 已接入。

<!-- service -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

```text
把“先检查模型，再打开对话”改写为两条简短步骤。
```

在运行服务的终端核对本次请求和发送时间。完成后可按 `Ctrl+C` 结束本次启动的服务。

<!-- endos -->

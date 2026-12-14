<!-- SPDX-License-Identifier: Apache-2.0 -->
# ChatGPT

macOS 和 Windows 可通过 WiCi Infer 面板连接 ChatGPT 桌面客户端。

<!-- os:mac win -->

### 1　安装并启动桌面应用

1. 从 [WiCi Infer 官网](https://wici.ai/wici-infer)安装与你的系统匹配的版本。启动后选择一个本机模型，等模型加载完成，用 **Local Assistant → Open** 测试一轮。
2. 从 [ChatGPT 官方下载页](https://chatgpt.com/download/)安装本机客户端。Windows 可按下载页跳转到应用商店安装，macOS 打开安装包后将应用拖到“应用程序”。启动后按提示完成登录或首次设置，确认能打开空白对话。
3. 回到 WiCi Infer，在 **On this computer** 找到 **ChatGPT**。若仍在 **Also works with**，检查安装位置和系统用户，重启客户端与 WiCi Infer 再看一次。

### 2　启用 ChatGPT

点击 **ChatGPT** 旁的 ⓘ，核对支持的版本与会话入口。打开这张卡片的开关，完成面板要求的授权或重启步骤，再从提示指定的入口新建纯文本对话。

不要在 ChatGPT 网页或手机端寻找这个开关。若面板未识别桌面应用，先暂停接入。本教程没有可在 ChatGPT 网页中填写的本地 Base URL。

### 3　验证本地推理

```text
请用一句话解释什么是固态硬盘。
```

对照引擎日志和发送时间。若没有本地请求，回到卡片确认支持的客户端和使用入口。不要把登录成功当作已接入本地模型。

同时核对本次请求的时间、模型和本机日志。

### 4　恢复原连接

在 WiCi Infer 中关掉 **ChatGPT** 卡片的开关，退出并重新打开桌面应用，用新对话检查原模型。

<!-- endos -->

<!-- os:linux -->

### Linux 上的接入范围

本页的 ChatGPT 接入依赖 WiCi Infer 桌面面板。Linux 下暂时没有这条面板路径。若只想验证本机推理，可以在下面启动 InferSSD，打开[本机聊天页](http://127.0.0.1:8080/)发送同一个问题。此步骤只能验证引擎，无法证明 ChatGPT 已接入。

<!-- service -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

```text
请用一句话解释什么是固态硬盘。
```

在运行服务的终端核对本次请求和发送时间。完成后可按 `Ctrl+C` 结束本次启动的服务。

<!-- endos -->

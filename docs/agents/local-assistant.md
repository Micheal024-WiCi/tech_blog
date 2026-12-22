<!-- SPDX-License-Identifier: Apache-2.0 -->
# Local Assistant

Local Assistant 随 WiCi Infer 安装，可以用来检查引擎是否已经能生成回复。

<!-- os:mac win -->

### 1　安装 WiCi Infer 并加载模型

1. 打开 [WiCi Infer 下载页](https://wici.ai/wici-infer)，按系统选择 macOS 或 Windows 版本。确认设备符合下载页要求，在 macOS 上将应用放入“应用程序”，在 Windows 上运行安装程序。
2. 首次启动后选择设备能容纳的模型。未下载时先完成下载，再加载模型，等待引擎就绪。
3. 打开应用面板，检查 **On this computer → Local Assistant** 是否显示 **On · Local model**。若还未就绪，先看 **See the engine log** 中的加载进度或内存错误。

### 2　打开内置助手

点击 **Open**，新建一个不含历史记录的会话。保持引擎日志打开，记下测试时间。此路径由桌面端管理服务端口，无需另开 CLI。

<!-- endos -->

<!-- os:linux -->

### Linux　启动本机聊天页

Linux 可以用 InferSSD 自带的浏览器聊天页完成相同测试。Local Assistant 卡片仅在 WiCi Infer 桌面面板中显示。

<!-- service -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

启动后打开 [http://127.0.0.1:8080/](http://127.0.0.1:8080/)，新建对话，保持运行服务的终端可见。

<!-- endos -->

### 验证本地推理

```text
只回答数字，2 加 3 等于几？
```

应得到 5。若一直在等待，先检查模型是否已就绪，再看引擎日志。若这一步不通，暂时不用改其他客户端。

同时核对本次请求的时间、模型和本机日志。

[回到首页，自由选学 →](../index.md#home-1)

### 结束测试

关闭对话窗口。若要释放模型占用的资源，在桌面端停止模型，或在本次启动 CLI 的终端按 `Ctrl+C`。

<!-- SPDX-License-Identifier: Apache-2.0 -->
# Antigravity

WiCi Infer 面板标记为即将支持。可以先部署 Antigravity 客户端并检查本地环境。

### 1　安装 Antigravity

从 [Antigravity 下载页](https://antigravity.google/download/)选择对应系统和处理器架构。以下以 IDE 为例。

<!-- os:mac -->

**macOS**　打开下载包，把应用放进“应用程序”，从启动台打开。

<!-- endos -->

<!-- os:win -->

**Windows**　运行对应架构的安装程序，完成后从开始菜单打开。

<!-- endos -->

<!-- os:linux -->

**Linux**　按下载页给出的发行版说明安装对应的软件包，从应用菜单启动。

<!-- endos -->

### 2　验证工作区与引擎

完成[首次设置](https://antigravity.google/docs/getting-started/?tab=ide)，选择空白测试目录，创建一个普通文本文件，确认能在编辑器重新打开。再独立检查 InferSSD 服务。

<!-- service -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

### 3　确认接入状态

当前面板尚未开放该开关。IDE 可以打开项目或识别文件，不能证明推理请求已到达本机。需要本地编码对话时可以先用 OpenCode。

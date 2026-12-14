<!-- SPDX-License-Identifier: Apache-2.0 -->
# Cursor

WiCi Infer 面板标记为即将支持。现阶段可在 Cursor 中准备教程工作区并独立检查引擎。

### 1　安装 Cursor

打开 [Cursor 下载页](https://cursor.com/download)，确认架构后安装桌面编辑器。

<!-- os:mac -->

**macOS**　选择 Apple Silicon、Intel 或通用安装包，打开后把 Cursor 拖入“应用程序”。

<!-- endos -->

<!-- os:win -->

**Windows**　选择 x64 或 ARM64 安装程序，个人安装可选 User，完成后从开始菜单启动。

<!-- endos -->

<!-- os:linux -->

**Linux**　选择与发行版对应的 deb 或 RPM 包，用系统软件管理器安装。使用 AppImage 时在文件属性中允许执行，再打开。

<!-- endos -->

### 2　验证编辑器与引擎

新建空目录，下载 [cache_walk.py](../../examples/cache_walk.py) 放入其中，在 Cursor 中打开这个文件夹。确认能看到 Python 代码。再打开集成终端，单独检查本机服务。

<!-- service -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

### 3　确认接入状态

在 Cursor 的终端里访问 8080 只证明终端能连上引擎。当前面板没有开放 Cursor 接入，不要为测试把本机服务暴露到公网。需要立即做代码问答可以从 Claude Code 页面开始。

<!-- SPDX-License-Identifier: Apache-2.0 -->
# 安装与首次启动

先看目标 SSD 的可用空间。本课的 Qwen4 示例有两片 GGUF，共约 35.2 GB。建议为模型留 40 GiB，系统和缓存另留余量。内存预算还要看启动检查。

[检查设备](../chapters/01-first-chat.md#c01-1) · [官方安装说明](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md)

## 安装命令行工具

下面的命令会联网下载并运行官方安装脚本。确认来源后只执行自己系统的一组。已经装好 CLI 的读者可直接检查版本。

**macOS 15+ · Apple silicon / Linux · Bash**

Linux 安装器会本地编译。准备 Git、Python 3.9+ 与 venv、C/C++ 编译器，再按显卡检查 CUDA 或 ROCm。常规启动要有 systemd 和 cgroup v2，容器另查官方说明。

```sh
curl -fsSL https://github.com/wici-ai/inferssd/releases/latest/download/install.sh | sh
```

**Windows 10/11 x64 · PowerShell**

```powershell
irm https://github.com/wici-ai/inferssd/releases/latest/download/install.ps1 | iex
```

## 确认版本并启动网页服务

重新打开终端。第一行应输出版本。第二行下载或复用课程模型，启动后保持窗口打开。已用桌面端加载模型时，先确认是否需要另开服务。

```console
inferssd --version
inferssd serve -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M --port 8080
```

## 发出第一条消息

健康检查返回 ok 后打开本机聊天页，试算 2 + 3。结束时回到启动服务的终端按 Ctrl+C。若改过端口，后续网址和命令也要一起改。

[健康检查](http://127.0.0.1:8080/health) · [本机聊天页](http://127.0.0.1:8080/) · [常见问题](troubleshooting.md)

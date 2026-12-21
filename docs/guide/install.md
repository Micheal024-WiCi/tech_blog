<!-- SPDX-License-Identifier: Apache-2.0 -->
# 安装与首次启动

先看目标 SSD 的可用空间。本课的 Qwen4 示例有两片 GGUF，共约 35.2 GB。建议为模型留 40 GiB，系统和缓存另留余量。内存预算还要看启动检查。

[检查设备](../chapters/01-first-chat.md#c01-1) · [官方安装说明](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md)

先开两个终端。窗口 A 安装内核、启动模型，窗口 B 验证回答。只想学原理时可以跳过下载。

[已有两片 GGUF，直接从本地启动](../chapters/01-first-chat.md#c01-2) · [不下载模型，先做四张纸实验](../chapters/00-readiness.md#c00-start)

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

窗口 A 重新打开终端，先单独确认版本。只装好内核还没有启动模型。找不到命令时，先看下方排障。

```console
inferssd --version
```

[Windows 找不到命令或路径](troubleshooting.md#troubleshooting-1) · [检查已有模型和端口](../chapters/01-first-chat.md#c01-2)

只有需要下载或复用课程模型时才运行下一行。首次可能下载约 35.2 GB。已有服务时跳到窗口 B 检查。窗口 A 在服务运行期间保持打开。

```console
inferssd serve -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M --port 8080
```

## 发出第一条消息

在窗口 B 检查服务和模型。还在加载时可能暂时返回 503。等窗口 A 显示就绪，再试一次。

[复制健康检查命令](../chapters/01-first-chat.md#c01-3) · [用命令行验证加法并保存结果](../chapters/02-replay.md#c02-2)

健康检查返回 ok 后打开本机聊天页，试算 2 + 3。结束时回到启动服务的终端按 Ctrl+C。若改过端口，后续网址和命令也要一起改。

[健康检查](http://127.0.0.1:8080/health) · [本机聊天页](http://127.0.0.1:8080/) · [常见问题](troubleshooting.md)

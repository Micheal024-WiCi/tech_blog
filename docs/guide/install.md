<!-- SPDX-License-Identifier: Apache-2.0 -->
# 安装与首次启动

第一次试用可以先下载约 105 MB 的小模型，确认本机能回复消息。想跟课做中文陪学，再用两片共约 35.2 GB 的 Qwen4。建议为 Qwen4 留 40 GiB，系统和缓存另留余量。内存预算还要看启动检查。

想用图形界面？macOS 和 Windows 用户可以改用 [WiCi Infer 桌面端](../agents/local-assistant.md)，无需再执行下方命令。

[检查设备](../chapters/01-first-chat.md#c01-1) · [官方安装说明](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md)

先开两个终端。窗口 A 安装内核、启动模型，窗口 B 验证回答。只想学原理时可以跳过下载。

[不下载模型，先做四张纸实验](../chapters/00-readiness.md#c00-start)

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

留在窗口 A。按系统执行下面一组，看到 inferssd 和版本号再往下走。这里只设置当前窗口，重开终端时再执行这一组即可，无需重新安装。

**Windows · PowerShell**

看到 Installed 后，把下方整段复制到同一窗口。它使用安装包里的程序，避免中文路径在不同终端编码下被误读。自定义安装时，确认第一行选中了你的安装目录。

```powershell
$root = if ($env:INFERSSD_HOME) { $env:INFERSSD_HOME } else { Join-Path $env:LOCALAPPDATA 'inferssd' }
$bin = Join-Path $root 'current\bin'
$resources = Join-Path $root 'current\engine-resources.json'
if (!(Test-Path -LiteralPath "$bin\inferssd.exe") -or !(Test-Path -LiteralPath $resources)) {
    throw 'Check the installation directory.'
}
$env:INFERSSD_RESOURCES = $resources
$env:Path = "$bin;$env:Path"
Get-Command inferssd
inferssd --version
```

**macOS / Linux · 终端**

```sh
export PATH="$HOME/.local/bin:$PATH"
inferssd --version
```

[Windows 找不到命令或路径](troubleshooting.md#troubleshooting-1) · [检查已有模型和端口](../chapters/01-first-chat.md#c01-2)

[已有两片 GGUF，直接从本地启动](../chapters/01-first-chat.md#c01-local)

**只启动一次。** 已有服务直接去窗口 B。已有两片文件时用上方本地启动链接。首次下载从下面两条命令中选一条。保持窗口 A 打开，下载完成后它会自动加载模型。

**快速试用 · SmolLM2 · 约 105 MB**

先用[小模型](https://huggingface.co/QuantFactory/SmolLM2-135M-Instruct-GGUF/blob/main/SmolLM2-135M-Instruct.Q4_K_M.gguf)验证下载、启动和回复。它的中文和算术能力有限，不能用它的答案判断安装是否成功。

```console
inferssd serve -hf QuantFactory/SmolLM2-135M-Instruct-GGUF:Q4_K_M --port 8080 --context 2048
```

**课程实操 · Qwen4 · 约 35.2 GB**

下载时进度条按完成的文件计数。长时间显示 0/2 时先看网络和磁盘活动。若要中断，按 Ctrl+C，等终端返回后再运行同一条命令。保留原下载目录，客户端会检查已有文件。

```console
inferssd serve -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M --port 8080 --context 8192
```

## 发出第一条消息

另开窗口 B，按系统检查。正常时先看到 ok，再找到模型 ID。下载或加载期间可能连不上或返回 503，先看窗口 A 是否还在运行，稍后在 B 重试。

**Windows · PowerShell**

```powershell
$base = 'http://127.0.0.1:8080'
(Invoke-RestMethod "$base/health").status
(Invoke-RestMethod "$base/v1/models").data.id
```

**macOS / Linux · 终端**

```sh
curl -fsS http://127.0.0.1:8080/health
echo
curl -fsS http://127.0.0.1:8080/v1/models
echo
```

[怎么看检查结果](../chapters/01-first-chat.md#c01-3) · [用命令行验证加法并保存结果](../chapters/02-replay.md#c02-2)

打开[本机聊天页](http://127.0.0.1:8080/)，新建对话，确认模型名。页面标题可能显示 llama.cpp。请更新至最新内核。若改过端口，网址和检查命令都要改。

**SmolLM2**　发送下面的英文测试句，收到非空回复即可。要换成课程模型，先在窗口 A 按 Ctrl+C，等命令提示符回来，再启动 Qwen4。

```text
Reply with the word hello.
```

**Qwen4**　发送下面的问题。

```text
只回答数字，2 加 3 等于几？
```

课程模型应回答 5。要用本机陪学，请保持窗口 A 运行，回到章节开头，点击顶栏的「在 AI 中打开」。结束时在 A 按 Ctrl+C，等命令提示符再次出现。

[健康检查](http://127.0.0.1:8080/health) · [本机聊天页](http://127.0.0.1:8080/) · [常见问题](troubleshooting.md)

收到第一条回复后，可以继续学习[如何使用 InferSSD](usage.md)，也可以回到首页[自由选学](../index.md#home-1)。

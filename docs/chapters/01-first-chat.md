<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)　/　01　入门

# 第一次对话：让本机的 Qwen4 回答一道加法题

<!-- lesson answer=1 -->
### 看懂第一次对话，只要找三个信号

浏览器让你输入问题，本机服务负责接收问题，引擎用模型算出回答。先读一次已有的 Windows 记录。下方的三行是按时间整理的摘要，你现在不用安装任何东西。

终端就是能输入命令的窗口。要自己试，Mac 按 ⌘ 和空格搜“终端”，Windows 从开始菜单打开 PowerShell，Linux 从应用菜单打开终端。开两个窗口，A 保持服务运行，B 做检查。每次只复制自己系统的一段，按回车，等结果。

已运行实例的两片文件 / 就绪 / 最终回答

```text
GGUF   23,664,328,800 B + 11,520,258,240 B
GET /health   ok
2 + 3   →   5
```

**哪一项能确认这次加法已经答对了？**

- 最终回答为 5
- 健康检查返回 ok

<details><summary>先猜一次，再看解释</summary>

两个文件都在，说明材料齐了。ok 说明服务已就绪。要判断结果，发送“只回答数字，2 加 3 等于几？”，等 Stop 变回 Send，再核对 5。若只有前两项，先别标记对话成功。

</details>

<!-- investigate -->
### 在干净副本里跑第一个上游测试

在空目录打开终端。以下命令只下载代码和测试依赖。固定到课程核对过的提交，建立本地练习分支。虚拟环境把练习用的 Python 包放在这个目录里。后续源码练习都在 inferssd 目录运行。

```sh
git clone https://github.com/wici-ai/inferssd.git
cd inferssd
git switch -c slot-lab b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707
```

先确认终端里的 Python 版本是 3.12：`python --version`（macOS / Linux 用 `python3 --version`）应输出 3.12.x。Windows 上若命令打开 Microsoft Store 或提示找不到，请先运行 `winget install -e --id Python.Python.3.12`，装完重开终端。InferSSD 安装包自带的 `current\python` 没有 pip，不能用来创建虚拟环境。

<!-- os:win -->

**Windows · PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ./framework pytest
.\.venv\Scripts\python.exe -m pytest -q framework/tests/test_routing_estimate.py -k each_layer_size
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e ./framework pytest
.venv/bin/python -m pytest -q framework/tests/test_routing_estimate.py -k each_layer_size
```

<!-- endos -->

预期选中一项并通过。找不到模块时，核对当前目录和安装、运行是否用了同一个虚拟环境。若测试已失败，先保留原始错误。激活代码路径和实际启用 GPU 是两回事。

<a id="c01-kernel"></a>

### 服务就绪时，哪些权重已经读过？

看到 ok，只能确认服务已就绪。想象你刚查到一本书的目录，已经知道哪一页有答案，具体内容可以等用到时再读。

打开模型时，两边都能从 GGUF 文件读取描述信息，用 ggml 把张量运算连接成计算图。GGUF 告诉引擎有哪些数据，图告诉引擎哪些计算必须先做。

InferSSD 为专家记录文件位置和长度。某一层要用专家 3 时，可以只为缺失的部分安排读取。要确认这次请求读了什么，需要同一次运行的读取记录。

<details><summary>查看源码与适用条件</summary>

[llama.cpp · GGUF](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-model-loader.cpp#L570-L598) · [InferSSD · GGUF](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-model-loader.cpp#L598-L609)

[InferSSD · expert-layout.h](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/store/expert-layout.h#L22-L54) · [source_of](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4525-L4541)

</details>

<!-- journal -->
### 你的贡献笔记

写下你原以为会出现什么，实际看到了什么。借用本页记录时标上“样例”。

记下提交号、Python 版本和测试结果。现有四层样例能区分向上取整和舍尾吗？
<!-- /lesson -->

先问一个答案已经知道的问题。这样，第一次运行时就能专心观察三件事：模型文件齐了吗？服务能接收请求了吗？浏览器收到最终回答了吗？

> **本章任务**　在本机向 Qwen4-35B-A3B 发送「只回答数字，2 加 3 等于几？」。记录服务使用的模型和回复，最后学会停止自己启动的服务。macOS 和 Windows 按预编译包路线操作，Linux 安装器在本机编译。

## 1　下载前，先看目标卷

按[第 00 章](00-readiness.md)核对系统要求，打开两个终端窗口，A 启动服务，B 检查就绪状态。除特别说明外，命令在任意目录运行。已经用 Notebook 启动同一个模型的读者，保留运行中的单元，直接到第 3 步，避免同时启动两份服务。

以下命令只读本机信息。

<!-- os:mac -->

**macOS · 终端**

```sh
sw_vers -productVersion
sysctl -n hw.memsize
df -h "$HOME"
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$env:LOCALAPPDATA
Get-PSDrive -PSProvider FileSystem |
    Select-Object Name, @{Name='FreeGiB';Expression={[math]::Round($_.Free / 1GB, 1)}}
Get-CimInstance Win32_OperatingSystem |
    Select-Object Caption, @{Name='RAMGiB';Expression={[math]::Round($_.TotalVisibleMemorySize / 1MB, 1)}}
Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion
```

<!-- endos -->

<!-- os:linux -->

**Linux · Bash**

```sh
df -h "$HOME"
free -h
cat /sys/fs/cgroup/cgroup.controllers
```

<!-- endos -->

本次使用 [Unsloth 的 UD-Q4_K_M](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-Q4_K_M)。GGUF 是存储模型信息和权重的文件格式。这个版本拆成两片，合计约 **35.2 GB，也就是 32.8 GiB**。两种单位描述的是同一份文件。

| 你看到的情况 | 下一步 |
| --- | --- |
| 有一块 SSD 空余至少 40 GiB | 可以尝试下载。40 GiB 是本章为模型文件留出的建议空间，系统、安装包和运行缓存还需余量 |
| 系统盘空间紧，另一块 SSD 有空间 | 第 2 步给下载命令指定模型目录 |
| 空间不足，或现在不方便下载 | 跳到第 4 步读实测记录，再做 [04 章](04-cache-miss.md) |

权重文件大小不能直接换算成内存或显存门槛。即使部分专家权重可以按需读取，引擎仍需要空间容纳其他权重、上下文和计算缓冲区。记录硬件信息，等启动时看引擎的资源检查结果。

## 2　启动服务，只选一种模型来源

首次安装请按[官方安装说明](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md)执行。下面的官方安装命令会联网下载并运行安装脚本，已安装可跳过。安装后按输出提示更新 PATH。在窗口 A 确认版本，检查 8080 是否已有监听者。

<!-- os:mac -->

**macOS · 终端**

Apple 芯片、macOS 15 及以上使用 [macOS 包](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/macos-package.md)。若提示找不到命令，检查 `~/.local/bin` 是否在 PATH 中。

```sh
curl -fsSL https://github.com/wici-ai/inferssd/releases/latest/download/install.sh | sh
```

```sh
export PATH="$HOME/.local/bin:$PATH"
inferssd --version
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

安装完成后留在同一个 PowerShell 窗口。出现 Installed 后执行第二段，确认命令指向安装包内的 inferssd.exe。换窗口时只需再运行第二段。

[Windows 命令行排障](../guide/troubleshooting.md#troubleshooting-1)

```powershell
irm https://github.com/wici-ai/inferssd/releases/latest/download/install.ps1 | iex
```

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
Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
```

<!-- endos -->

<!-- os:linux -->

**Linux · Bash**

先完成第 00 章的工具链检查。安装器需要联网拉取源码和构建依赖。编译未完成前不要启动第二份安装器。若出现 cgroup 或用户管理器报错，按[Linux 运行条件](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md#linux-requirements)逐项复核。

```sh
curl -fsSL https://github.com/wici-ai/inferssd/releases/latest/download/install.sh | sh
```

```sh
export PATH="$HOME/.local/bin:$PATH"
inferssd --version
ss -ltnH 'sport = :8080'
```

<!-- endos -->

记下版本。端口检查命令可用且没有列出监听者时，通常可以使用这个端口。如果已有自己启动的 InferSSD，先做第 3 步。若其他程序占用端口，可把下文所有的 8080 一起改成空闲端口，如 8081。

**A．第一次下载。** 下列命令会访问 Hugging Face，下载或复用模型，随后启动服务。默认模型目录和换盘示例见下方，替换为自己的 SSD 路径。需要换盘时把对应的参数追加到本节下载命令末尾。

<!-- os:mac -->

**macOS · 终端**

默认 `~/.local/share/inferssd/models`。换盘示例 `--model-dir "/Volumes/Fast SSD/inferssd/models"`。先确认移动硬盘已挂载。

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

默认 `%LOCALAPPDATA%\inferssd\models`。换盘示例 `--model-dir "D:\AI\models"`。

<!-- endos -->

<!-- os:linux -->

**Linux · Bash**

默认 `~/.local/share/inferssd/models`。换盘示例 `--model-dir "/mnt/nvme/inferssd/models"`。先确认目标是可写的本地 SSD 文件系统。

<!-- endos -->

```console
inferssd serve -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M --port 8080 --context 8192
```

<p id="c01-local"><strong>B．已在本地放好两片。</strong> 下方命令依次检查命令行下载目录、桌面端目录和模型根目录。自定义位置时把 models 变量改成放有两片文件的文件夹。下面的检查针对本章这份模型，文件大小可帮助发现下载不完整，不能替代校验和。</p>

<!-- os:win -->

**Windows · PowerShell**

```powershell
$root = if ($env:INFERSSD_HOME) { $env:INFERSSD_HOME } else { Join-Path $env:LOCALAPPDATA 'inferssd' }
$models = Join-Path $root 'models'
$firstName = 'Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf'
$secondName = 'Qwen4-35B-A3B-UD-Q4_K_M-00002-of-00002.gguf'
$dirs = @(
    (Join-Path $models 'unsloth--Qwen4-35B-A3B-GGUF\UD-Q4_K_M')
    (Join-Path $models 'unsloth--Qwen4-35B-A3B-GGUF--UD-Q4_K_M\UD-Q4_K_M')
    $models
)
$dir = $dirs | Where-Object {
    (Get-Item -LiteralPath (Join-Path $_ $firstName) -ErrorAction SilentlyContinue).Length -eq 23664328800 -and
    (Get-Item -LiteralPath (Join-Path $_ $secondName) -ErrorAction SilentlyContinue).Length -eq 11520258240
} | Select-Object -First 1
if (!$dir) { throw 'Check the model folder and both GGUF file sizes.' }
$first = Join-Path $dir $firstName
$first
inferssd serve -m "$first" --port 8080 --context 8192
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
models="$HOME/.local/share/inferssd/models"
first_name="Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf"
second_name="Qwen4-35B-A3B-UD-Q4_K_M-00002-of-00002.gguf"
found=no
for dir in "$models/unsloth--Qwen4-35B-A3B-GGUF/UD-Q4_K_M" \
           "$models/unsloth--Qwen4-35B-A3B-GGUF--UD-Q4_K_M/UD-Q4_K_M" "$models"; do
    first="$dir/$first_name"
    second="$dir/$second_name"
    if [ -f "$first" ] && [ -f "$second" ] &&
       [ "$(wc -c < "$first")" -eq 23664328800 ] &&
       [ "$(wc -c < "$second")" -eq 11520258240 ]; then
        found=yes
        printf '%s\n' "$first"
        inferssd serve -m "$first" --port 8080 --context 8192
        break
    fi
done
if [ "$found" = no ]; then
    echo "Check the model folder and both GGUF file sizes."
fi
```

<!-- endos -->

为什么只传第一片？第一片是加载入口，第二片保存 n-gram 嵌入表。两片要留在同一目录，保留原文件名。**浏览器只显示第一片的名字是正常现象。**

本地示例把上下文设为 8192。两片都在，但目录名与示例不同时，以本机实际目录为准。版本确认、文件检查和启动应在同一个窗口 A 完成。

## 3　判断什么时候可以发消息

保持窗口 A 运行。下载进度到 `2/2` 说明两片下载完成。接下来还要检测硬件、选择运行参数、加载模型。即使终端已经打印了网址，也可能仍在加载。

切到终端窗口 B，执行以下本地检查。若在加载中遇到连接失败或 HTTP 503，先回窗口 A 查看进度，稍后重试。

<!-- os:win -->

**Windows · PowerShell**

```powershell
$base = 'http://127.0.0.1:8080'
(Invoke-RestMethod "$base/health").status
(Invoke-RestMethod "$base/v1/models").data.id
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
base=http://127.0.0.1:8080
curl -fsS "$base/health"
echo
curl -fsS "$base/v1/models"
echo
```

<!-- endos -->

Windows 实测提取出以下两项。macOS 和 Linux 的 curl 输出为完整 JSON，请找 `status` 和 `data` 数组中的 `id`。第一行说明服务已就绪，第二行帮助确认连对了模型。

```text
ok
Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf
```

如果名称不符，先核对端口和窗口 A 的启动命令。健康检查通过只说明该地址有服务在响应。

## 4　完成第一轮对话

1. 打开 [本机聊天页](http://127.0.0.1:8080/)。若改过端口，地址也要同步修改。
2. 新建对话，查看输入框旁的模型名，找到 Qwen4 和 Q4_K_M。
3. 输入下面的问题，点击 **Send**。按钮变为 **Stop** 时，模型正在生成。即使先出现思考内容，也请等到生成结束再读最终回复。

> 只回答数字，2 加 3 等于几？

**本机记录**　Windows 11，系统可见内存约 31.7 GiB，已运行的 Qwen4 服务，端口 8080。浏览器最终显示 **5**，按钮恢复为 Send。这个结果证明本机完成了一次对话。要判断这一轮读了多少专家权重，还需要更细的观测。

把下面的记录复制到笔记里。若回答带有解释，照实记录。能收到完整的非空回复说明推理链路已通，是否严格遵守格式可以单独评价。

```text
系统 / 内存 / GPU / 驱动：
InferSSD 版本 / 模型 ID：
两片文件的大小 / 是否复用已有服务：
端口 / 健康检查结果：
问题：只回答数字，2 加 3 等于几？
最终回答 / 是否符合要求：
退出状态：
```

## 5　结束本次运行

点击聊天页的 Stop 只会停止当前生成。若服务由你本次启动，在窗口 A 按一次 **Ctrl+C**，等命令提示符返回；Notebook 用户在启动单元点 **Interrupt**。再次用第 2 步的端口命令检查监听状态，确认本次服务已经退出。下次可直接从本地文件启动。复用他人或其他任务的服务时保持原状。

### 遇到问题，先定位卡在哪一步

| 现象 | 处理与复查 |
| --- | --- |
| 找不到 inferssd 命令 | 重开终端，Windows 运行 `Get-Command inferssd`，macOS / Linux 运行 `command -v inferssd`，再检查安装器提示的 bin 目录和 PATH |
| 下载中断或提示空间不足 | 检查模型所在盘，腾出空间后用同一目录重试。下载器可能按未完成分片的完整大小预留空间 |
| 加载时报缺少分片 | 核对两个文件的名称、目录和大小。用原下载命令补齐，再检查模型 ID |
| 端口占用或设备锁冲突 | 端口冲突可换端口。设备锁冲突需复用已有实例，或在自己的原窗口正常停止，等待释放后再试 |
| 资源检查失败 | 保存报错中的可用量与需求量，关闭不用的高占用应用后重试。仍失败时转用离线练习，保留报错供排查 |

**自测**　屏幕上出现了 `2/2`、`ok` 和 `5`，分别验证了什么？

<details><summary>展开核对</summary>

依次是两片下载完成、服务健康检查通过、模型对这道题给出了正确答案。前两个信号都不能单独证明模型完成了生成。

</details>

## 贡献练习　写出能复现的反馈

假设你打开聊天页，模型名里只有 `00001-of-00002`。你怀疑第二片没加载。维护者需要哪些证据，才能判断应该改文档还是修程序？

**今天只交一份本地反馈。** 先读[贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)，在 [Issues](https://github.com/wici-ai/inferssd/issues) 和 [PR](https://github.com/wici-ai/inferssd/pulls) 搜索 `Qwen4 shard`，再检查[快速入门](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md)是否已解释。若已有答案，记录位置即可。没有跑模型时，标注“基于本章样例”。

```text
文档位置与查重结果：
操作系统、芯片、后端与版本（去掉用户名、机器名和个人路径）：
最少复现步骤：
我预期看到 / 实际看到：
证据能说明什么 / 还不能说明什么：
建议补充的一句话：
如何让另一位读者验证：
```

<details><summary>对照一份文档建议</summary>

模拟反馈：用第一片启动双分片模型，服务就绪后打开聊天页。原以为会列出两个文件，实际只显示入口文件名。建议在本地启动示例旁补充“保留同目录的两个原始分片，启动时传第一片；界面可能只显示入口文件名。”请另一位读者仅看这段话，指出要保留几个文件、命令传哪个文件。界面名称不能证明引擎漏读了权重。本章已说明该现象，请勿照抄提交。

</details>

- [ ] 别人能照步骤重现，且记录中没有私人信息。
- [ ] 我区分了观察和推断，查过已有说明或讨论。
- [ ] 我能说清这句修改帮读者避免了哪个错误。

[下一章 · 可重放的请求](02-replay.md)

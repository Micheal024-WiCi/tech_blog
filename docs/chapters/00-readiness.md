<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)

# 下载前做判断：35.2 GB 的模型放得下吗？

<!-- lesson answer=2 -->
### 一台装不下整个模型的电脑，怎么回答问题？

模型学到的数字叫权重。固态硬盘（SSD）能长期保存它们，内存（RAM）给正在计算的数据留位置。用这些数字算出接下来要说什么，就叫推理。

把四张纸编号 1 到 4，桌上只能摊开两张。先用 1、2，再用 3、1。混合专家模型（MoE）每步只选部分计算模块。InferSSD 能按需从 SSD 取出这些专家的权重，留下以后还会用的部分。桌面还得给其他计算留空间。

**轮到 3、1 时，怎样只取一张新纸？**

- 先收起 1，换成 3
- 保留 1，把 2 换成 3

<details><summary>先猜一次，再看解释</summary>

先看完这轮要用的编号，就知道 1 要留着。收起 1 会多取一次。第 04 章会让你亲手试两种容量。哪怕电脑只有浏览器，也能先跟完这条路线。

</details>

<!-- investigate -->
### 从一次已合并的改动找下一条测试

如果一层的专家特别大，按它给每层分配一样大的槽，会浪费多少 RAM？先读下方两次改动的文件差异。一次调整主机缓存，另一次把按层估算推广到 GPU。追踪同一个函数，找出合并后仍值得验证的边界。

[PR #449 · RAM](https://github.com/wici-ai/inferssd/pull/449/files) → [PR #451 · GPU](https://github.com/wici-ai/inferssd/pull/451/files) → [cache_slot_bytes](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/src/inferssd/strategy/routing.py#L41-L57)

两次改动都用四层就能测清吗？在头两章先找证据，第 03–05 章会用三层反例运行真实函数。只需 Git 和 Python 3.12，准备环境时会联网。

<a id="c00-kernel"></a>

### 模型比内存大，为什么还能回答？

在这台 Windows 电脑上，两个模型分片合计 32.77 GiB，可见内存约 31.7 GiB。已有的本地服务仍然答对了 2 + 3。试着用刚才的纸片解释，为什么文件总量和眼下要用的权重可以不同。

llama.cpp 已能按选中的专家复制权重。InferSSD 还可以把未用到的专家权重留在 SSD，按需读入，给反复使用的专家留内存。还要为上下文和其他计算留出空间。这次对话只证明该配置能运行。

<details><summary>查看源码与适用条件</summary>

一台电脑装得下模型文件，内存却放不下所有权重。InferSSD 基于 llama.cpp，让支持的混合专家模型按需从 SSD 取权重。它还能在部分权重到达后先做计算，并按每层的传输代价决定哪些任务值得交给 GPU。

把权重想成专家计算要用的一组数字。SSD 容量大，从中取数要花时间。把常用权重留在内存可以少读盘。若计算交给独立显卡，还要考虑把数据送入显存的时间。

[llama.cpp · f42e29fd](https://github.com/ggml-org/llama.cpp/blob/f42e29fdf199481effd31f281bf095ec6067757b/ggml/src/ggml-backend.cpp#L1577-L1636) · [InferSSD · expert-layout.h](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/store/expert-layout.h#L22-L54) · [本机对话记录](../verification.md)

</details>

<!-- journal -->
### 你的贡献笔记

想想刚才哪个词让你停住了。谁也会在这里卡住？把你想帮的那个人写下来。

查找 cache_slot_bytes 相关讨论，记录链接和状态。谁会用这个估算值？
<!-- /lesson -->

你有一台 32 GiB 内存的电脑，默认下载位置只剩 28 GiB，另一块 SSD 空余 55 GiB。现在有两个问题：文件放在哪儿？放好后能不能跑？先分开回答，能省下一次大文件下载。

> **本章任务**　选定主线模型或离线练习，写下判断依据，再找到一个自己可以验证的贡献点。无需编程；本章命令不下载模型。

## 1　先选你的路线

| 想完成的事 | 阅读顺序 | 最终成果 |
| --- | --- | --- |
| 只想跑起来 | 00 → 01 → 02 | 一次本地对话和可重放的请求 |
| 想看懂引擎 | 03 → 04 → 05 | 一张从文件偏移到计算设备的证据表 |
| 想贡献代码或文档 | 按 00–07 顺序完成练习 | 一个本地补丁、一份实验报告和经过修订的 PR 草稿 |

没有合适硬件也能完成第三条路线。用第 01、02 章提供的记录代替真机操作，在作业里明确写“复核样例”。第 04 章起的离线脚本使用 Python 3.12 标准库。若要整理 Git 补丁，还需 Git 和自己的练习副本。

## 2　把容量写在正确的一栏

以下命令在任意目录执行，默认检查用户目录所在的文件系统。若准备换盘，请再核对目标目录所在的卷。

<!-- os:mac -->

**macOS · 终端**

用“关于本机”确认芯片为 Apple M 系列。系统版本至少为 macOS 15 才走本课的预编译包路线。若在 Rosetta 下看到 x86_64，以“关于本机”中的芯片为准。访达中按下 ⌘I 可查看目标卷的可用空间。

```sh
sw_vers -productVersion
uname -m
sysctl -n hw.memsize
df -h "$HOME"
system_profiler SPDisplaysDataType
```

`hw.memsize` 以字节计，除以 1073741824 得到 GiB。CPU 和 GPU 共享同一池内存；再到“活动监视器 → 内存”查看内存压力。

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

在 Windows 10/11 的 PowerShell 任意目录运行。先确认盘符，再在任务管理器的“性能”页核对该盘是否是 SSD。使用 NVIDIA 独显时另行运行 `nvidia-smi` 记录驱动、总显存和空闲显存。命令缺失时先记“未确认”。

```powershell
Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{Name='FreeGiB';Expression={[math]::Round($_.Free / 1GB, 1)}}
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, @{Name='FreeRAMGiB';Expression={[math]::Round($_.FreePhysicalMemory / 1MB, 1)}}
Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion
```

<!-- endos -->

<!-- os:linux -->

**Linux · Bash**

原生安装先核对[运行条件](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md#linux-requirements)。本课以 systemd 为 PID 1 的主机为例。需要 cgroup v2；非 root 用户还需用户管理器及内存控制器委派。

```sh
uname -m
df -h "$HOME"
lsblk -o NAME,TYPE,ROTA,SIZE,MOUNTPOINT
free -h
ps -p 1 -o comm=
cat /sys/fs/cgroup/cgroup.controllers
systemctl --user is-system-running
git --version
python3 --version
python3 -m venv --help >/dev/null
c++ --version
```

确认控制器列表包含 `memory`；这一步不能单独证明委派已完成。ROTA 为 0 常见于 SSD，虚拟设备请另行核实。安装器需要 Git、Python 3.9+ 和 venv、C/C++ 编译器。NVIDIA 路线查 `nvidia-smi` 和 `nvcc --version`，AMD ROCm 路线查 `rocminfo` 和 `hipconfig --version`。若 WSL 未启用 systemd，不要把它当作已满足条件的原生主机。

<!-- endos -->

下表用 Windows 盘符举例。另两端把 C、D 分别理解为用户目录所在卷与另一块 SSD。

| 记录项 | 示例机器（假设） | 用途 |
| --- | --- | --- |
| SSD 可用空间 | C 盘 28 GiB，D 盘 55 GiB | 放两片 GGUF 及下载临时文件 |
| 主机内存 | 总量 32 GiB，当前可用 18 GiB | 容纳工作区、缓存和系统中其他进程 |
| 显存与驱动 | 未确认 | 决定能否验证特定 GPU 路径 |
| 网络与版本 | 可访问 GitHub 和 Hugging Face | 首次安装和下载；已有本地文件可跳过下载 |

独显的显存与系统内存各有用途。核显还可能共享系统内存。把两项相加后与模型体积比较，无法判断启动能否成功。

## 3　同一模型，三个文件规模

[仓库模型清单](https://github.com/wici-ai/inferssd/blob/main/README.md)列出了 Qwen4-35B-A3B 的多种版本。量化改变了权重的存储表示，带来体积和数值精度的取舍。下面用十进制 GB 除以 1.073741824，换成 GiB。

| 版本 | 文件合计约 | 55 GiB 空盘能容纳文件吗 |
| --- | ---: | --- |
| UD-Q4_K_M | 35.2 GB ≈ 32.8 GiB | 可以，仍需检查临时空间和资源 |
| UD-Q8_K_XL | 62.3 GB ≈ 58.0 GiB | 不行 |
| BF16 | 111.1 GB ≈ 103.5 GiB | 不行 |

本课选择 UD-Q4_K_M，建议模型盘至少留 40 GiB。示例机器选择空余 55 GiB 的 SSD，在第 01 章用 `--model-dir` 指定目录。若只能使用剩余 28 GiB 的卷，先做离线练习，也可以回到模型清单挑选更小的受支持模型。换模型后不要照搬本课文件名、大小和 API 检查条件。

**自测**　D 盘能放下两个分片，是否足以在 PR 里写“已验证 CUDA 推理”？

<details><summary>核对你的判断</summary>

只能写“模型盘容量符合本次下载计划”。还要确认 GPU、驱动、引擎后端、成功请求和实际执行证据。若资源检查失败，记录具体报错和可用量，先不要尝试强行提高预算。

</details>

## 贡献练习　挑一个自己能验证的问题

从[贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)的工程原则和合入标准开始。PR 是请维护者评审一组改动的请求。选题时先判断已有讨论能否回答问题。

1. 打开[快速入门](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/quickstart.md)，搜索 `--model-dir`。找出读者第一次需要决定模型存放位置的段落。
2. 在 [Issues](https://github.com/wici-ai/inferssd/issues) 和 [Pull requests](https://github.com/wici-ai/inferssd/pulls) 分别查找 `model-dir`、`Qwen4 shard`。查看关闭和已合并的结果，记下最相关的一条及其状态。
3. 填写下面的选题卡。若离线，只做仓库内查重，明确标出还没查的渠道。

```text
文档或讨论位置：
影响哪类读者：
我能用什么设备或样例验证：
已查关键词、结果和日期：
下一步：复核已有解答 / 补充证据 / 准备改动 / 暂缓
```

<details><summary>参考决策</summary>

快速入门已经给出存储参数。如果疑问仅是“可不可以换盘”，记录入口就够了。若读者会把第一片的名字误当成只下载了一片，下一章可收集这一现象。没有搜索在线讨论时，不能写“没有重复问题”。

</details>

- [ ] 我写明了系统、目标卷、量化版本和继续或暂缓的理由。
- [ ] 我找到了具体文档位置，并标明哪些渠道已查重。
- [ ] 我选的是自己能验证的一件事。

[下一章 · 第一次对话](01-first-chat.md)

<!-- SPDX-License-Identifier: Apache-2.0 -->
# 用 SSD 跑 MoE 大模型

零基础可以先用四张纸模拟一次读取。熟悉 Python 可以直接研究缓存估算。两条路线都不需要下载模型，每章都能记下一条证据，最后整理成可供评审的改动建议。

想让常用助手调用本地模型？先看 [Connect your agent · 应用接入总览](agents/index.md)，再选择对应客户端。

## 1　选择一条学习路线

本课支持 **macOS、Windows 和 Linux**。每个步骤会列出各系统的命令。相同命令合并展示，只执行与你的系统对应的一组。第 00 章核对设备，第 01 章安装命令行引擎。各平台使用同一模型、同一测试请求和同一份 PR 作业。

| 平台 | 本课安装路线 | 读者要准备什么 |
| --- | --- | --- |
| macOS | Apple 芯片，macOS 15 或更高版本，Metal | 终端，默认使用 zsh。统一内存只统计一次 |
| Windows | Windows 10/11 x64，支持 AVX2 的 CPU | PowerShell。安装器按显卡与驱动选择 CUDA 或 Vulkan 包 |
| Linux | 原生 Linux，按本机环境编译 | Bash、编译工具、systemd 与 cgroup v2。NVIDIA 用户另可参考 [Docker 部署](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/docker.md) |

只想用桌面应用聊天时，macOS 和 Windows 可选 [WiCi Infer](https://wici.ai/wici-infer)。后续需复现引擎命令时仍按命令行路线操作。运行 Python 练习需终端能调用 Python 3.12；应用自带运行时不一定提供系统命令。

- **想在本机运行模型**　从 [00 · 下载前做判断](chapters/00-readiness.md) 开始，完成 01、02 章，留下能重放的本地请求。
- **想看懂引擎**　从 [03 · 从路由到文件](chapters/03-routing.md) 开始，接着做缓存推演、设备分析和计时实验。
- **想提 PR**　顺序完成八章。每章结尾保留一份作业，第 07 章整理为一个补丁、一份报告和一次模拟评审。没有真实问题时保留本地练习即可。

## 2　八章贡献路线

| 章节 | 动手任务 | PR 作业 |
| --- | --- | --- |
| [00 下载前做判断](chapters/00-readiness.md) | 选盘、选模型 | 选题和查重 |
| [01 第一次对话](chapters/01-first-chat.md) | 浏览器聊天 | 文档反馈 |
| [02 可重放的请求](chapters/02-replay.md) | 记录 API 调用 | 最小复现与归类 |
| [03 从路由到文件](chapters/03-routing.md) | 算对齐范围 | 定位实现与测试 |
| [04 一次缓存未命中](chapters/04-cache-miss.md) | 比较两种容量 | 补一条成员检查 |
| [05 权重在哪里计算](chapters/05-placement.md) | 核对 CPU 和 GPU 证据 | 标明验证范围 |
| [06 读懂请求耗时](chapters/06-timing.md) | 分开计算两段吞吐 | 审核性能结论 |
| [07 结课实验与 PR](chapters/07-contribution.md) | 整理对照报告 | 交付补丁并回复评审 |

## 3　按需查阅的基础索引

| 遇到的词 | 读到哪一步再学 | 最小解释 |
| --- | --- | --- |
| GGUF、量化 | [选择版本](chapters/00-readiness.md) | GGUF 存放元数据和张量；量化用不同表示存储数值 |
| token | [检查用量](chapters/02-replay.md) | 模型处理的文本单位，和字符数不必相等 |
| MoE、路由 | [定位权重](chapters/03-routing.md) | 路由器按输入选择部分专家参与计算 |
| C++ 结构与下标 | [看布局](chapters/03-routing.md) | 点号取对象成员，箭头取指针所指对象的成员，数组从 0 编号 |
| 命中、准入、KV | [观察缓存](chapters/04-cache-miss.md) | 区分复用已有权重、保留新权重和复用注意力状态 |
| Prefill、Decode | [看设备](chapters/05-placement.md) | 先处理输入，再继续生成 |
| TTFT、吞吐 | [看计时](chapters/06-timing.md) | 第一个输出等多久，以及单位时间处理多少 token |
| diff、PR | [整理补丁](chapters/07-contribution.md) | diff 展示改动差异，PR 邀请别人评审改动 |

## 4　练习资料

首次安装和模型下载集中在第 01 章。没有合适设备时，使用[脱敏请求](../examples/replay-example.json)、[缓存脚本](../examples/cache_walk.py)、[合成计时表](../examples/timing-example.csv)、[汇总脚本](../examples/summarize.py)和[报告模板](../examples/report.md)。本地服务用户另可下载[请求脚本](../examples/replay.py)。这些独立脚本只用 Python 标准库。源码路线还需 Git、InferSSD 的 Python 包和 pytest，安装步骤见第 01 章。

[全套验证记录](verification.md) · [贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md) · [项目中文说明](https://github.com/wici-ai/inferssd/blob/main/docs/README.zh-CN.md)

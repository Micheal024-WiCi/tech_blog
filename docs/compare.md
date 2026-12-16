<!-- SPDX-License-Identifier: Apache-2.0 -->
# 从 llama.cpp 到 InferSSD

一台电脑装得下模型文件，内存却放不下所有权重。InferSSD 基于 llama.cpp，让支持的混合专家模型按需从 SSD 取权重。它还能在部分权重到达后先做计算，并按每层的传输代价决定哪些任务值得交给 GPU。

## 1　先跟一个 token 走过一层

把权重想成专家计算要用的一组数字。SSD 容量大，从中取数要花时间。把常用权重留在内存可以少读盘。若计算交给独立显卡，还要考虑把数据送入显存的时间。

打开模型时，两边都能从 GGUF 文件读取描述信息，用 ggml 把张量运算连接成计算图。GGUF 告诉引擎有哪些数据，图告诉引擎哪些计算必须先做。

[llama.cpp · GGUF](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-model-loader.cpp#L570-L598) · [InferSSD · GGUF](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-model-loader.cpp#L598-L609)

假设模型正在续写一句话。一个 token 是模型处理的一小段文本。到了混合专家层，路由器给一组小网络打分。每个小网络就是一个专家。假设这一层按分数选前两名，称为 Top-2。

取专家 7 和 3。假设它们在某一维的输出分别是 4 和 8，最后按 0.75 和 0.25 加权。这一维得到 0.75 × 4 + 0.25 × 8 = 5。这里的 5 只是向量中的一个数，还要经过后续计算才能生成下一个 token。

[llama.cpp · Top-K](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-graph.cpp#L2541-L2556) · [InferSSD · Top-K](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-graph.cpp#L2291-L2323)

**再来一个 token，选中 7 和 9。两行输入一共要做几次专家计算，需要几份不同的专家权重？**

<details><summary>展开核对路由数与权重数</summary>

四条路由，三份不同的权重。InferSSD 的多行共享路径可以把两次对 7 的需求合成一份权重请求。两个 token 的输入不同，各自仍要算一次。缓存命中、分块和对齐还会改变实际读盘量。

[InferSSD · requests / routes](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4508-L4549) → [Σ](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L6095-L6126)

</details>

## 2　选完专家，两边接下来做什么？

读源码时先认版本。旧基线说明 InferSSD 继承了什么。较新的 llama.cpp 快照用来核对双方都具备的能力。下面只比较链接中的分支，启用条件因模型和后端而异。

| 固定版本 | 跟踪选中的专家 ID |
| --- | --- |
| [llama.cpp · f42e29fd](https://github.com/ggml-org/llama.cpp/blob/f42e29fdf199481effd31f281bf095ec6067757b/ggml/src/ggml-backend.cpp#L1577-L1636) | 在满足条件的跨后端复制路径中，已经能找出用到的专家，把连续编号合起来复制。 |
| [llama.cpp · 08c00f2b](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-graph.cpp#L2616-L2640) | 可以把 ID 映射到设备缓存槽，按条件直接从文件读。主机规划器在缓存已满且 CPU 分支可用时，按配置的份额累计分配未命中项。 |
| [InferSSD · ad6ceedb](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-graph.cpp#L2499-L2528) | 符合条件的层把输入、ID 和路由权重传给自定义计算节点。执行器可以按权重到达顺序开工，并估算这一层搬多少个专家给 GPU。整层已在 GPU 时可绕过此节点。 |

在 InferSSD 里，节点标为 CPU 说明调度从这里开始，内部仍可提交 GPU 工作。在 llama.cpp 的上述主机分支里，CPU 份额为一半时，第一个未命中可能先分到零个，余数留给后续批次。

[llama.cpp · build_lookup](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L2412-L2442) · [Direct I/O](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L1497-L1526) · [CPU share](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L2009-L2053)

[InferSSD · ggml_custom_4d](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-graph.cpp#L2615-L2635) · [GPU](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4815-L4849)

## 3　哪些等待可以省下来？

看一个使用 SwiGLU 的专家。up 展开输入，gate 调节哪些信号通过，down 把中间结果投回原来的维度。这里的 gate 在专家内部工作，前面选专家的路由器已经完成了选择。

做一道时间题。假设 up 和 gate 在第 2 毫秒到齐，down 在第 7 毫秒到。前半段计算用 4 毫秒，后半段用 1 毫秒。没有其他排队，读取和计算可以并行。

<details><summary>如果 CPU 拿到前两份权重就开始，最早何时算完？</summary>

第 2 到 6 毫秒先算前半段，等 1 毫秒，最后在第 8 毫秒算完。若等三份到齐再算，要到第 12 毫秒。把 down 的到达时间改成第 2 毫秒，两种安排就都在第 7 毫秒完成。

</details>

在 InferSSD 的非阻塞调度分支，CPU 可在就绪位满足 3 时先算 up 和 gate。轮到 down 还要检查位 4。计划交给 GPU 的专家要等三份齐全，掩码为 7。上面的两种时间安排都是教学假设，不能当成两款引擎的跑分。

[UP / GATE / DOWN](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/store/expert-layout.h#L10-L25) → [ready_roles](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L3745-L3758) → [run_nonblocking_down_schedule](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4710-L4782)

## 4　GPU 算得快，为什么不全搬过去？

这次只看一个 token。四个专家各 1 MB，各用一次，都在锁页主存里，可以直接发起传输。每个专家在 CPU 算 100 μs，在 GPU 算 10 μs。每搬一个占用一个空槽。忽略启动开销和争用，本例无需读盘。

先猜每 MB 传输 100 μs 时该搬几个。再把传输耗时调到 1 和 450。最后回到 100，只留一个空槽。

<!-- placement-demo -->

这个特例可以手算。搬 k 个，CPU 同时算剩余的，耗时 (4 − k) × 100。GPU 等这批权重依次传完再算，耗时 k × (每 MB 传输耗时 + 10)。取两边较晚的结束时间。若最低耗时相同，选搬得少的方案。

> 例如有四个空槽、每 MB 传输 100 μs。全留 CPU 要 400 μs，全给 GPU 要 440 μs。各算两个时，CPU 用 200 μs，GPU 连传输共用 220 μs，整层预计 220 μs。

真实的规划器还要筛掉不能搬的专家，按路由数和就绪时间排序，再比较从队首搬走不同数量的方案。若读请求多于环形缓冲区的槽位，它会改用另一种估算。这里的手算公式只覆盖上面这组条件。

[plan_decode](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L2540-L2545) · [ssd_place_layer](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h#L430-L591) · [ssd_place_best_prefix](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h#L155-L163)

估算值从哪来？解码时，引擎记录最近最多 64 组有效的读取量和耗时样本。构建代价表时还会查询设备的复制耗时和链路积压。突发负载可能让过去的样本失去代表性，所以仍要对照真实耗时。

[observe_layer](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/runtime-policy.h#L134-L144) · [place_table](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L2457-L2475)

<details><summary>用真实函数复核推演</summary>

在新建的空目录中保存下面两个文件，保留文件名。一个是课程的 C++17 测试程序，另一个是 InferSSD 固定版本的头文件。用已经安装的编译器在该目录运行对应命令。

[compare_placement.cpp](../examples/compare_placement.cpp) + [layer-plan.h](https://raw.githubusercontent.com/wici-ai/inferssd/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h)

<!-- os:mac linux -->

**macOS / Linux · C++17**

```sh
c++ -std=c++17 compare_placement.cpp -o compare_placement
./compare_placement
```

<!-- endos -->

<!-- os:win -->

**Windows · Developer PowerShell for Visual Studio**

```powershell
cl /std:c++17 /EHsc compare_placement.cpp
.\compare_placement.exe
```

<!-- endos -->

用 Windows 和 Zig 0.14.1 的 C++ 编译器复核过。程序逐一比较 0 到 4 个空槽、每 MB 传输 1 到 450 μs 的整数取值，核对搬运数和两边的结束时间。预期末行如下。程序只调用代价模型。

```text
PASS: 2250 predicted placements
```

</details>

## 5　怎样验证自己的电脑能否受益？

权重放不下、经常复用同一批专家，或计算能覆盖一部分读取时，值得试。若模型已全驻留，权重几乎不再读盘，调度开销反而可能拖慢生成。先写下你预计会遇到的瓶颈。

1. 先确认两个版本都支持同一份 GGUF。同一台机器上记录提交号、实际启用的缓存和后端。给 llama.cpp 配置可用的 MoE 缓存。若一边无法加载，只能报告这个预算下能否运行。
2. 固定内存和显存限额、模板渲染后的输入 token、上下文、并发与输出长度。统一预热，分开记录冷启动和热运行。两边交替各跑至少三次，保留原始记录。
3. 分别比较首个 token 等待、后续生成速度、内存峰值和实际磁盘读取量的中位数与范围。读请求字节数和物理读盘量分开列。两边输出若明显不同，先核对模板和采样设置。

整机对比只能说明这组配置下的体验。要判断是哪项优化起作用，还要在同一引擎中只改变那一项。做不到时，把原因保留为猜想。

## 6　从一个反例开始贡献

第一次改文档时，试着改写“GPU 越忙就越快”。用推演中的一组数字解释哪一步在等，注明是假设值。请同伴据此预测空槽减少时的结果。

想补测试就把空槽调到 4，传输耗时调到 15。搬 3 个与 4 个都要 100 μs。只检查耗时会漏掉什么？写一条也检查搬运数的断言，再试 14 和 16，找出选择发生变化的边界。

先查最新版的测试和已有讨论。相同情形已有覆盖就记录答案。若仍有缺口，写清输入、预期、实际、复查命令和未测设备，再独立准备一个小改动。

[test-ssd-prefill-cost.cpp](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/tests/ssd/test-ssd-prefill-cost.cpp#L979-L995) · [Issues & PRs](https://github.com/wici-ai/inferssd/issues?q=ssd_place_layer) · [整理贡献笔记](chapters/07-contribution.md#c07-journal)

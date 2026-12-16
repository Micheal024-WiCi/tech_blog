<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)

# 从路由到文件：专家 3 的权重在哪儿？

<!-- lesson answer=1 -->
### 从编号找到一页数据

模型分很多层，一层接一层处理信息。路由器在每层挑选专家，索引记录权重放在哪里。好比书上有两章都写着“练习 3”，找题还得知道章节。查权重要再加一项，指定专家的哪组数据。

把文件想成每页恰好 8 个格子的书，从第 0 格开始编号。一次只能整页取。第 8 到 15 格刚好一页。现在把起点右移一格，长度保持不变。

```text
[ 0  1  2  3  4  5  6  7]
[ 8  9 10 11 12 13 14 15]
[16 17 18 19 20 21 22 23]
```

**第 9 到 16 格都要拿到，得取几页？**

- 两页
- 一页

<details><summary>先猜一次，再看解释</summary>

第二页只有 9 到 15 这七个目标格，第 16 格在第三页。先找首尾各在哪一页。下面实操把 8 换成 4096 字节，再做同样的事。

</details>

<!-- investigate -->
### 同一段权重为什么有三个大小？

区分文件里的有效长度、已知偏移下的读取申请和未知偏移下的保守预算。有效长度 36864 正好是 9 个 4096。偏移已对齐时申请 9 个单元，错开 1 字节就跨 10 个。主机估算要覆盖最坏的前缀，GPU 估算按有效载荷补齐。

[ssd_expert_read_of](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-ssd/store/expert-layout.h#L48-L55) · [cache_slot_bytes](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/src/inferssd/strategy/routing.py#L41-L57) → [decode_estimate](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/src/inferssd/strategy/estimate.py)

核对另一组 45056 字节。主机按 49152 计，GPU 按 45056 计。沿下面的调用关系读代码。末尾的估算不会告诉你某次请求真的读了多少。

```sh
git grep -n cache_slot_bytes -- framework/src framework/tests
```

<a id="c03-kernel"></a>

### 拿到专家编号后，内核怎样找到权重？

同样选中专家 3，llama.cpp 可以先查设备上的缓存槽。InferSSD 的执行器还能按层、专家和矩阵角色找到文件区间，分别安排读取。对照本章的例子，同样长的数据只要起点偏一格，就可能多读一页。

[InferSSD · expert-layout.h](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/store/expert-layout.h#L22-L54) · [llama.cpp · build_lookup](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L2412-L2442)

<details><summary>选完专家，两边接下来做什么？</summary>

读源码时先认版本。旧基线说明 InferSSD 继承了什么。较新的 llama.cpp 快照用来核对双方都具备的能力。下面只比较链接中的分支，启用条件因模型和后端而异。

| 固定版本 | 跟踪选中的专家 ID |
| --- | --- |
| [llama.cpp · f42e29fd](https://github.com/ggml-org/llama.cpp/blob/f42e29fdf199481effd31f281bf095ec6067757b/ggml/src/ggml-backend.cpp#L1577-L1636) | 在满足条件的跨后端复制路径中，已经能找出用到的专家，把连续编号合起来复制。 |
| [llama.cpp · 08c00f2b](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-graph.cpp#L2616-L2640) | 可以把 ID 映射到设备缓存槽，按条件直接从文件读。主机规划器在缓存已满且 CPU 分支可用时，按配置的份额累计分配未命中项。 |
| [InferSSD · ad6ceedb](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-graph.cpp#L2499-L2528) | 符合条件的层把输入、ID 和路由权重传给自定义计算节点。执行器可以按权重到达顺序开工，并估算这一层搬多少个专家给 GPU。整层已在 GPU 时可绕过此节点。 |

在 InferSSD 里，节点标为 CPU 说明调度从这里开始，内部仍可提交 GPU 工作。在 llama.cpp 的上述主机分支里，CPU 份额为一半时，第一个未命中可能先分到零个，余数留给后续批次。

[llama.cpp · build_lookup](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L2412-L2442) · [Direct I/O](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L1497-L1526) · [CPU share](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L2009-L2053)

[InferSSD · ggml_custom_4d](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-graph.cpp#L2615-L2635) · [GPU](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4815-L4849)

</details>

<!-- journal -->
### 你的贡献笔记

找出最容易看错的一行，标出文件名或段落。只改哪一句能帮到下一位读者？

区分读取函数和预算函数。你会把这条测试放在哪里？为什么？
<!-- /lesson -->

上一章返回了模型 ID。现在假设路由器选中第 7 层的专家 3。仅凭文件名和编号，你能告诉读取线程从哪个字节开始读吗？

> **本章任务**　用一张模拟索引定位一段权重，算出实际申请的读取区间，再追到实现和测试。纸笔即可，不下载模型。源码阅读基于 `2a36bcbd`。

## 1　先把三个决定拆开

| 时刻 | 谁做决定 | 交给下一步的信息 |
| --- | --- | --- |
| 加载模型时 | 引擎读取 GGUF 头部与张量布局 | 哪一层、哪个专家、哪组权重对应哪个文件区间 |
| 处理输入时 | 模型路由器 | 当前层选中的专家编号及其组合权重 |
| 执行前 | 缓存与读取逻辑 | 能复用哪些数据，缺失部分要读到哪里 |

模型路由器不需要知道文件路径。引擎在加载时建立索引，也无需为了建索引把所有权重复制到内存。选中专家后，已有的布局信息便能把编号翻译成位置。下面只看普通 GGUF 输入，其他来源见[架构说明](https://github.com/wici-ai/inferssd/blob/main/docs/architecture/overview.md)。

## 2　找对层，再找对角色

一位专家有 up、gate、down 三组权重。把它们想成同一位专家的三段数据，位置可能不相邻。下面的 A、B 是虚构文件，不代表 Qwen4 的两个分片。所有数字单位都是字节。

| 层 | 专家 | 角色 | 文件 | 起点 | 有效长度 |
| ---: | ---: | --- | --- | ---: | ---: |
| 6 | 3 | gate | A | 4096 | 2048 |
| 7 | 1 | gate | B | 4096 | 3072 |
| 7 | 3 | up | A | 16384 | 4096 |
| 7 | 3 | gate | B | 8320 | 4096 |
| 7 | 3 | down | A | 24576 | 6144 |

先遮住后面两节。找第 7 层、专家 3、gate 这一行，在纸上画出第一个有效字节和最后一个有效字节。然后尝试只按专家编号筛选，看看会混进哪几行。

目标在 B 文件，有效区间为 `[8320, 12416)`。右括号表示不包含终点，所以最后一个有效字节是 12415。要是查成第 6 层，即使编号、角色都对，也会读错文件。

## 3　为什么要申请 8192 字节？

[expert-layout.h](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-ssd/store/expert-layout.h) 中，`SSD_EXPERT_READ_UNIT` 是 4096。这里研究直接读取的对齐规则。起点向下取整，终点向上取整，两端都要覆盖原区间。

```text
8192     8320                         12288   12416              16384
  |--128--|======== 有效数据 4096 ========|======|---- 尾部余量 -----|
  |<--------------------- 申请读取 8192 字节 ---------------------->|
```

从 8192 读入后，要跳过开头 128 字节才到 gate 权重。若只把长度 4096 向上取整，第一次读取就会停在 12288，末尾 128 字节还没到手。

在终端任意目录粘贴以下命令，用整数例子核对。它只做算术。

<!-- os:win -->

**Windows · PowerShell**

```powershell
$offset = 8320
$bytes = 4096
$unit = 4096
$skip = $offset % $unit
$start = $offset - $skip
$size = [math]::Ceiling(($skip + $bytes) / $unit) * $unit
[pscustomobject]@{Start=$start; Size=$size; Skip=$skip; EndExclusive=$start+$size}
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
offset=8320
bytes=4096
unit=4096
skip=$((offset % unit))
start=$((offset - skip))
size=$(((skip + bytes + unit - 1) / unit * unit))
echo "$start $size $skip $((start + size))"
```

<!-- endos -->

预期依次是 8192、8192、128、16384。若输出的起点仍为 8320，检查是否把有效起点与读取起点混用。以上是此版本 `ssd_expert_read_of` 的计算，不能用系统页大小代替源码常量。它描述一次读取申请。缓存命中时可能根本没有这次申请。

## 4　把表格映射到 C++ 结构

先读同一头文件中的 `ssd_expert_layer`。按模型层号 `id` 找到层，不能假定第 7 层一定是第 7 个路由层。`format` 指向这一层的格式。角色长度由 `ssd_expert_role.bytes` 描述，文件描述符和偏移在 `ssd_expert_extent` 中。

专家按顺序排列，每位专家的三个角色编号依次是 0、1、2。因此专家 3 的 gate 在该层 `extents` 的下标为 `3 × 3 + 1 = 10`。这个下标用于访问布局数组，和字节偏移 8320 是两种不同的量。

接着看 `ssd_expert_read_of` 怎样计算 `offset`、`bytes` 和 `data_offset`。最后打开 [test-source-index.cpp](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/tests/ssd/test-source-index.cpp)，依次搜索 `view.resolve`、`pread_exact`、`read.data_offset`。测试会逐字节比对有效数据。只检查读取成功，发现不了跳过长度错误。

**自测**　把有效起点改成 8192，长度保持 4096。申请大小会怎样变化？

<details><summary>展开计算</summary>

起点已对齐，跳过量为 0，终点 12288 也正好对齐。一次只需申请 4096 字节。两组有效权重长度相同，申请大小却不同。

</details>

## 贡献练习　给问题画出修改边界

把第 02 章的现象和这一章的计算分开归档。给下面两张模拟工单各写一条定位记录，包含“观察 → 文件和符号 → 已有检查 → 还缺什么 → 改动范围”。

1. 浏览器只显示第一片文件名，聊天正常。能否直接改源索引？
2. 有人建议用 `ceil(bytes / 4096)` 计算读取单元数。用本章两组输入解释为什么一个用例会通过而另一个失败，并给出已有测试的位置。

<details><summary>对照评审思路</summary>

第一项缺少读取出错的证据，先查说明或显示逻辑。第二项用偏移 8320 构成反例；检查 expert-layout.h 的 ssd_expert_read_of 和 test-source-index.cpp 的有效载荷校验。当前实现已考虑跳过量，因此这是一条应避免的回归，不能包装成已发现的缺陷。若打算引入新的运行策略，按贡献指南先开 Issue 讨论。

</details>

- [ ] 我用完整的层、专家、角色定位了文件区间。
- [ ] 我找到了一个实现符号和一处已有测试，说明测试能发现什么。
- [ ] 我说明了哪些代码不用动，以及何时要先讨论。

[下一章 · 一次缓存未命中](04-cache-miss.md)

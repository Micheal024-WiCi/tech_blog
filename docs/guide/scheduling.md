<!-- SPDX-License-Identifier: Apache-2.0 -->
# 专家缓存与设备调度

先看权重能否复用，再判断在哪里算。两步的成本不同，适合分别验证。

## 权重值得留下吗

两槽里有专家 1 和 3。这一轮还要 4，但 1 和 3 都要用。课程的 CPU 路径先保护命中项，4 可以借用临时缓冲区。多一个槽能留下 4，只有再次请求它时才会少读。

[重放两槽与三槽](../chapters/04-cache-miss.md#c04-start) · [缓存保护源码](../chapters/04-cache-miss.md#c04-4)

## 算得快还要算上搬运

四个专家各占 1 MB，已在锁页内存中。每个在 CPU 上算 100 μs，在 GPU 上算 10 μs，每 MB 传输 100 μs。全留 CPU 预计 400 μs，全搬预计 440 μs，各算两个预计 220 μs。

在调度实验中把每 MB 传输成本改成 15 μs，比较搬三个与四个的完成时间和搬运量。两种方案时间相同时，InferSSD 的这条路径选择搬得更少的方案。

[调节传输成本](../chapters/05-placement.md#c05-kernel) · [复核同分选择](../chapters/07-contribution.md#c07-kernel)

## 哪个指标真的变了

合成样例里预填充读取量从 96 降至 64 MiB，后续生成仍是每秒 8 个 token。提交性能反馈时分别报告读取量、首个 token 等待和后续吞吐。

[计时实验](../chapters/06-timing.md#c06-kernel)

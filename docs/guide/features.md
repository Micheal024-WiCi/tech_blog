<!-- SPDX-License-Identifier: Apache-2.0 -->
# SSD 按需读取

课程里有一次真实对话。Windows 机器可见内存约 31.7 GiB，两片模型合计约 32.8 GiB，已运行的服务仍答出了 5。为什么这两个容量可以不同？

[实机记录与限制](../verification.md#check-1)

## 从路由到文件

模型每层的路由器选择这一步需要的专家。InferSSD 按层号、专家编号和权重组查索引，定位 GGUF 中的字节范围。未命中的专家可以从 SSD 读入，内存还要容纳共享权重、上下文和工作区。

[定位专家权重](../chapters/03-routing.md#c03-kernel) · [工作原理](https://github.com/wici-ai/inferssd/blob/main/docs/architecture/overview.md)

## 相同的读取量也能有不同的等待时间

在时间轴实验中，前两组权重在第 2 ms 就绪，最后一组在第 7 ms 到达。先算能做的 4 ms，再做最后 1 ms，完成时刻从 12 ms 变为 8 ms。把最后一组提前到 2 ms，观察收益是否还在。

[拖动读取时间轴](../chapters/04-cache-miss.md#c04-kernel)

## 复查比较条件

时间轴是教学推演。与 llama.cpp 比较时记录双方版本，固定 GGUF、输入、上下文和设备，区分冷启动与热缓存。一次成功对话不能推出普遍的速度优势。

[八章内核对照索引](../compare.md) · [评测方法](https://github.com/wici-ai/inferssd/blob/main/docs/benchmarks/methodology.md)

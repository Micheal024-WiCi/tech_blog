<!-- SPDX-License-Identifier: Apache-2.0 -->
# 八章内核对照索引

从模型能否运行到如何验证优化。任选一个问题，直接进入对应章节的实验和源码。

- [**00** 模型比内存大，为什么还能回答？](chapters/00-readiness.md#c00-kernel)
- [**01** 服务就绪时，哪些权重已经读过？](chapters/01-first-chat.md#c01-kernel)
- [**02** 两个 token 用到同一位专家，能省下什么？](chapters/02-replay.md#c02-kernel)
- [**03** 拿到专家编号后，内核怎样找到权重？](chapters/03-routing.md#c03-kernel)
- [**04** 缓存没命中，计算一定要等吗？](chapters/04-cache-miss.md#c04-kernel)
- [**05** GPU 算得快，为什么不全搬过去？](chapters/05-placement.md#c05-kernel)
- [**06** 少读了三分之一，为什么生成速度没变？](chapters/06-timing.md#c06-kernel)
- [**07** 同样是 100 微秒，哪种方案少搬一次？](chapters/07-contribution.md#c07-kernel)

读源码时先认版本。旧基线说明 InferSSD 继承了什么。较新的 llama.cpp 快照用来核对双方都具备的能力。下面只比较标注的代码版本，启用条件因模型和后端而异。

`llama.cpp · f42e29fd · ggml/src/ggml-backend.cpp:1577–1636` · `llama.cpp · 08c00f2b · build_lookup · src/llama-moe-cache.cpp:2412–2442` · [InferSSD · expert-layout.h](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/store/expert-layout.h#L22-L54)

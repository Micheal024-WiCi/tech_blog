<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)　/　04　源码与实验

# 一次缓存未命中：专家 3 来了，为什么专家 1 还在？

<!-- lesson answer=2 -->
### 桌上多一个位置，什么时候才有用？

第 00 章的纸片还记得吗？把 1 和 3 放在桌上，两张都要用。现在还要 4。只有两个位置时，可以借用 4，算完就还。有第三个位置就能留下它。留下来叫准入，下次直接拿来用叫命中。

在下面的缓存推演里先选两槽和 C 轮，再换三槽。记下每次的读取请求数。最后切到“探测 4”，再比较一次。

**第三个位置在哪一次省下了读取？**

- 第一次需要 4 时
- 再次需要 4 时

<details><summary>先猜一次，再看解释</summary>

第一次两边都得取 4。再次访问时，两槽还要取三组权重，三槽已经有了。试着换个结尾，只访问 1 和 3。多余的位置还能节省读取吗？

</details>

<!-- investigate -->
### 写一个能识别少算一字节的测试

三层的主机合计是 8 × 40960 + 49152 = 376832，GPU 合计是 339968。平均值都除不尽。答案必须是能覆盖总量的最小整数字节数。先自己写断言，再打开参考文件。

<details><summary>对照参考断言</summary>

```python
assert (mean - 1) * 3 < total <= mean * 3
```

</details>

把下方文件下载到第 01 章练习副本的 framework/tests 目录。若已有同名文件，请先比较。运行后应得到一个通过用例。试着解释为什么减一之后必须严格小于总量。

[test_slot_budget.py](../../examples/test_slot_budget.py)

<!-- os:win -->

**Windows · PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pytest -q framework/tests/test_slot_budget.py
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
.venv/bin/python -m pytest -q framework/tests/test_slot_budget.py
```

<!-- endos -->

<details><summary>核对你的判断</summary>

右边防止少算，左边防止给出过大的数字也通过。独立算得主机 125611、GPU 113323。这里检验的是规划时的平均值，真实槽位仍按各层分配。

</details>

<a id="c04-kernel"></a>

### 缓存没命中，计算一定要等吗？

刚才第一次取专家 4 时，两槽和三槽都要读。即使读取量相同，InferSSD 也有机会让 CPU 先算已经就绪的部分，把余下的读取与计算重叠起来。

看一个使用 SwiGLU 的专家。up 展开输入，gate 调节哪些信号通过，down 把中间结果投回原来的维度。这里的 gate 在专家内部工作，前面选专家的路由器已经完成了选择。

做一道时间题。假设 up 和 gate 在第 2 毫秒到齐，down 在第 7 毫秒到。前半段计算用 4 毫秒，后半段用 1 毫秒。没有其他排队，读取和计算可以并行。

<!-- overlap-demo -->

<details><summary>如果 CPU 拿到前两份权重就开始，最早何时算完？</summary>

第 2 到 6 毫秒先算前半段，等 1 毫秒，最后在第 8 毫秒算完。若等三份到齐再算，要到第 12 毫秒。把 down 的到达时间改成第 2 毫秒，两种安排就都在第 7 毫秒完成。

</details>

<details><summary>查看源码与适用条件</summary>

在 InferSSD 的非阻塞调度分支，CPU 可在就绪位满足 3 时先算 up 和 gate。轮到 down 还要检查位 4。计划交给 GPU 的专家要等三份齐全，掩码为 7。上面的两种时间安排都是教学假设，不能当成两款引擎的跑分。

[UP / GATE / DOWN](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/store/expert-layout.h#L10-L25) → [ready_roles](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L3745-L3758) → [run_nonblocking_down_schedule](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4710-L4782)

第 05 章的 C++ 示例还会调用 ssd_place_ring_time，逐一核对 down 在第 2 至第 10 毫秒到达的九种情况。

[ssd_place_ring_time](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h#L247-L312)

</details>

<!-- journal -->
### 你的贡献笔记

试着把“缓存更大就更快”改成一句有条件、能被验证的话。把原句和改写放在一起。

写出新增断言、它能发现的错误和不会改变的引擎行为。
<!-- /lesson -->

假设内存里只给某一层留了两个位置，已经装着专家 **1** 和 **2** 的权重。下一轮，模型按顺序需要 **3、1**。专家 3 没在内存里。如果先把位置 1 腾出来给它，轮到专家 1 时，刚刚丢掉的权重就要重新读取。

**InferSSD 怎样避免这次多余的读取？** 先用纸笔算一遍，再去看 C++ 中两个循环的顺序。无需安装模型，也可以直接从本章开始。

## 1　先把问题缩小到一层

MoE 是混合专家模型。把专家理解为一组带有独立权重的计算模块。模型的路由器为当前输入选出要参与计算的专家，引擎负责把这些专家的权重送到计算位置。模型选中一个专家，并不意味着此时一定要从 SSD 读它。

本章只跟踪 **CPU 解码路径中的 RAM 专家缓存**。一个槽位容纳一个专家的三组权重。up 和 gate 分别做投影，经过激活与逐元素组合后，down 把中间结果投影回去。下图省去 GPU、预取和并发，假定读取成功。

```mermaid
flowchart TD
    A["本层需要专家 3 和 1"] --> B["先查完整批请求，保护已有命中"]
    B --> C["专家 1 命中"]
    B --> D["专家 3 未命中"]
    D --> E{"允许保留权重吗？"}
    E -->|是| F["预留槽位，读取到槽内"]
    E -->|否| G["读取到临时缓冲区"]
    C --> H["使用内存中的权重计算"]
    F --> H
    G --> H
    F --> I["读取完成且使用者释放后，标记槽位有效"]
```

读图时把两个问题分开。**命中**问的是“现在能不能复用”，**准入**问的是“本次读完，要不要留给以后”。未命中且未获准入的专家仍然可以参与本次计算。

## 2　拿两张纸，模拟四轮访问

在两张纸上分别写 1 和 2，代表两个已占用的槽位。遇到新一轮请求，先圈出本轮会用到的已有专家，再替换没有被圈出的专家。遇到重复编号，按出现次数统计命中。每轮结束后清除圈记。

这组输入来自仓库的 [CPU sink 测试](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/tests/ssd/test-ssd-cpu-sink.cpp)，下面从空缓存开始重放。表里省去了测试中的空轮次和访问另一层的轮次。**编号来自合成测试，和第 01 章那道加法题的实际路由无关。**

| 轮次 | 请求顺序 | 动手做 | 完成后缓存 |
| --- | --- | --- | --- |
| A | 1、2 | 从空缓存开始，两位专家都读入并保留 | 1、2 |
| B | 3、1 | 圈出 1。只剩 2 可以换出，3 读入原来放 2 的位置 | 1、3 |
| C | 3、3、4、1 | 先圈出 3 和 1。想一想，4 的权重放在哪里？ | 先自己填 |
| D | 1、3 | 用这一轮检查刚才的决定 | 先自己填 |

<details><summary>对照答案，重点看 C 轮</summary>

C 轮中，3 出现两次，1 出现一次，共三次命中。4 未命中，两个槽位都受保护，只能借用临时缓冲区。计算结束后缓存仍是 1、3。D 轮两次都命中。若 C 轮把 1 或 3 换掉，D 轮就会暴露这个错误。

</details>

### 把“少读了一次”说准确

在这个测试里，每个未命中的专家对应 up、gate、down 三个读取请求。B 轮有两个专家请求、一次命中，因此需要 **(2 − 1) × 3 = 3 个读取请求**。如果先覆盖 1，再读回 1，就要发出 6 个。少读的是一整组专家权重。

| 轮次 | 命中次数 | 未命中次数 | 新准入数 | 读取请求数 |
| --- | ---: | ---: | ---: | ---: |
| A | 0 | 2 | 2 | 6 |
| B | 1 | 1 | 1 | 3 |
| C | 3 | 1 | 0 | 3 |
| D | 2 | 0 | 0 | 0 |

B、C 的读取请求数相同，但只有 B 留下了新权重。这就是为什么只看读取次数无法判断缓存内容。表中的数字来自该测试的断言，不能换算成真实 SSD 的物理访问次数或对话速度。

## 3　运行一次，再改一个条件

下载[离线练习](../../examples/cache_walk.py)或解压练习包，在能直接看到 `cache_walk.py` 的文件夹打开终端。克隆了教程仓库的读者先从仓库根目录运行 `cd examples`。脚本只用 Python 3 标准库，不联网、不加载权重。没有 Python 时，用上表手算即可。

<!-- os:win -->

**Windows · PowerShell**

```powershell
python cache_walk.py --slots 2
python cache_walk.py --slots 3
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
python3 cache_walk.py --slots 2
python3 cache_walk.py --slots 3
```

<!-- endos -->

第一条命令自动核对上表四轮结果。第二条只多给一个槽位。先预测 C 轮还能否留下 4，再看程序最后追加的探测请求 `[4]`。

| 槽位数 | C 轮处理 4 | D 轮后再访问 4 |
| --- | --- | --- |
| 2 | 走临时缓冲区 | 未命中，需 3 个读取请求 |
| 3 | 替换未受保护的 2 | 命中，需 0 个读取请求 |

多一个槽位的收益要等到再次访问 4 才显现。到 D 轮为止，两组读取请求总数都是 12。若只测到 D 就结束，你会错过差异。

脚本固定一层，按整轮保护命中，优先使用空位，其次替换最久未使用的可用项。它只演示这组输入。真实引擎还检查资源余量、正在进行的读取和缓存策略。若命令提示找不到 Python，可尝试 Windows 的 `py -3`；结果与表格不同，先检查槽位数和是否把追加的探测算进了前四轮。

## 4　回到源码，找出保护专家 1 的那一行

以下按提交 `2a36bcbd` 阅读。在编辑器中搜索符号即可，不需要编译。

| 要找的证据 | 文件与符号 | 阅读提示 |
| --- | --- | --- |
| 如何表示还没找到位置 | [expert-request.h](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-ssd/host/expert-request.h) · `expert_request` | `cache_hit` 和 `cache_admit` 初值均为 −1，非负值是槽位下标，0 也有效 |
| 凭什么认定是同一份权重 | [expert-cache.h](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-ssd/host/expert-cache.h) · `matches`、`key` | 除了层和专家编号，还核对三个角色的文件身份、偏移与有效字节数 |
| 如何避免覆盖后面的命中 | 同一文件 · `prepare` | 找到 `entries[i].protected_now = true`。第一轮遍历所有请求并保护命中。第二轮为缺失项找位置，跳过被保护、已预留或正在读取的项 |
| 4 没拿到槽位，数据去哪儿 | [cpu-sink.cpp](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp) · 搜索 `request.read_target[role] = request.cache_admit` | 有预留位置时直接写缓存，否则写入 I/O 槽位的临时缓冲区 |
| 预留何时变成有效 | 回到 expert-cache.h · `admit` | 三组读取完成且计算线程释放槽位后，设置 `valid`、清除 `reserved`，并累计准入次数 |

在[测试文件](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/tests/ssd/test-ssd-cpu-sink.cpp)中搜索 `policy_miss_before_later_hit_protected`。末尾的两个 1 分别表示预期命中一次、准入一次。继续看 `policy_all_residents_protected_duplicate_hit` 的末尾两个数，正好是 C 轮的 3 和 0。测试还比较计算结果，防止出现读取次数减少、输出却发生错误的情况。

## 5　再看第 01 章的对话

如果连续问两次同一道题，第二次更快，能据此判断专家缓存命中率提高了吗？先确认复用的对象。

| 机制 | 保留的内容 | 能省下的工作 |
| --- | --- | --- |
| 专家权重缓存 | 某层某位专家的模型权重 | 再次需要时的权重读取 |
| KV 缓存 | 已处理 token 的注意力键和值 | 生成下一步时重复计算历史位置的键和值 |
| 前缀复用 | 与新请求开头匹配的已有推理状态，可包含 KV | 重新处理相同输入前缀的部分工作 |

仅凭回复更快无法区分这几种情况。要检验专家缓存，先固定模型和输入，控制前缀复用，再核对同一阶段的命中、读取和耗时记录。看不到对应字段时，就把命中率记为未知。

**过关题**　如果给 C 轮加一个槽位，为什么 C 轮仍需读取专家 4？请用“本轮命中”和“下一次复用”各写一句话。

<details><summary>参考答案</summary>

C 轮开始时两组缓存都没有 4，所以本轮均未命中。多出的容量允许保留 4 的权重，等到后续探测再次请求 4 时才省去读取。

</details>

## 贡献练习　让测试抓住一次错误替换

刚才用 C 轮和再次探测 4 找到省读取的时机。这里回到 B 轮，因为两种容量的命中和读取次数相同，留下的成员却不同。这样才能检验只查计数会漏掉什么。

第 01 章练习把现象写清楚。现在要让代码也能辨认错误。假设有人改了教学脚本，B 轮结束时错误地保留了专家 2 和 3，却仍打印一次命中、一次准入。只核对这轮的计数，能及时发现吗？

**交付一个本地补丁和一份 PR 草稿。** 在自己的干净练习副本中操作。只改 [cache_walk.py](../../examples/cache_walk.py) 的自检，不改引擎。当前脚本核对每轮计数，练习要额外核对 B 轮结束时的成员。

1. 在脚本所在目录运行第 3 节的两条命令，保留基线。使用下载文件的读者先把原稿复制为 `before.py`，保留 `cache_walk.py` 用于练习。找到 `main` 中已经排好序的 `slots`。先写下两种容量下的预期列表。
2. 在循环中加一条仅限 B 轮的检查。错误信息应包含轮次、预期值和实际值。临时在检查前插入 `if name == "B" and n == 2: slots = [2, 3]`，验证新检查能报错。这个模拟只更改本轮显示的副本，原计数检查仍会通过。
3. 移除临时错误，保留新检查。重新运行两条命令。如果脚本已受 Git 跟踪，在仓库根目录执行下面的命令，确认改动只包含这项自检。若单独下载或文件尚未被跟踪，用 `git diff --no-index -- before.py cache_walk.py` 比较原稿和练习稿（有差异时退出码为 1）。标题检查需在完整的 InferSSD 引擎仓库根目录执行。

<!-- os:win -->

**Windows · PowerShell**

```powershell
git diff --check -- examples/cache_walk.py
git diff -- examples/cache_walk.py
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
git diff --check -- examples/cache_walk.py
git diff -- examples/cache_walk.py
```

<!-- endos -->

练习标题留在本地。准备真实贡献时，按[引擎自检清单](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md#pre-pr-self-check)检查你的标题和改动范围。

<details><summary>先动手，再看参考补丁与 PR 草稿</summary>

在循环内原来的计数检查之前插入以下内容，保持与原检查相同的缩进。

```python
if name == "B":
    expected_slots = [1, 3] if n == 2 else [1, 2, 3]
    if slots != expected_slots:
        raise RuntimeError(f"{name}: expected {expected_slots}, got {slots}")
```

**标题**　`docs: verify cache contents after round B`

**问题与改动**　教学脚本只比较计数，无法直接指出 B 轮结束时保留了错误的专家。新增两种容量下的成员检查。范围仅限教程脚本，因此使用 docs。若修改的是 CPU 模块的原生测试，按被测模块使用 cpu。

**验证**　填写你实际运行的命令、临时错误触发的提示和恢复后的两组输出。标明未运行原生测试，未检验真实 SSD 性能。不要勾选没有执行的检查。

</details>

- [ ] 我能解释为什么三个槽位下专家 2 仍在。
- [ ] 我能展示改动如何发现错误，以及移除模拟错误后的两组结果。
- [ ] 我检查过 diff，并按 [PR 模板](https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md) 写清验证边界。

这是模拟题，保留在本地即可。遇到真实缺口时，先查重，再按[贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)准备单一主题的 PR。新增运行策略应先开 Issue 讨论。

[下一章 · 权重在哪里计算](05-placement.md)

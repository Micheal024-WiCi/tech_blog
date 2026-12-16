<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)

# 权重在哪里计算：别让一行 GPU 日志替你下结论

<!-- lesson answer=1 -->
### 显卡在忙，它到底在忙什么？

CPU 是通用处理器，GPU 擅长许多相似的并行计算。想象两人一起做饭，一个切菜，一个炒菜。只看厨房灯亮着，分不出谁在炒。日志也一样，要看具体任务。

先读懂问题叫预填充，接着逐步生成叫解码。下面两行模拟记录只覆盖预填充。第一列是层号，第二列是设备编号，第三列是交给 GPU 的路由数。

```text
prefill     gpu_device    gpu_routes
layer 7          0             12
layer 8          0              0
```

**可以确认哪一件事？**

- 第 7 层预填充有 GPU 工作
- 第 8 层解码全由 CPU 完成

<details><summary>先猜一次，再看解释</summary>

12 表示路由条数，同一个专家可能被选中多次。要知道解码在哪儿做，再找同一次请求的解码记录。没有记录就写未知。

</details>

<!-- investigate -->
### 让刚才通过的测试故意失败一次

只在练习分支做。先用 git status --short 确认 routing.py 没有自己的修改。临时把下方返回式中的主机项从第一行换成第二行，保留 GPU 项。运行原用例和新增用例，记录差别，立即用编辑器撤销这一处修改。

[framework/src/inferssd/strategy/routing.py](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/src/inferssd/strategy/routing.py#L57)

```text
-(-host // experts.layers)
host // experts.layers
```

<!-- os:win -->

**Windows · PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pytest -q framework/tests/test_routing_estimate.py::test_cache_slots_are_each_layer_size framework/tests/test_slot_budget.py
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
.venv/bin/python -m pytest -q framework/tests/test_routing_estimate.py::test_cache_slots_are_each_layer_size framework/tests/test_slot_budget.py
```

<!-- endos -->

原来的四层平均值刚好是整数。故意舍尾后，旧例通过，新例报出主机 125610。恢复后重跑应两项都通过。用下面的 diff 确认估算实现没有残留改动。这只验证了测试辨别力，不能据此上报引擎故障。

```sh
git diff HEAD -- framework/src/inferssd/strategy/routing.py
```

<a id="c05-kernel"></a>

### GPU 算得快，为什么不全搬过去？

llama.cpp 的一种缓存策略按配置比例把部分未命中交给 CPU。InferSSD 还会估算这一层的传输和计算何时结束。试着只改变传输成本，观察内核会把多少工作留在 CPU。

这次只看一个 token。四个专家各 1 MB，各用一次，都在锁页主存里，可以直接发起传输。每个专家在 CPU 算 100 μs，在 GPU 算 10 μs。每搬一个占用一个空槽。忽略启动开销和争用，本例无需读盘。

先猜每 MB 传输 100 μs 时该搬几个。再把传输耗时调到 1 和 450。最后回到 100，只留一个空槽。

<!-- placement-demo -->

这个特例可以手算。搬 k 个，CPU 同时算剩余的，耗时 (4 − k) × 100。GPU 等这批权重依次传完再算，耗时 k × (每 MB 传输耗时 + 10)。取两边较晚的结束时间。若最低耗时相同，选搬得少的方案。

> 例如有四个空槽、每 MB 传输 100 μs。全留 CPU 要 400 μs，全给 GPU 要 440 μs。各算两个时，CPU 用 200 μs，GPU 连传输共用 220 μs，整层预计 220 μs。

<details><summary>查看源码与适用条件</summary>

真实的规划器还要筛掉不能搬的专家，按路由数和就绪时间排序，再比较从队首搬走不同数量的方案。若读请求多于环形缓冲区的槽位，它会改用另一种估算。这里的手算公式只覆盖上面这组条件。

[plan_decode](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L2540-L2545) · [ssd_place_layer](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h#L430-L591) · [ssd_place_best_prefix](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h#L155-L163)

[llama.cpp · CPU share](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L2009-L2053)

</details>

<details><summary>用真实函数复核推演</summary>

在新建的空目录中保存下面两个文件，保留文件名。一个是课程的 C++17 测试程序，另一个是 InferSSD 固定版本的头文件。用已经安装的编译器在该目录运行对应命令。

[compare_placement.cpp](../../examples/compare_placement.cpp) + [layer-plan.h](https://raw.githubusercontent.com/wici-ai/inferssd/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h)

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

<!-- journal -->
### 你的贡献笔记

请别人按你的改写试一次，或自己从头再试。记录哪一步验证过，哪一步还需帮助。

记录基线、临时错误和恢复后的输出。这里跑到了哪段 Python？哪些硬件没有测？
<!-- /lesson -->

第 04 章里，专家 3 的权重进入了 RAM。另一位同学看到显卡有占用，于是写下“专家 3 在 GPU 上执行”。从存放位置到计算设备，中间还缺哪条证据？

> **本章任务**　分别判断预填充和解码阶段能确认的执行位置。先用合成事件练习，再按需查看自己的运行记录。无需新下载模型。

## 1　沿时间轴分两段看

你问“2 加 3 等于几”，引擎先处理整段输入，这叫预填充（prefill）。同一个专家可能同时服务多个输入 token，读一次权重可以用于多行计算。接着，模型根据已有上下文继续生成，这叫解码（decode）。普通单路解码每一步的工作量往往更小；推测解码还可能一次验证多行。

| 要判断的工作 | 预填充 | 解码 |
| --- | --- | --- |
| 稠密计算 | 查加载时的设备分配和实际后端 | 结合该阶段执行记录，不能从专家计数推出 |
| 路由专家 | 查本次请求对应层的路由统计 | 需要解码阶段的执行记录 |
| 权重读取 | 当层读取字节可能包含多行共享的数据 | 还要考虑缓存、预取和已驻留的权重 |

即使稠密层在 GPU 上，路由专家也可能交给 CPU。反过来，一次 GPU 专家计算也不足以证明该专家一直驻留在显存。

## 2　读懂三条可能的路径

| 路径 | 权重与计算 | 优先核对 |
| --- | --- | --- |
| CPU 专家路径 | 主机缓存或临时缓冲区提供权重，CPU 执行专家计算 | [cpu-sink.cpp](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp) 中的 `cache.prepare` 与 `read_target` |
| CUDA 或 ROCm 显存层 | 可将部分专家权重保留在显存，实际分配受可用容量和计划影响 | [配置说明](https://github.com/wici-ai/inferssd/blob/main/docs/reference/configuration.md) 中的 `vram.budget` 及当次设备记录 |
| 共享内存 GPU 路径 | 符合条件的 Metal 或 Vulkan 配置可在预填充时把工作量大的专家交给 GPU，跨层不保留这些权重 | [graph-lane.cpp](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/ggml/src/ggml-ssd/gpu/graph-lane.cpp) 与[架构说明](https://github.com/wici-ai/inferssd/blob/main/docs/architecture/overview.md) |

对本课源码版本，`vram.budget = 0` 让路由专家走 CPU，不能据此推断稠密层也都在 CPU。`auto` 表示自动规划，不保证显存层实际启用。不要把不同后端的限制相互套用。

## 3　从事件中找直接证据

下面是两行**合成教学事件**，字段参照 [cpu-runtime.h](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/src/ssd/cpu-runtime.h) 中的 `ssd.prefill.layer`。假设来自同一请求，序号仅用于区分先后。

```jsonl
{"v":1,"seq":20,"ev":"ssd.prefill.layer","layer":7,"n_tokens":36,"gpu_device":0,"gpu_routes":12,"read_bytes":8192}
{"v":1,"seq":21,"ev":"ssd.prefill.layer","layer":8,"n_tokens":36,"gpu_device":0,"gpu_routes":0,"read_bytes":4096}
```

第 7 层报告 12 条 GPU 路由。它们可能重复使用同一位专家，不能写成 12 位不同专家。第 8 层同样出现设备 0，但本条记录中 GPU 路由为零。两行都没有逐专家编号，也没有解码事件。

**试着填表**　把“第 7 层预填充有 GPU 路由”“专家 3 命中显存”“第 8 层解码走 CPU”分别标成已证实或未知。

<details><summary>核对证据</summary>

只有第一句能证实。第二句需要专家编号和显存命中证据；第三句要看解码阶段。两行读取量可加成 12288 字节，但只覆盖给出的两层。

</details>

## 4　可选：查看自己的有效配置

使用你自己启动的服务。在启动输出中找到本次运行的 `native-events.jsonl` 路径。在终端任意目录运行下列命令，输入不带引号的实际路径。只读取选定文件，不打印模型路径和完整配置。建议先正常停止本轮服务，避免读到尚未写完的一行。

<!-- os:win -->

**Windows · PowerShell**

```powershell
$events = Read-Host '本次 native-events.jsonl 路径'
Get-Content -LiteralPath $events -Encoding UTF8 | ForEach-Object {
    $e = $_ | ConvertFrom-Json
    if ($e.ev -eq 'ssd.settings') {
        $e.values | Select-Object 'vram.budget','host.budget_mib','prefetch.depth'
    }
    if ($e.ev -eq 'ssd.prefill.layer') {
        $e | Select-Object seq,layer,n_tokens,gpu_device,gpu_routes,read_bytes
    }
} | Select-Object -First 12
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
printf '本次 native-events.jsonl 路径：'
IFS= read -r events
python3 - "$events" <<'PY'
import json, sys
count = 0
with open(sys.argv[1], encoding="utf-8") as log:
    for line in log:
        e = json.loads(line)
        if e["ev"] == "ssd.settings":
            v = e["values"]
            print({k: v.get(k, "未提供") for k in
                   ("vram.budget", "host.budget_mib", "prefetch.depth")})
        elif e["ev"] == "ssd.prefill.layer":
            print({k: e.get(k) for k in
                   ("seq", "layer", "n_tokens", "gpu_device", "gpu_routes", "read_bytes")})
        else:
            continue
        count += 1
        if count == 12:
            break
PY
```

<!-- endos -->

<!-- os:mac -->

**macOS · 终端**

Metal 使用统一内存。观察预填充重负载专家是否走 GPU 时，还需核对具体执行记录。统一内存总量不能再加上一份显存。

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

先在启动记录中区分 CUDA 与 Vulkan。Windows 10 使用重叠 ReadFile；不要仅凭没有 IoRing 就认定未从 SSD 读取。

<!-- endos -->

<!-- os:linux -->

**Linux · Bash**

Linux 主机预算由 cgroup v2 控制，`host.budget_mib` 缺失时不填零。标明是原生运行还是容器，并记录实际使用的 CUDA、ROCm 或 CPU 路径。

<!-- endos -->

没有逐层事件时，先看 `inferssd serve --help` 是否支持 `--layer-events`。若支持，可在下一次自己启动的本地 `serve -m` 命令后追加这个开关，只发一次请求后正常停服。逐层事件会持续写盘。默认关闭或版本不同都可能造成缺失，缺失不等于数值为零。

这里的命令只供抽查。多请求混在同一文件时，不能把前 12 条当成一个请求的全部数据。正式计量还要检查事件序列、版本和请求边界，见[遥测契约](https://github.com/wici-ai/inferssd/blob/main/docs/reference/telemetry.md)。

## 贡献练习　标出补丁影响的设备

取出第 04 章自检补丁。为它写一张验证范围表，再假设有人把同样的“保护命中”逻辑改在原生 `prepare` 中，说明两者的评审要求有何不同。

| 检查项 | 教学脚本补丁 | 假设修改原生缓存 |
| --- | --- | --- |
| 直接影响 | Python 练习的错误提示 | 填写可能改变的命中和替换行为 |
| 已验证 | 填写亲自运行的容量和结果 | 若没编译，写未验证 |
| 回归风险 | 三槽预期误写成两槽 | 补充一个同轮重复访问反例 |
| 需要协助 | 填写真正缺少的检查 | 指出一类需要设备复测的后端和观察指标 |

<details><summary>参考评审留言</summary>

“本次仅增加教学脚本 B 轮成员检查。若改动原生缓存，请验证请求 [3, 3, 4, 1] 在两个槽位时仍保护 1 和 3，并比较计算输出。有 CUDA 设备的同学可复核开启显存层时的结果与回退情况。”这段话请求了验证，没有把它说成已经完成。

</details>

- [ ] 我注明了操作系统、后端，分别写出了预填充与解码的已知项和未知项。
- [ ] 我区分了教学脚本改动与原生引擎改动的验证范围。
- [ ] 我给出了一条具体的回归风险和可操作的协助请求。

[下一章 · 读懂一次请求的耗时](06-timing.md)

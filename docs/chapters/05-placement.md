<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)

# 权重在哪里计算：别让一行 GPU 日志替你下结论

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
| CPU 专家路径 | 主机缓存或临时缓冲区提供权重，CPU 执行专家计算 | [cpu-sink.cpp](https://github.com/wici-ai/inferssd/blob/main/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp) 中的 `cache.prepare` 与 `read_target` |
| CUDA 或 ROCm 显存层 | 可将部分专家权重保留在显存，实际分配受可用容量和计划影响 | [配置说明](https://github.com/wici-ai/inferssd/blob/main/docs/configuration.md) 中的 `vram.budget` 及当次设备记录 |
| 共享内存 GPU 路径 | 符合条件的 Metal 或 Vulkan 配置可在预填充时把工作量大的专家交给 GPU，跨层不保留这些权重 | [graph-lane.cpp](https://github.com/wici-ai/inferssd/blob/main/engine/ggml/src/ggml-ssd/gpu/graph-lane.cpp) 与[架构说明](https://github.com/wici-ai/inferssd/blob/main/docs/architecture.md) |

对本课源码版本，`vram.budget = 0` 让路由专家走 CPU，不能据此推断稠密层也都在 CPU。`auto` 表示自动规划，不保证显存层实际启用。不要把不同后端的限制相互套用。

## 3　从事件中找直接证据

下面是两行**合成教学事件**，字段参照 [cpu-runtime.h](https://github.com/wici-ai/inferssd/blob/main/engine/src/ssd/cpu-runtime.h) 中的 `ssd.prefill.layer`。假设来自同一请求，序号仅用于区分先后。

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

这里的命令只供抽查。多请求混在同一文件时，不能把前 12 条当成一个请求的全部数据。正式计量还要检查事件序列、版本和请求边界，见[遥测契约](https://github.com/wici-ai/inferssd/blob/main/docs/telemetry.md)。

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

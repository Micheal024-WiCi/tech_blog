# 本机端侧模型横评：InferSSD vs Ollama

测试日期：2026-12-23　机器：Windows 11 / i7-12700H / 15.7 GiB / RTX 3060 Laptop（扩展引擎见第 6 节）
软件：InferSSD `261222.730 (dc8145e)`（Vulkan 包 + 后装的 CUDA 包）、Ollama `0.40.22`
完整基线见 `baseline/machine.json`，原始数据见 `baseline/results.csv`，复现方法见 `README.md`。

> **驱动说明**：第 1–5 节的小模型数据和 Qwen4 的 `InferSSD` 行是在 NVIDIA 驱动 512.89（CUDA 11.6，`nvidia-smi` 报
> `Failed to initialize NVML`）下用 **Vulkan 包**测的。之后驱动升级到 **621.47（CUDA 13.5）** 并换装 CUDA 包，
> Qwen4 的 CUDA 数据与 Strata 数据见第 6 节（`baseline/results.csv` 中 `inferssd-cuda`、`strata` 两行）。
> 小模型未在驱动更新后重测。

## 1. 结果总表

同一份 GGUF、相同提示词与参数（`temperature=0`、`context=4096`）。
解码吞吐取 128 token 代码题；预填充取约 950–2600 token 的长提示。

| 模型 | 引擎 | 加载 s | TTFT s | 预填充 tok/s | 解码 tok/s | 工作集 GB | 2+3 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| SmolLM2-135M | InferSSD | 3.06 | 0.090 | **7080** | **478** | 0.16 | 否* |
| SmolLM2-135M | Ollama | **1.14** | 0.098 | 699 | 284 | 0.27 | 否* |
| Qwen2.5-0.5B | InferSSD | 2.07 | **0.051** | **1571** | **279** | 0.20 | 5 |
| Qwen2.5-0.5B | Ollama | **0.91** | 0.116 | 344 | 114 | 0.61 | 5 |
| Llama-3.2-1B | InferSSD | 2.59 | 0.094 | **1940** | **242** | 0.21 | 5 |
| Llama-3.2-1B | Ollama | **1.19** | 0.094 | 332 | 63 | 1.00 | 5 |
| Qwen2.5-3B | InferSSD | 4.11 | **0.092** | **267** | **110** | 0.22 | 5 |
| Qwen2.5-3B | Ollama | **1.91** | 0.303 | 121 | 26 | 2.21 | 5 |
| Qwen2.5-7B | InferSSD | 6.21 | **0.254** | **456** | **57** | 0.33 | 5 |
| Qwen2.5-7B | Ollama | **3.93** | 0.746 | 55 | 12 | 4.70 | 5 |
| Qwen4-35B-A3B | InferSSD（Vulkan 包，驱动 512.89） | 37.4 | 3.535 | 46.6 | 12.0 | 7.95 | 5 |
| Qwen4-35B-A3B | InferSSD（CUDA 包，驱动 621.47） | 15.4 | 3.493 | **135.3** | **15.8** | 10.06 | 5 |
| Qwen4-35B-A3B | Strata v0.2.40（CUDA，驱动 621.47） | 40.2 | **2.526** | 69.7 | 4.7 | 3.55 | 5 |
| Qwen4-35B-A3B | Colibri v2.4.0（Vulkan，驱动 512.89） | 32.1 | 4.157 | 65.0 | 5.38 | 3.03 | 5 |
| Qwen4-35B-A3B | Colibri v2.4.0（CPU，驱动 512.89） | **3.55** | 9.522 | 6.8 | 3.91 | 2.85 | 5 |
| Qwen4-35B-A3B | Ollama | — | — | — | — | — | 无法导入** |

表中“预填充 / 解码”取长提示（约 868 token）预填充和 128 token 代码题解码；全部字段（数学题 prompt token 数、数学题预填充/解码、长提示 token 数）见第 6 节全字段表与 `baseline/results.csv`。

\* SmolLM2-135M 中文能力很弱，回答不是 5；这是模型能力，不是引擎错误。
\*\* Ollama 0.40.22 从本地导入分片 GGUF 报 `invalid split GGUF: ... has 1 shards, expected 2`。
这不代表 Ollama 不能运行其官方仓库的大模型，只代表“本地分片文件导入”这条路走不通。

## 2. 横向差距

| 模型 | 预填充倍数（InferSSD / Ollama） | 解码倍数 | 加载（Ollama 更快） |
| --- | ---: | ---: | ---: |
| SmolLM2-135M | 10.1× | 1.7× | 0.37× 用时 |
| Qwen2.5-0.5B | 4.6× | 2.5× | 0.44× 用时 |
| Llama-3.2-1B | 5.8× | 3.8× | 0.46× 用时 |
| Qwen2.5-3B | 2.2× | 4.2× | 0.46× 用时 |
| Qwen2.5-7B | 8.3× | 4.6× | 0.63× 用时 |

结论：在**默认配置、CPU/Vulkan 路径、同一份权重**下，InferSSD 的预填充快 2.2–10 倍，
解码快 1.7–4.6 倍；Ollama 的模型加载更快（其 `load_duration` 不含服务启动）。
内存口径不同：InferSSD 用 mmap，工作集明显更低；Ollama 的 `llama-server`
工作集接近模型文件大小。不能只凭工作集断言“内存效率高”。

## 3. 上下限

- **下限**：SmolLM2-135M，105 MB，加载 3 s，解码约 480 tok/s，但中文和算术很弱。
- **常驻内存上限**：Qwen2.5-7B，4.68 GB，Ollama 工作集 4.7 GB、解码 12 tok/s；
  InferSSD 解码 57 tok/s。
- **超过内存的上限**：Qwen4-35B-A3B，32.8 GiB 文件、15.7 GiB 内存，InferSSD 可运行：
  驱动 512.89 + Vulkan 包时加载 37 s、TTFT 3.5 s、预填充 46.6 tok/s、解码 12 tok/s、工作集约 8 GB；
  驱动 621.47 + CUDA 包时加载 15.4 s、TTFT 3.49 s、预填充 135.3 tok/s、解码 15.8 tok/s、工作集 10.1 GB。
  Ollama 受限于本地分片导入，本机无法用同一份文件对比。
- 未测：Qwen2.5-14B（约 9 GB，Ollama 大概率可跑）、32B 稠密模型（超过 15.7 GiB，
  需要交换或 SSD 卸载），建议作为下一轮补充。

## 4. 可直接用于宣传的表述

- “在同一台 15.7 GiB 内存的笔记本上，同一份 GGUF，InferSSD 的预填充比 Ollama
  默认配置快 2.2–10 倍，解码快 1.7–4.6 倍。”
- “32.8 GiB 的 Qwen4-35B-A3B 在 15.7 GiB 内存的机器上可以运行：Vulkan 包加载 37 秒、首 token 3.5 秒、解码约 12 token/s；
  换成 CUDA 包后加载 15 秒、首 token 3.5 秒、长提示预填充 135 token/s、解码约 16 token/s。”
- “Ollama 0.40.22 不支持从本地分片 GGUF 导入模型；7B 需要单文件版本。”
- “国内从 ModelScope 下载权重约 23.5 MB/s，明显快于本次的 HF 镜像。”

### 不要这样写

- 不要把第 1–5 节的小模型数据写成“CUDA 性能”：它们是驱动 512.89 下的 Vulkan 包数据；CUDA 只有第 6 节 Qwen4 的两行。
- 不要说“InferSSD 内存效率高 14 倍”：工作集口径不同（mmap vs 全量驻留），
  只能写“工作集更低，统计口径见报告”。
- 不要把 SmolLM2 的 2+3 失败写成引擎 bug；它本来就答不好中文算术。
- 不要把单次测量当成稳定基准；宣传数字建议标注“单次、默认配置、CPU/Vulkan”。

## 5. 下一轮建议

1. ~~更新 NVIDIA 驱动到 576.57+，重装 InferSSD 的 CUDA 包，补 GPU 路径数据。~~ 已完成（驱动 621.47，见第 6 节）；小模型可在 CUDA 包下重测。
2. 每个模型重复 3 次，取中位数与波动范围。
3. 补 Qwen2.5-14B（Ollama 与 InferSSD）和 Ollama 官方仓库模型（网络恢复后）。
4. 增加真实业务提示词（摘要、客服问答）与质量评分，而不只看速度。
5. 若要跨机器比较，先运行 `collect_meta.py`，确认驱动、后端和内存一致。

## 6. 扩展引擎：Colibri、Strata、Project Maya、Basalt

同一天在同一台机器、同一份 Qwen4-35B-A3B UD-Q4_K_M GGUF 上补测了四个新引擎，细节与硬件门槛见 `ENGINES.md`。
首轮在驱动 512.89 下只有 Colibri 能跑；升级到驱动 621.47（CUDA 13.5）并换装 InferSSD CUDA 包后复测，
InferSSD CUDA 包与 Strata 都拿到了数据。

### 6.1 全字段横评（Qwen4-35B-A3B UD-Q4_K_M，`temperature=0`，`context=4096`）

与 `baseline/results.csv` 的列一一对应：数学题（prompt token 数 / 预填充 tok/s / TTFT / 解码 tok/s）、长提示（token 数 / 预填充 tok/s）、代码题解码 tok/s、加载 s、工作集 GB、2+3 答案。
Colibri 不返回服务端 `timings`，数学题解码一栏没有数据（`—`）。

| 引擎 | 版本 | 驱动 | 后端 | 加载 s | 工作集 GB | 数学题 tok | 数学题预填充 tok/s | TTFT s | 数学题解码 tok/s | 长提示 tok | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| InferSSD | 261222.730 | 621.47 | **CUDA（预热后）** | 15.38 | 10.06 | 35 | 5.56 | 3.493 | 9.53 | 868 | **135.33** | **15.81** | 5 |
| InferSSD | 261222.730 | 621.47 | CUDA（首次，含标定） | 245.18 | 9.99 | 35 | 10.83 | 3.482 | 9.37 | 868 | 136.19 | 13.58 | 5 |
| InferSSD | 261222.730 | 512.89 | Vulkan 包（旧数据） | 37.41 | 7.95 | 35 | 12.32 | 3.535 | 10.16 | 868 | 46.62 | 12.03 | 5 |
| Strata | v0.2.40 / 引擎 0.1.89 cuda13 | 621.47 | CUDA（第 1 次） | 40.17 | 3.55 | 36 | 15.6 | 2.526 | 9.0 | 869 | 69.7 | 4.7 | 5 |
| Strata | 同上 | 621.47 | CUDA（第 2 次） | 48.24 | 3.23 | 36 | 15.7 | 2.383 | 9.6 | 869 | 55.7 | 4.7 | 5 |
| Strata | 同上 | 621.47 | CUDA（第 3 次） | 49.28 | 4.06 | 36 | 10.9 | 2.908 | 4.6 | 869 | 70.7 | 7.1 | 5 |
| Colibri | v2.4.0 | 512.89 | Vulkan（旧数据） | 32.11 | 3.03 | 36 | 12.03 | 4.157 | — | 869 | 64.98 | 5.38 | 5 |
| Colibri | v2.4.0 | 512.89 | CPU（旧数据） | 3.55 | 2.85 | 36 | 5.25 | 9.522 | — | 869 | 6.81 | 3.91 | 5 |
| Ollama | 0.40.22 | — | — | — | — | — | — | — | — | — | — | — | 无法导入** |

- `baseline/results.csv` 收录上表全部 8 行已测数据：InferSSD CUDA 预热后（`inferssd-cuda`）与首次标定（`inferssd-cuda-cold`）、InferSSD Vulkan 旧行（`inferssd`）、Strata 三次（三行 `strata`）、Colibri 两行（`colibri`、`colibri-vulkan`）。
- 代码题答案：InferSSD 两行带 docstring（`Return the sum of a and b.` 的三引号文档串，约 28 token），Colibri 与 Strata 是 `return a + b`（约 18 token）；解码 tok/s 按各自输出速率计。
- 数学题预填充只有 35–36 token，主要反映首请求冷启动，比较以长提示预填充为准；数学题解码输出只有 2 token，波动大，仅作参考。
- 不可运行：Project Maya v1.2.35（驱动 621.47 已通过，缺 CUDA Toolkit 12.8 的 nvcc 与 VS 2022 Build Tools）、Basalt v0.11.0（驱动 621.47 已通过，但只支持 Blackwell sm_120，本机 RTX 3060 是 Ampere sm_86），详见 `ENGINES.md`。

- **驱动更新带来的变化（InferSSD）**：安装器自动改选 CUDA 包（`gpu_backends = ["CUDA"]`）。换 GPU 后端后首次启动做一次硬件标定，加载 245 s；预热后加载 15.38 s、工作集 10.06 GB。
  长提示预填充 135.33 vs 旧 Vulkan 包 46.62 tok/s（约 2.9 倍），代码题解码 15.81 vs 12.03 tok/s（约 1.3 倍），TTFT 3.493 vs 3.535 s（持平）。
- **Strata**：驱动 512.89 时在模型准备阶段失败（要求驱动 580+，且不接受 UD-Q4_K_M 分片）；驱动 621.47 下同一命令模型校验通过（23.7 GB + 11.5 GB），
  自动安装 Qwen4 专用引擎 0.1.89（windows-x86_64-cuda-cuda13，861 MB）并正常服务。默认开 thinking（会先输出 `reasoning_content`），基准用 `--thinking off`。
  三次运行：预填充 55.7–70.7 tok/s、解码 4.7–7.1 tok/s、TTFT 2.38–2.91 s、加载 40–49 s、工作集 3.2–4.1 GB；三次都写进了 `baseline/results.csv`。
  原因是 15.7 GiB 内存装不下它的常驻专家缓存（需要 17.95 GiB），专家从文件按需读，一轮基准累计读盘约 71 GB，解码命中率 17%–28%。
- **Colibri**：仍是加载最快（CPU 3.6 s）、内存最低（2.85–3.03 GB）的引擎；Vulkan 下预填充 64.98 tok/s。驱动更新后未重测（它走 CPU/Vulkan，官方另有 CUDA 包未测）。
- **Project Maya**：驱动更新后 `START-MAYA.bat --check` 通过 GPU 与驱动检查（`GPU 0 (RTX 3060 Laptop GPU, 6 GB) - can be used`、`NVIDIA driver 621.47`），
  但缺 CUDA Toolkit 12.8（nvcc）和 Visual Studio Build Tools 的 “Desktop development with C++”，setup 停止；另外提示 6 GB 显存对部分模型偏小、页面文件 1 GB 建议调到 14 GB。
- **Basalt**：驱动已满足（`the NVIDIA driver 621.47 (CUDA 13.5)`），但 `no Blackwell GPU of compute capability 12.0 is visible (found GPU 0 RTX 3060 Laptop GPU (8.6))`；
  另外缺 cuBLAS 13 DLL、`uv`/Python。硬件代际不符，换驱动无法解决。
- **口径**：InferSSD 与 Strata 是服务端 `timings`；Colibri 是客户端计时（`prompt_tokens / TTFT`、`(completion_tokens-1)/首末块间隔`）。Colibri 与 Strata 默认开 thinking，基准分别用 `enable_thinking: false` / `--thinking off` 对齐。
- **重要更正**：NVML 失败不等于 GPU 不可用——驱动 512.89 时 Vulkan 就可用（Colibri 日志确认）；驱动 621.47 后 CUDA 也可用（InferSSD 与 Strata 均走 CUDA）。

补充宣传口径：

- “同一台 15.7 GiB 内存的 RTX 3060 笔记本，升级驱动到 621.47 后，InferSSD CUDA 包把 Qwen4-35B-A3B 的长提示预填充从 Vulkan 包的 46.6 提到 135.3 tok/s（约 2.9 倍），解码从 12.0 提到 15.8 tok/s；预热后加载 15 秒。”
- “Colibri（Vulkan）和 Strata（CUDA）也跑完了同一份 32.8 GiB 的 Qwen4-35B-A3B：Strata 首 token 2.53 秒、工作集 3.6 GB 最低，但解码 4.7 tok/s；InferSSD CUDA 解码 15.8 tok/s，约为 Strata 的 3.4 倍、Colibri Vulkan 的 2.9 倍。”
- 不要写“Maya/Basalt 不支持 Qwen4”或“性能差”——Maya 只是缺 CUDA Toolkit 与 VS Build Tools，Basalt 要求 Blackwell 显卡；Colibri 的旧数据是驱动 512.89 下测的，不要和 CUDA 数据当作同驱动对比。

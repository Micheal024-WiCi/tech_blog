# 本机端侧模型横评：InferSSD vs Ollama

测试日期：2026-12-23　机器：Windows 11 / i7-12700H / 15.7 GiB / RTX 3060 Laptop（扩展引擎见第 6 节）
软件：InferSSD `261222.730 (dc8145e)`（Vulkan 包）、Ollama `0.40.22`
完整基线见 `baseline/machine.json`，原始数据见 `baseline/results.csv`，复现方法见 `README.md`。

> 注意：本机 NVIDIA 驱动 512.89 低于 CUDA 包要求，`nvidia-smi` 报
> `Failed to initialize NVML`，本次数据属于 **CPU/Vulkan 路径**，不代表 CUDA 性能。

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
| Qwen4-35B-A3B | InferSSD | 37.4 | 3.535 | **46.6** | **12.0** | 7.95 | 5 |
| Qwen4-35B-A3B | Ollama | — | — | — | — | — | 无法导入** |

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
  加载 37 s、TTFT 3.5 s、预填充 46.6 tok/s、解码 12 tok/s、工作集约 8 GB。
  Ollama 受限于本地分片导入，本机无法用同一份文件对比。
- 未测：Qwen2.5-14B（约 9 GB，Ollama 大概率可跑）、32B 稠密模型（超过 15.7 GiB，
  需要交换或 SSD 卸载），建议作为下一轮补充。

## 4. 可直接用于宣传的表述

- “在同一台 15.7 GiB 内存的笔记本上，同一份 GGUF，InferSSD 的预填充比 Ollama
  默认配置快 2.2–10 倍，解码快 1.7–4.6 倍。”
- “32.8 GiB 的 Qwen4-35B-A3B 在 15.7 GiB 内存的机器上可以运行：加载 37 秒，
  首 token 3.5 秒，解码约 12 token/s。”
- “Ollama 0.40.22 不支持从本地分片 GGUF 导入模型；7B 需要单文件版本。”
- “国内从 ModelScope 下载权重约 23.5 MB/s，明显快于本次的 HF 镜像。”

### 不要这样写

- 不要说“GPU 性能”或“CUDA 对比”：本机 NVML 初始化失败，GPU 未确认启用。
- 不要说“InferSSD 内存效率高 14 倍”：工作集口径不同（mmap vs 全量驻留），
  只能写“工作集更低，统计口径见报告”。
- 不要把 SmolLM2 的 2+3 失败写成引擎 bug；它本来就答不好中文算术。
- 不要把单次测量当成稳定基准；宣传数字建议标注“单次、默认配置、CPU/Vulkan”。

## 5. 下一轮建议

1. 更新 NVIDIA 驱动到 576.57+，重装 InferSSD 的 CUDA 包，补 GPU 路径数据。
2. 每个模型重复 3 次，取中位数与波动范围。
3. 补 Qwen2.5-14B（Ollama 与 InferSSD）和 Ollama 官方仓库模型（网络恢复后）。
4. 增加真实业务提示词（摘要、客服问答）与质量评分，而不只看速度。
5. 若要跨机器比较，先运行 `collect_meta.py`，确认驱动、后端和内存一致。

## 6. 扩展引擎：Colibri、Strata、Project Maya、Basalt

同一天在同一台机器、同一份 Qwen4-35B-A3B UD-Q4_K_M GGUF 上补测了四个新引擎，细节与硬件门槛见 `ENGINES.md`。

| 引擎 | 版本 | 状态 | 加载 s | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 工作集 GB | 2+3 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| Colibri（CPU） | v2.4.0 | 已测 | 3.55 | 9.522 | 6.81 | 3.91 | 2.85 | 5 |
| Colibri（Vulkan） | v2.4.0 | 已测 | 32.11 | 4.157 | **64.98** | 5.38 | 3.03 | 5 |
| InferSSD（基线） | 261222.730 | 旧数据 | 37.41 | **3.535** | 46.62 | **12.03** | 7.95 | 5 |
| Strata | v0.2.40 | 引擎装好，模型准备失败 | — | — | — | — | — | — |
| Project Maya | v1.2.35 | 不能运行：`nvidia-smi` 无响应 | — | — | — | — | — | — |
| Basalt | v0.11.0 | 不能运行：需要 Blackwell + CUDA 13 | — | — | — | — | — | — |

- **Colibri**：四个里唯一完整跑通的。CPU 路径加载快（3.6 s）、内存低（2.85 GB），但只给 4.1 GB RAM 预算、0 个专家缓存槽，专家串行读盘，预填充 6.81 tok/s；开 `COLI_VULKAN=1` 后 40/40 层放到 RTX 3060（约 2 GiB 显存），预填充升到 64.98 tok/s（比 InferSSD 的 46.62 快约 1.4 倍），但解码 5.38 tok/s，InferSSD 12.03 tok/s 快约 2.2 倍。
- **口径**：Colibri 的预填充/解码是客户端计时（`prompt_tokens / TTFT`、`(completion_tokens-1)/首末块间隔`），InferSSD 是服务端 timings，不是同一种计时器，只看量级。Colibri 默认开 thinking，基准请求带 `enable_thinking: false` 对齐。
- **Strata**：成功安装 Qwen4 专用引擎 0.1.89（windows-x86_64-cuda-cuda13，562 MB），但模型准备要求 `trunk40-UD-Q4_K_M.gguf` 视图或 Unsloth UD-Q4_K_XL 含 PLE 表的分片，不接受现有 UD-Q4_K_M 分片；其 CUDA 13 引擎还要求驱动 580+（本机 512.89）。
- **Project Maya / Basalt**：依赖 CUDA 与 NVIDIA 驱动，本机 NVML 失效、驱动 512.89（CUDA 11.6）低于两者要求的 CUDA 12.8 / CUDA 13；Basalt 另外只支持 Blackwell（sm_120），本机是 Ampere（sm_86）。
- **重要更正**：NVML 失败不等于 GPU 不可用——Vulkan 在 RTX 3060 上可用（Colibri 日志确认）。因此旧数据中 InferSSD 的 Vulkan 包应视为 GPU/Vulkan 路径，而 Colibri CPU 行是纯 CPU 路径。

补充宣传口径：

- “同一台 15.7 GiB 内存的 RTX 3060 笔记本上，Colibri 用 CPU 和 Vulkan 都跑完了 32.8 GiB 的 Qwen4-35B-A3B：Vulkan 预填充 65 tok/s，InferSSD 解码 12 tok/s 比它的 5.4 tok/s 快约 2.2 倍。”
- 不要写“Maya/Basalt/Strata 不支持 Qwen4”或“性能差”——它们只是在本机因驱动/硬件代际/文件布局没跑起来；换一台驱动正常的机器应复测。

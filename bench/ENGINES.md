# 扩展引擎：Basalt / Project Maya / Colibri / Strata

测试日期：2026-12-23。机器与 `baseline/machine.json` 相同：
Windows 11 / i7-12700H / 15.7 GiB 内存 / RTX 3060 Laptop 6 GB（驱动 512.89，CUDA 11.6）。
这台机器的 `nvidia-smi` 报 `Failed to initialize NVML`，**CUDA 不可用，但 Vulkan 可用**（Colibri 日志确认 40/40 层放到了 RTX 3060 上）。
四个引擎都是 2026 年 12 月从各自 GitHub Releases 下载的版本，SHA-256 与发布页一致（Colibri）。

## 1. 结论

| 引擎 | 版本 | 能否在本机运行 | 依据 |
| --- | --- | --- | --- |
| **Colibri** | v2.4.0 | **能**，CPU 与 Vulkan 两条路径都测了 | 见第 2 节，Qwen4-35B-A3B 同一份 GGUF |
| **Strata** | v0.2.40（Qwen4 引擎 0.1.89 cuda13） | 部分：引擎能装，模型准备失败 | 见第 3 节 |
| **Project Maya** | v1.2.35 | 不能 | `START-MAYA.bat --check`：`no NVIDIA GPU found (nvidia-smi did not answer)` |
| **Basalt** | v0.11.0 | 不能 | `basalt doctor`：驱动 CUDA 11.6 < CUDA 13；NVML 未加载；cuBLAS 13 缺失；且只支持 Blackwell (sm_120) |

结论：本机驱动过旧 + NVML 失效，把依赖 CUDA 的 Maya、Basalt、Strata 挡在门外；Colibri 走 CPU/Vulkan，是四个里唯一能完整跑完同一份 Qwen4-35B-A3B GGUF 的。

## 2. Colibri v2.4.0（已实测）

纯 C 的 MoE 推理引擎（`JustVugg/colibri`，Apache-2.0），按需从磁盘读取专家权重，支持 CPU、Vulkan、CUDA，可直接读 GGUF 原文件。

### 安装与运行（本机实际执行）

```powershell
# 1. 下载并解压 Windows 发行包（22 MB，纯 CPU/Vulkan）
#    https://github.com/JustVugg/colibri/releases/download/v2.4.0/colibri-v2.4.0-windows-x86_64.zip
#    sha256 7ca472458bb8770c10f3cc6aebda528a9af97e92fc5dcce2c547a831612a5bd0

# 2. 把已有的 Qwen4 GGUF（第一片）导入成 Colibri 模型目录，link 模式不复制文件
python coli import <...>/UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf --out <...>/qwen4-35b

# 3. 启动服务（CPU 默认；加 COLI_VULKAN=1 走 Vulkan）
python coli serve --model <...>/qwen4-35b --port 8090 --ctx 4096

# 4. 用本仓库基准脚本测量
$env:COLI_HOME  = "<...>/app"          # 解压后含 coli 启动器的目录
python run_all.py --engine colibri --only qwen4 --out runs/<机器名>/results.csv
$env:COLI_VULKAN = "1"                 # 再跑一轮 Vulkan
python run_all.py --engine colibri --only qwen4 --out runs/<机器名>/results-vulkan.csv
```

注意：

- Qwen4 在 Colibri 里默认先输出 `reasoning_content`（thinking），8 token 的长提示预算会被推理吃光、`content` 为空。
  基准请求统一带 `enable_thinking: false`，与 InferSSD / Ollama 的直接回答对齐（`--no-think` 命令行参数在本机未生效，请求级字段生效）。
- Colibri 服务端不返回 `timings`。它的吞吐在客户端算：`long_prefill_tok_s = prompt_tokens / TTFT`（TTFT 为流式首个 `content` 块），
  `code_decode_tok_s = (completion_tokens - 1) / (最后内容块 - 首个内容块)`，token 数取自 `stream_options.include_usage` 的 `usage`。
- `doctor` 在本机 RAM 预算只给 4.1 GB（0 个专家缓存槽/层），专家全部从 SSD 读，且退化为串行读取；这是 CPU 路径慢的主要原因。
- Vulkan 路径只看 GPU：40/40 层的 dense 链放显存（约 2 GiB），但路由专家仍在磁盘/RAM，所以预填充变快、解码仍受磁盘限制。

### 结果（Qwen4-35B-A3B UD-Q4_K_M，同一份 GGUF，`temperature=0`，`context=4096`）

| 引擎 | 加载 s | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 工作集 GB | 2+3 |
| --- | ---: | ---: | ---: | ---: | ---: | :---: |
| Colibri v2.4.0（CPU） | 3.55 | 9.522 | 6.81 | 3.91 | 2.85 | 5 |
| Colibri v2.4.0（Vulkan） | 32.11 | 4.157 | **64.98** | 5.38 | 3.03 | 5 |
| InferSSD（基线，Vulkan 包） | 37.41 | **3.535** | 46.62 | **12.03** | 7.95 | 5 |
| Ollama 0.40.22 | — | — | — | — | — | 无法导入分片 GGUF |

- 长提示 869 token；代码题最多 128 token，实际输出约 28 token（"```python def add…```"）。
- Colibri 加载更快（3.6 s CPU / 32 s Vulkan，InferSSD 37.4 s）、工作集更低（2.9–3.0 GB vs 7.95 GB）；
  Vulkan 下预填充比 InferSSD 快约 1.4 倍；解码 InferSSD 快约 2.2 倍（12.03 vs 5.38 tok/s）。
- 口径提醒：Colibri 为客户端计时，InferSSD 为服务端自报 timings；两者不是同一种计时器，比较只看量级。

## 3. Strata v0.2.40（引擎装上，模型准备失败）

`Niko1221/Strata`（MIT），支持 NVIDIA RTX 20–50 / AMD / Intel Arc / Apple Silicon，按显卡下载引擎包（Windows NVIDIA 有 cuda12 与 cuda13 两个包）。

本机实际执行：

```powershell
strata.cmd launch --model-path "<...>/unsloth--Qwen4-35B-A3B-GGUF/UD-Q4_K_M" --vision off --context 4096 --yes --no-tui --port 8091
```

过程与结果（`exit=5`）：

1. 识别出模型 `qwen4-35b-a3b UD-Q4_K_M`，提示 `may run slower`（不是它首选的量化/文件布局）。
2. 下载并安装 Qwen4 专用引擎 `0.1.89 windows-x86_64-cuda-cuda13`（562 MB），签名校验与 test-start 通过。
3. 模型准备阶段报错：`The installer cannot set up this graphics card yet…`
   - 缺少 `trunk40-UD-Q4_K_M.gguf`（它要自己生成的模型视图）；
   - 缺少 `Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf`（"it holds the PLE table"）——即它期望 Unsloth 的 **UD-Q4_K_XL** 分片，而不是我们基准用的 UD-Q4_K_M；
   - 建议改用已在本机准备好的 pack，或在有 NVIDIA/AMD 显卡的机器上安装。

另外，Strata 文档写明 CUDA 13 引擎要求 NVIDIA 驱动 580+，本机驱动 512.89 不满足；即便模型文件对得上，CUDA 路径也大概率起不来。
**没有拿到 Strata 的吞吐数据**，不参与横评排名。若在驱动正常的机器上补测，建议用 Strata 官方 Qwen4 pack（Compact/Balanced/Ultra）或 Unsloth UD-Q4_K_XL，并单独标注量化与基准不同。

## 4. Project Maya v1.2.35（未运行）

`mw00/project-maya`（MIT；Qwen4 引擎为 Project Maya Attribution License 1.0），每个模型一个专用引擎，面向大 MoE 的 GPU + RAM + NVMe 分层。

本机 `START-MAYA.bat --check` 输出：

```
[X]  no NVIDIA GPU found (nvidia-smi did not answer)
     install the NVIDIA driver (https://www.nvidia.com/drivers), restart, and run START-MAYA.bat again
Setup stopped.
```

它的要求（README / docs/WINDOWS.md）：NVIDIA 计算能力 7.0+（RTX 20 及以后，RTX 3060 本身在列）、CUDA 12.8/13 工具包、建议 32 GB 内存（本机 15.7 GiB）、Windows 需要 VS 2022 Build Tools。
本机卡在驱动与 `nvidia-smi`；驱动修复后，15.7 GiB 内存低于建议值，Qwen4-35B-A3B 仍可能可跑但未验证。

## 5. Basalt v0.11.0（未运行）

`jesdga95/basalt`（MIT），面向 **NVIDIA Blackwell（compute capability 12.0，RTX 50 系）** 的推理引擎，要求 R580+ 驱动与 CUDA 13。本机 RTX 3060 Laptop 是 Ampere（sm_86），硬件代际不符。

本机 `bin/basalt.exe doctor` 输出（节选）：

```
basalt doctor: error: the NVIDIA driver (CUDA 11.6) is older than Basalt needs (CUDA 13): install release 580 or newer
basalt doctor: error: the NVIDIA management library (NVML) did not load, so the GPUs cannot be listed
basalt doctor: error: cuBLAS 13 did not load (cublasLt64_13.dll is not beside the executable or in a PATH directory)
```

结论：需要 Blackwell 显卡 + R580 以上驱动；本机不满足，无法产生数据。

## 6. 宣传口径

可以写：

- “同一台 15.7 GiB 内存的 RTX 3060 笔记本上，四款新引擎里 Colibri 用 CPU 和 Vulkan 都跑完了 32.8 GiB 的 Qwen4-35B-A3B；Vulkan 下预填充 65 tok/s，但解码 5.4 tok/s，InferSSD 解码 12 tok/s 快约 2.2 倍。”
- “Colibri Vulkan 加载 32 s、工作集 3.0 GB，InferSSD 加载 37 s、工作集 7.95 GB；预填充 Colibri 略快，解码 InferSSD 更快。”
- “Maya、Basalt、Strata 未能在本机运行：驱动 512.89 不支持 CUDA 12/13，Basalt 还需要 Blackwell；Strata 的 Qwen4 准备流程不接受 UD-Q4_K_M 分片。”

不要写：

- 不要写“Colibri 比 InferSSD 慢 2 倍”当成全面结论——两者计时口径不同（客户端 vs 服务端），且 Colibri 在 15.7 GiB 内存下专家缓存为 0、只能串行读盘。
- 不要把 Maya/Basalt/Strata 写成“性能差”或“不支持 Qwen4”——它们是没有在这台机器上跑起来，属于环境不满足。
- 不要写“GPU 不可用”：NVML/CUDA 不可用，但 Vulkan 在 RTX 3060 上是可用的（Colibri 日志已确认）。

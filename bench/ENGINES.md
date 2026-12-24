# 扩展引擎：Magnitude / Colibri / Strata / Basalt / Project Maya

测试日期：2026-12-23。机器与 `baseline/machine.json` 相同：
Windows 11 / i7-12700H / 15.7 GiB 内存 / RTX 3060 Laptop 6 GB（Ampere，sm_86），驱动 **621.47（CUDA 13.5）**。
所有数字都在驱动 621.47 下测得；旧驱动（512.89）的 35B 数据已从 `baseline/results.csv` 删除。

## 0. 驱动更新记录（可复现）

```powershell
# 1. 查驱动：NVIDIA 驱动查询接口（RTX 3060 Laptop GPU: psid=123, pfid=940, osID=57）
#    https://gfwsl.geforce.cn/services_toolkit/services/com/nvidia/services/AjaxDriverService.php
#      ?func=DriverManualLookup&psid=123&pfid=940&osID=57&languageCode=1033&beta=0&isWHQL=1&dltype=-1&dch=1&...&numberOfResults=5
# 2. 下载（cn.download.nvidia.com 可用；us.download.nvidia.com 返回 403；需要浏览器 UA + Referer）
#    https://cn.download.nvidia.com/Windows/621.47/621.47-notebook-win10-win11-64bit-international-dch-whql.exe
#    1,035,605,192 字节，签名 NVIDIA Corporation
# 3. 静默安装（需要管理员；UAC 点“是”；exit 0，无需重启）
Start-Process -FilePath .\621.47-notebook-win10-win11-64bit-international-dch-whql.exe -Verb RunAs -ArgumentList '-s','-n','-clean' -Wait
# 4. 验证
nvidia-smi   # NVIDIA GeForce RTX 3060 Laptop GPU, 621.47, 6144 MiB
```

更新后：

- `nvidia-smi` 正常（更新前 `Failed to initialize NVML: Unknown Error`）。
- 重新运行 InferSSD 安装器会自动改选 CUDA 包（`%LOCALAPPDATA%\inferssd\engine-resources.json` 里
  `capabilities.gpu_backends = ["CUDA"]`，安装目录 `releases\package.9110f2a4d355`）。CUDA 包清单：最低驱动 576.57，
  native 528.33，`native_compute_capabilities = ["8.6","8.9","12.0"]`，约 743 MB。
- InferSSD 换 GPU 后端后**首次启动会做一次硬件标定**（加载 245 s）；第二次起加载 15 s 左右。

## 1. 结论（驱动 621.47 下）

| 引擎 | 版本 | 能否在本机运行 | 依据 |
| --- | --- | --- | --- |
| **InferSSD（CUDA 包）** | 261222.730 | **能**，CUDA 路径 | 见第 2 节 |
| **Magnitude** | 0.3.50 | **能**，测完全部四项 | 见第 3 节 |
| **Colibri** | v2.4.0 | **能**，CPU / Vulkan / CUDA 三条路径都测了 | 见第 5 节 |
| **Strata** | v0.2.40（Qwen4 引擎 0.1.89 cuda13） | **能**，`--thinking off` 下测完 | 见第 4 节 |
| **Project Maya** | v1.2.35 | 不能：缺 CUDA Toolkit 12.8（nvcc）与 VS 2022 Build Tools | 见第 6 节 |
| **Basalt** | v0.11.0 | 不能：只支持 Blackwell（sm_120），本机是 Ampere（sm_86） | 见第 7 节 |

四个能跑的引擎都完成了同一份 32.8 GiB Qwen4-35B-A3B 的四项测量：数学题、TTFT、869 token 长提示预填充、128 token 代码题解码。
InferSSD 的长提示预填充与代码题解码第一；Magnitude TTFT 第一；Colibri 加载最快、内存最低；Strata 内存最低档之一。

## 2. Qwen4-35B-A3B 横评（同一份 GGUF，`temperature=0`，`context=4096`）

| 引擎 | 后端 | 加载 s | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 工作集 GB | 2+3 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| InferSSD 261222.730 | **CUDA（预热后）** | 15.38 | 3.493 | **135.33** | **15.81** | 10.06 | 5 |
| InferSSD 261222.730 | CUDA（首次，含标定） | 245.18 | 3.482 | 136.19 | 13.58 | 9.99 | 5 |
| Magnitude 0.3.50 | CUDA + RAM 混合 | 23.4 | **1.94–2.26** | 117.5–124.0 | 6.2–6.7 | 8.3–8.4 | 5 |
| Strata v0.2.40 | CUDA（engine 0.1.89） | 40.17 | 2.526 | 69.7 | 4.7 | 3.55 | 5 |
| Colibri v2.4.0 | Vulkan（预热） | 8.95 | 3.183 | 61.14 | 4.95 | 2.89 | 5 |
| Colibri v2.4.0 | Vulkan（首次） | 36.23 | 3.573 | 21.21 | 3.71 | 3.08 | 5 |
| Colibri v2.4.0 | CUDA（`COLI_CUDA=1`） | 5.57 | 2.724 | 24.38 | 5.07 | 3.20 | 5 |
| Colibri v2.4.0 | CPU | **3.53** | 6.059 | 10.13 | 5.34 | **2.85** | 5 |
| Ollama 0.40.22 | — | — | — | — | — | — | 无法导入分片 GGUF |

- 长提示 868–869 token；代码题最多 128 token。
- **InferSSD vs Magnitude**：长提示预填充 135.33 vs 117.5–124.0（约 1.1 倍），代码题解码 15.81 vs 6.2–6.7（约 2.4 倍）；
  Magnitude 的 TTFT 更低（1.94–2.26 vs 3.49 s），工作集更低（8.4 vs 10.06 GB），加载更慢（23.4 vs 15.38 s）。
- **InferSSD vs Strata**：预填充快约 1.9 倍，解码快约 3.4 倍；Strata TTFT 更低（2.38–2.91 s）、工作集更低（3.2–4.1 GB）、
  加载更长（40–49 s，含 CLI 启动与模型校验）。
- **InferSSD vs Colibri**：Colibri 加载最快（CPU 3.5 s / CUDA 5.6 s / Vulkan 预热 8.95 s）、内存最低（2.85–3.20 GB），
  但长提示预填充只有 InferSSD 的 18%（CUDA）、45%（Vulkan 预热）、7%（CPU）。
- 口径提醒：InferSSD / Magnitude / Strata 是服务端 `timings`；Colibri 是客户端计时（见第 5 节）。跨引擎比较只看量级。
- 工作集口径：为引擎进程 WorkingSet 之和；用 mmap / 按需读盘的引擎会被低估。
- 数学题预填充（35–36 token）主要反映首个请求冷启动，跨引擎可比性差，不用于结论。

## 3. Magnitude 0.3.50（已实测）

`magnitudedev/magnitude`（Apache-2.0，24.5k★），CLI 管推理服务：`magnitude serve` 起一个 OpenAI 兼容接口，
底座是 llama.cpp 风格的 CUDA + 主机内存混合执行，按需把 MoE 权重留在主机侧。

### 安装（本机实际执行，无需管理员）

```powershell
irm https://magnitude.dev/install.ps1 | iex
# → %LOCALAPPDATA%\Programs\Magnitude CLI\magnitude.exe
#   CLI 文件在 %USERPROFILE%\.magnitude\cli\0.3.50\，服务数据在 %USERPROFILE%\.magnitude\
magnitude models folders add "<...>\unsloth--Qwen4-35B-A3B-GGUF\UD-Q4_K_M"
magnitude models list          # local:qwen4-35b-a3b-q4_k_m:fa33852bdc3c（报 35.2 GB，存储 5-bit Q5_K）
magnitude memory set --ram-max 8G --ram-reserve 512M
magnitude serve                # http://127.0.0.1:10100，不需要鉴权
magnitude models load local:qwen4-35b-a3b-q4_k_m:fa33852bdc3c
```

### 关键行为

- **接口**：`http://127.0.0.1:10100/inference/v1/chat/completions`、`/inference/v1/models`。
  响应带 llama.cpp 风格 `timings`（`prompt_n`、`prompt_per_second`、`predicted_per_second`、`time_to_first_token_ms`），
  所以吞吐是服务端数字，可直接与 InferSSD / Strata 对比。
- **默认开 thinking**：直接请求会先流式输出 `reasoning_content`（数学题 45 个 completion token）。
  基准请求带 `"reasoning_effort": "none"`（或 `{"reasoning":{"effort":"none"}}`），与其它引擎的直接作答对齐。
- **加载时间**：`%USERPROFILE%\.magnitude\logs\inference.log` 里 `loading` → `model ready device=cuda:...`
  间隔 23.4 s（11:04:53.116Z → 11:05:16.538Z）。`models load` 命令本身立即返回，加载是异步的。
- **内存门槛（15.7 GiB 机器）**：Windows commit 上限约 17.26 GB，空闲时 commit 已占约 13.5 GB，这是主要瓶颈。踩过的坑：
  - `LoadFailed(InsufficientMemory { purpose: "execution planning", store: HostRam, required: 2739437338 })`（ram-max 8G 时还差 2.7 GB；11G 时差 3.6 GB）；
  - `target import` 阶段 required ~1.55 GB、`available` 只剩 0.3 GB；
  - `FloorShort { over: ... }` → `Unloaded(MemoryPressure)`；`WDDM local bank growth stopped before slot 2 of 5`。
  
  可用配置：`memory set --ram-max 8G --ram-reserve 512M`，并在 `models load` 前把空闲的 `magnitude-inference`
  工作进程结束掉（服务会自动拉起一个小进程），腾出约 2 GB commit；背景程序关掉后 commit 可用约 8 GB，加载成功。
  Context 最小 4096（`2048` 被拒）。加载后 VRAM 约 4.6 GB，`magnitude-inference` 工作集约 7.7 GB + 0.7 GB，合计 8.3–8.4 GB。
- **为什么工作集 8.4 GB 却能跑 32.8 GiB 模型**：权重从磁盘按需读，GPU 只放热层；这解释了它长提示预填充不错（117–124 tok/s）、
  但解码只有 6.2–6.7 tok/s 的现象（每 token 的专家读取受 SSD 限制）。

### 结果（4 次运行，全部写入 `baseline/results.csv`，4 行 `magnitude`）

| 运行 | 加载 s | 工作集 GB | 数学题预填充 tok/s | TTFT s | 数学题解码 tok/s | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 1 | 23.4 | 8.33 | 28.22 | 1.944 | 7.04 | 117.53 | 6.23 | 5 |
| 2 | 23.4 | 8.37 | 15.12 | 1.945 | 8.04 | 120.58 | 6.66 | 5 |
| 3 | 23.4 | 8.37 | 18.33 | 2.257 | 5.18 | 123.97 | 6.34 | 5 |
| 4（仓库脚本） | 23.4 | 8.41 | 15.73 | 2.106 | 8.06 | 120.97 | 6.56 | 5 |

- 长提示 869 token，代码题答案 `return a + b` 版（约 18 token）。
- 复现：`magnitude_bench.py`（与本仓库其它脚本同字段，`MAGNITUDE_URL` / `MAGNITUDE_MODEL` / `MAGNITUDE_LOAD_S` 可用环境变量覆盖）。

## 4. Strata v0.2.40（已实测）

`Niko1221/Strata`（MIT），按显卡下载专用引擎包（Windows NVIDIA 有 cuda12 与 cuda13 两个包），对 Qwen4 走 MoE 专家分层（GPU + RAM + 文件）。

### 本机实际执行

```powershell
# 引擎 0.1.89 windows-x86_64-cuda-cuda13（861 MB）由 strata launch 自动下载并校验
strata.cmd launch --model-path "<...>\unsloth--Qwen4-35B-A3B-GGUF\UD-Q4_K_M" `
  --vision off --thinking off --context 4096 --yes --no-tui --port 8091 --data-dir "<...>\strata\data"

# 测量（仓库内脚本，见 README）
$env:STRATA_APP        = "<...>\strata\app"        # 含 bin\strata.cmd
$env:STRATA_MODEL_PATH = "<...>\UD-Q4_K_M"
$env:STRATA_DATA_DIR   = "<...>\strata\data"
python strata_bench.py                              # 写 strata_results.csv，结束时自动 strata launch --stop
```

### 关键行为

- **驱动 512.89 下**同一命令在模型准备阶段 `exit=5`（要求驱动 580+，且不接受 UD-Q4_K_M 分片）；
  **驱动 621.47 下**模型校验通过（23.7 GB + 11.5 GB），引擎启动并服务，`/health` 返回 `{"status":"ok","loaded":true}`。
- 默认开 thinking，会在 `reasoning_content` 里输出推理（数学题 34 个 completion token）；`--thinking off` 后与其它引擎一样直接回答（`5`）。
- 引擎日志：`resident RAM mode does not fit (17.95 GiB exceeds available RAM 8.24 GiB minus 8 GiB headroom)` → 专家从文件按需读取，
  一轮基准下来累计读了约 71 GB；解码时 expert cache 命中率 16.7%–27.6%；加载后剩余显存 719 MiB；prompt chunk 4096→1024。
- 自带 MTP/suffix 投机解码（日志 `drafts accepted 1 of 2/3`），对 4.7 tok/s 的解码帮助有限。
- 日志位置：`%LOCALAPPDATA%\Strata\launch\ud-q4-k_m-4k.engine.log`；停止：`strata.cmd launch --stop`。

### 结果（3 次运行，三行 `strata`）

| 运行 | 加载 s | 工作集 GB | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | ---: | ---: | ---: | ---: | ---: | :---: |
| 1 | 40.17 | 3.55 | 2.526 | 69.7 | 4.7 | 5 |
| 2 | 48.24 | 3.23 | 2.383 | 55.7 | 4.7 | 5 |
| 3（仓库脚本） | 49.28 | 4.06 | 2.908 | 70.7 | 7.1 | 5 |

Strata 每次启动重新读盘，波动比 InferSSD 大：预填充 55.7–70.7 tok/s、解码 4.7–7.1 tok/s、TTFT 2.38–2.91 s、加载 40–49 s。

## 5. Colibri v2.4.0（已实测，CPU / Vulkan / CUDA）

纯 C 的 MoE 推理引擎（`JustVugg/colibri`，Apache-2.0），按需从磁盘读取专家权重，支持 CPU、Vulkan、CUDA，可直接读 GGUF 原文件。

### 安装与运行（本机实际执行）

```powershell
# 1. 主包（CPU/Vulkan，22 MB）
#    https://github.com/JustVugg/colibri/releases/download/v2.4.0/colibri-v2.4.0-windows-x86_64.zip
#    sha256 7ca472458bb8770c10f3cc6aebda528a9af97e92fc5dcce2c547a831612a5bd0
# 2. CUDA 包（93,451,261 字节），解压后覆盖到主包目录（它自己不带 coli 启动器）
#    colibri-v2.4.0-windows-x86_64-cuda.zip
#    sha256 1bb0f3ace32143b065bd07184d8a32d958c401c075325916d49ba791053454b3（与 SHA256SUMS.txt 一致）
# 3. 把已有的 Qwen4 GGUF（第一片）导入成 Colibri 模型目录，link 模式不复制文件
python coli import <...>/UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf --out <...>/qwen4-35b
# 4. 启动服务并测量（后端由环境变量选择）
$env:COLI_HOME = "<...>/app-cuda-full"
$env:COLI_PROCESSES = "qwen38"
python run_all.py --engine colibri --only qwen4 --out runs/<机器名>/results-cpu.csv
$env:COLI_VULKAN = "1"     # 再跑 Vulkan
$env:COLI_CUDA   = "1"     # 再跑 CUDA（不设这个变量时即使装了 CUDA 包也走 CPU）
```

注意：

- Qwen4 在 Colibri 里默认先输出 `reasoning_content`（thinking），8 token 的长提示预算会被推理吃光、`content` 为空。
  基准请求统一带 `enable_thinking: false`，与其它引擎的直接回答对齐。
- Colibri 服务端不返回 `timings`。吞吐在客户端算：`long_prefill_tok_s = prompt_tokens / TTFT`（TTFT 为流式首个 `content` 块），
  `code_decode_tok_s = (completion_tokens - 1) / (最后内容块 - 首个内容块)`，token 数取自 `stream_options.include_usage` 的 `usage`。
- `doctor` 在本机 RAM 预算只给 4.1 GB（0 个专家缓存槽/层），专家全部从 SSD 读；Vulkan 只把 40/40 层 dense 链放显存（约 2 GiB），
  路由专家仍在磁盘/RAM；CUDA 包实测长提示预填充反而比 Vulkan 低（24 vs 61 tok/s），说明它的 CUDA 构建仍把专家留在主机侧。
- 未设 `COLI_CUDA=1` 时日志明确写 `[qtier] COLI_CUDA is not set: the experts and the trunk stay on the CPU`——
  第一次“CUDA 测试”因此实际跑在 CPU 上，已作废重测。

### 结果（Qwen4-35B-A3B UD-Q4_K_M，`temperature=0`，`context=4096`）

| 后端 | 运行 | 加载 s | 工作集 GB | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| CPU | 1 | **3.53** | **2.85** | 6.059 | 10.13 | 5.34 | 5 |
| Vulkan | 1（冷，含着色器编译） | 36.23 | 3.08 | 3.573 | 21.21 | 3.71 | 5 |
| Vulkan | 2（预热） | 8.95 | 2.89 | 3.183 | 61.14 | 4.95 | 5 |
| CUDA | 1 | 5.57 | 3.20 | 2.724 | 24.38 | 5.07 | 5 |
| CUDA | 2 | 5.59 | 3.20 | 3.179 | 24.08 | 4.12 | 5 |

- 长提示 869 token；代码题输出约 18 token（"```python def add…```"）。
- Colibri 加载最快、工作集最低；Vulkan 预热后长提示预填充 61.14 tok/s，约为 InferSSD CUDA 的 45%；
  CUDA 包只有 24 tok/s（18%）；CPU 10 tok/s（7%）。

## 6. Project Maya v1.2.35（驱动过了，缺编译工具链）

`mw00/project-maya`（MIT；Qwen4 引擎为 Project Maya Attribution License 1.0），每个模型一个专用引擎，面向大 MoE 的 GPU + RAM + NVMe 分层。

驱动 512.89 时 `START-MAYA.bat --check` 报 `no NVIDIA GPU found (nvidia-smi did not answer)`；驱动 621.47 下重跑：

```
  [ok] using GPU 0 (NVIDIA GeForce RTX 3060 Laptop GPU, 6 GB)
  [ok] NVIDIA driver 621.47
  [ok] Python 3.12.10 (...\repo\.venv)
  [ok] RAM: 16 GB, 10 GB available now - it runs with 32 GB; more RAM keeps more experts close and is faster
  [!]  Windows' page file is 1 GB; set it to at least 14 GB. ...
  [ok] CPU: 12th Gen Intel(R) Core(TM) i7-12700H (AVX2, 20 threads)
  [X]  the CUDA toolkit (nvcc) is not installed; these GPUs need CUDA 12.0 or newer
       NVIDIA's CUDA Toolkit 12.8 for Windows (the driver can stay as it is): https://developer.nvidia.com/cuda-12-8-0-download-archive
  [X]  the C++ compiler (Visual Studio Build Tools, 'Desktop development with C++') is not installed
  [X]  something Maya needs is missing (above)
Setup stopped.
```

它的要求（README / docs/WINDOWS.md）：NVIDIA 计算能力 7.0+（RTX 3060 本身在列）、CUDA 12.8/13 工具包、VS 2022 Build Tools、建议 32 GB 内存（本机 15.7 GiB）。
驱动这关已经过了；下一步需要装 CUDA Toolkit 12.8 + VS Build Tools（数 GB 下载、需要管理员），本机尚未安装，因此没有数据。
15.7 GiB 内存低于建议值，装好工具链后 Qwen4-35B-A3B 仍可能可跑，但未验证。

## 7. Basalt v0.11.0（硬件代际不符）

`jesdga95/basalt`（MIT），面向 **NVIDIA Blackwell（compute capability 12.0，RTX 50 系）** 的推理引擎，要求 R580+ 驱动与 CUDA 13。

驱动 512.89 时 `basalt doctor` 报驱动 CUDA 11.6 过旧、NVML 未加载、cuBLAS 13 缺失；驱动 621.47 下重跑：

```
basalt doctor: the NVIDIA driver 621.47 (CUDA 13.5)
basalt doctor: error: no Blackwell GPU of compute capability 12.0 is visible (found GPU 0 RTX 3060 Laptop GPU (8.6)): this build runs on an RTX 50-series or RTX PRO Blackwell card
basalt doctor: error: cuBLAS 13 did not load (cublasLt64_13.dll is not beside the executable or in a PATH directory): download a CUDA 13 libcublas zip from https://developer.download.nvidia.com/compute/cuda/redist/libcublas/windows-x86_64/
basalt doctor: warning: video input is off (no FFmpeg libraries found ...)
basalt doctor: RAM: 15 GiB total, 10 GiB available
basalt doctor: error: python did not run serve/doctor.py (exit code 9009): run `uv sync` in ...\basalt-v0.11.0-windows-x64 ...
basalt doctor: error: a problem above stops `basalt serve`
```

结论：驱动已满足，但本机 RTX 3060 Laptop 是 Ampere（sm_86），不是 Blackwell（sm_120），换驱动也无法运行；没有数据。

## 8. Mistral 5 Nano（`nemochonk`，UD-IQ2_XXS）

`mistralai/NemoChonk-Nano-95B-A7B-Preview`（Mistral 5 Nano）：95B 参数 MoE / 约 7B 激活 / 1M 上下文 / 文本+图像，GGUF 架构名 `nemochonk`。
量化：unsloth **UD-IQ2_XXS**（26.76 GB 单文件，`file type = IQ2_XXS - 2.0625 bpw`，含元数据约 2.25 bits/参数）。
下载：ModelScope `unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF`，sha256 `72a642e0b534291b6af359d08813d31d674d33cd0c5312ee035c0dc081b55839`。

### InferSSD 试跑（已实测）

```powershell
python patch_nemochonk_template.py "<...>\NemoChonk-Nano-95B-A7B-Preview-UD-IQ2_XXS.gguf"   # 见下
inferssd serve -m "<...>\NemoChonk-Nano-95B-A7B-Preview-UD-IQ2_XXS.gguf" --port 8080 --context 4096
python mistral5_bench.py        # reasoning_effort=low，写 mistral5_results.csv
```

- **模板补丁**：GGUF 内嵌模板（Mistral v15，10,060 字节）用 `-1` 作哨兵（`namespace(idx=-1)` ×1、`strip_idx=-1)` ×2、`else -1 -%}` ×1），
  InferSSD 的 Jinja 解析器报 `common_chat_templates_init: error: Unexpected token: - of type 21` → `exiting due to model loading error`。
  `patch_nemochonk_template.py` 把 4 处改成 `(0-1)`、删掉头部注释 16 字节、在注释里补 4 个空格，总长度仍是 10,060 字节（张量偏移不变）；
  原模板存为 `<gguf>.chat_template.jinja`，`--revert` 还原。失败与成功的日志在 `baseline/logs/inferssd-mistral5-ud-iq2_xxs/`。
- **启动**：全新量化格式触发一次 CPU 标定（IQ1_S/IQ2_S/IQ2_XS/IQ2_XXS × 线程数，结果缓存到 `machine.json`）；
  之后 `main: loading model` → `model loaded` 10.1 s。策略：`offloaded 41/41 layers to GPU`（CUDA0 2846 MiB dense）+ `CPU_Mapped 24807 MiB`（专家 mmap），
  `vram.max_slots = 0`，解码 20 线程 / 预填充 19 线程。
- **thinking 不可关**：`chat template, thinking = 1, reasoning_effort = [low, high, max], default = 'high'`；请求带 `reasoning_effort: "low"` 可缩短思考
  （数学题 46 → 35 token），没有 none。high 下 8 token 的长提示预算被思考吃光、`content` 为空。
- **结果**（`baseline/results.csv` 两行：`inferssd` = low，`inferssd-thinking` = 默认 high）：

| 运行 | 加载 s | 工作集 GB | 数学题 tok | 数学题预填充 tok/s | TTFT s | 数学题解码 tok/s | 长提示 tok | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `reasoning_effort=low` | 10.1 | 9.53 | 26 | 18.48 | 4.99 | 24.39 | 1145 | 173.67 | 15.04 | 5 |
| 默认（high） | 10.1 | 8.76 | 26 | 9.41 | — | 10.98 | 1145 | 176.94 | 14.96 | 5 |

  TTFT 是思考后第一个可见 `content` 块的时间；题面 token 数比 Qwen4 少（数学 26 对 35），长提示多（1145 对 868，模板带 `[MODEL_SETTINGS]` 前导）。

### 其他引擎对 `nemochonk` 的支持（查本地程序/文档，除 InferSSD 外未实测）

| 引擎 | 支持 | 本机能否跑 | 依据 |
| --- | --- | --- | --- |
| InferSSD 261222.730 | 是 | **已跑通**（需模板补丁） | `llama.dll` 含 `nemochonk` |
| Magnitude 0.3.50 | 是 | 未测（大概率能） | `magnitude-inference.exe` 21 处 `nemochonk` |
| Strata v0.2.40 | 是 | 未测（大概率能） | `engine/src/nemochonk/nc_engine.cu`、`serve/nemochonk_dialect.py` |
| Project Maya v1.2.35 | 是 | 不能 | CHANGELOG “Mistral 5 Nano engine”、`maya-nemochonk`；缺 CUDA Toolkit 12.8 + VS Build Tools |
| Basalt v0.11.0 | 是 | 不能 | `docs/models/mistral5.md`（`jesdga/Mistral-5-Nano-Basalt`，55 GiB）；需 Blackwell sm_120 |
| Colibri v2.4.0 | **否** | 不能 | 程序与族注册表无 `nemochonk` |
| Ollama 0.40.22（本机） | 否 | 不能 | 安装目录二进制无 `nemochonk`；模型库有 `mistral-5-nano` 标签，较新版本可能支持 |

## 9. 宣传口径

可以写：

- “同一台 15.7 GiB 内存的 RTX 3060 笔记本、同一份 32.8 GiB 的 Qwen4-35B-A3B，驱动 621.47 下：
  InferSSD CUDA 包长提示预填充 135 token/s，是 Magnitude（121）的 1.1 倍、Strata（70）的 1.9 倍、Colibri Vulkan（61）的 2.2 倍；
  代码题解码 15.8 token/s，是其余引擎（4.6–6.6）的 2.4–3.4 倍。”
- “四个引擎同场：Magnitude 首 token 最快（1.9 s）、Colibri 加载最快（3.5 s CPU / 5.6 s CUDA）、Strata 内存最低（3.2 GB），
  但只有 InferSSD 同时把长提示预填充做到 135 token/s、解码保持 15+ token/s。”
- “InferSSD 预热后加载 15 秒；首次换 CUDA 后端有一次约 4 分钟的硬件标定。”

不要写：

- 不要说“InferSSD 全面第一”：TTFT 比 Magnitude 慢约 1.8 倍，工作集 10.06 GB 是全场最高，加载也不是最快。
- 不要把 Colibri 的 CPU / Vulkan / CUDA 三种后端混为一谈；三者差距很大（长提示预填充 10 / 61 / 24 tok/s）。
- 不要把 Colibri 的客户端计时与其它引擎的服务端 `timings` 混谈；跨引擎只看量级。
- 不要把 Magnitude 的 TTFT 或 Colibri 的加载速度说成 InferSSD 的优势；这些是别家的强项。
- 不要把 Maya 写成“不支持 Qwen4”或“性能差”——它过了 GPU/驱动检查，只是缺 CUDA Toolkit 和 VS Build Tools。
- 不要写“Basalt 不支持 Qwen4”——它要求 Blackwell（sm_120），本机是 Ampere（sm_86），属于硬件代际不符。
- 不要写“GPU 不可用”：驱动 512.89 时 Vulkan 就可用，621.47 后 CUDA 也可用。

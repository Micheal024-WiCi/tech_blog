# 扩展引擎：Basalt / Project Maya / Colibri / Strata

测试日期：2026-12-23。机器与 `baseline/machine.json` 相同：
Windows 11 / i7-12700H / 15.7 GiB 内存 / RTX 3060 Laptop 6 GB（Ampere，sm_86）。

> **驱动更新后的复测**：首轮测试时驱动是 512.89（CUDA 11.6），`nvidia-smi` 报 `Failed to initialize NVML`，
> 当时只有 Colibri（CPU/Vulkan）能跑。随后把驱动升级到 **NVIDIA 621.47（32.0.16.2147，CUDA 13.5）** 并重装
> InferSSD 的 CUDA 包，复测结果：**InferSSD CUDA 包可用，Strata 可用**；Maya 过了 GPU/驱动检查但缺 CUDA Toolkit
> 与 VS Build Tools；Basalt 仍因只支持 Blackwell（sm_120）而拒绝运行。下文数字均为驱动 621.47 下测得，
> 标注“旧数据”的行是驱动 512.89 下用 Vulkan 包测的。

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
- InferSSD 换 GPU 后端后**首次启动会做一次硬件标定**（加载 245 s）；第二次起加载 15 s 左右。下表用第二次（已预热）的数据。

## 1. 结论（驱动 621.47 下）

| 引擎 | 版本 | 能否在本机运行 | 依据 |
| --- | --- | --- | --- |
| **InferSSD（CUDA 包）** | 261222.730 | **能**，CUDA 路径 | 见第 2 节 |
| **Strata** | v0.2.40（Qwen4 引擎 0.1.89 cuda13） | **能**，`--thinking off` 下完整测完 | 见第 3 节 |
| **Colibri** | v2.4.0 | **能**，CPU 与 Vulkan 两条路径（旧数据，驱动更新前测得） | 见第 4 节 |
| **Project Maya** | v1.2.35 | 不能：缺 CUDA Toolkit 12.8（nvcc）与 VS 2022 Build Tools | 见第 5 节 |
| **Basalt** | v0.11.0 | 不能：只支持 Blackwell（sm_120），本机是 Ampere（sm_86） | 见第 6 节 |

驱动更新把“CUDA 不可用”这一层障碍去掉了：InferSSD 从 Vulkan 包换成 CUDA 包，Strata 从模型准备失败变成可用；
Maya 的前置检查过了 GPU 和驱动，卡在编译工具链；Basalt 是硬件代际门槛，换驱动解决不了。

## 2. Qwen4-35B-A3B 横评（同一份 GGUF，`temperature=0`，`context=4096`）

| 引擎 | 驱动 | 后端 | 加载 s | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 工作集 GB | 2+3 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| InferSSD 261222.730 | 621.47 | **CUDA** | 15.38 | 3.493 | **135.33** | **15.81** | 10.06 | 5 |
| InferSSD 261222.730（旧数据） | 512.89 | Vulkan 包 | 37.41 | 3.535 | 46.62 | 12.03 | 7.95 | 5 |
| Strata v0.2.40（引擎 0.1.89 cuda13） | 621.47 | CUDA | 40.17 | **2.526** | 69.7 | 4.7 | 3.55 | 5 |
| Colibri v2.4.0（旧数据） | 512.89 | Vulkan | 32.11 | 4.157 | 64.98 | 5.38 | 3.03 | 5 |
| Colibri v2.4.0（旧数据） | 512.89 | CPU | **3.55** | 9.522 | 6.81 | 3.91 | 2.85 | 5 |
| Ollama 0.40.22 | — | — | — | — | — | — | — | 无法导入分片 GGUF |

- 长提示 868–869 token；代码题最多 128 token。
- **InferSSD CUDA vs 旧 Vulkan 包**：长提示预填充 135.33 vs 46.62 tok/s（约 2.9 倍），代码题解码 15.81 vs 12.03 tok/s（约 1.3 倍），
  TTFT 3.493 vs 3.535 s（几乎不变），加载 15.38 vs 37.41 s（更快），工作集 10.06 vs 7.95 GB（CUDA 包把更多权重放进显存）。
  首次 CUDA 启动带标定：加载 245.18 s、工作集 9.99 GB、TTFT 3.482 s、长提示预填充 136.19 tok/s、解码 13.58 tok/s。
- **InferSSD CUDA vs Strata**：两者都是 CUDA、服务端 timings。InferSSD 预填充快约 1.9 倍（135.33 vs 69.7），解码快约 3.4 倍（15.81 vs 4.7）；
  Strata TTFT 更低（2.526 vs 3.493 s）、工作集更低（3.55 vs 10.06 GB）、加载时间更长（40.17 vs 15.38 s，含 CLI 启动与模型校验）。
- **Strata 三次运行**（三次都写进了 `baseline/results.csv`，三行 `strata`）：
  第 1 次 加载 40.17 s / 3.55 GB / TTFT 2.526 s / 预填充 69.7 / 解码 4.7；第 2 次 48.24 s / 3.23 GB / 2.383 s / 55.7 / 4.7；
  第 3 次（用仓库内 `strata_bench.py` 测）49.28 s / 4.06 GB / 2.908 s / 70.7 / 7.1（数学题解码 4.6）。
  Strata 每次启动重新读盘，波动比 InferSSD 大：预填充 55.7–70.7 tok/s、解码 4.7–7.1 tok/s、TTFT 2.38–2.91 s、加载 40–49 s。
- 口径提醒：Strata 与 InferSSD 是服务端 `timings`；Colibri 是客户端计时（见第 4 节）。跨引擎比较只看量级。
- 工作集口径：InferSSD / Strata 为引擎进程 WorkingSet；Strata 的专家权重是 mmap 按需读盘，WorkingSet 会低估真实占用。

## 3. Strata v0.2.40（已实测）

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

- **驱动更新前**（512.89）同一命令在模型准备阶段 `exit=5`（要求驱动 580+，且不接受 UD-Q4_K_M 分片）；
  **驱动 621.47 下**模型校验通过（23.7 GB + 11.5 GB），引擎启动并服务，`/health` 返回 `{"status":"ok","loaded":true}`。
- 默认开 thinking，会在 `reasoning_content` 里输出推理（数学题 34 个 completion token）；`--thinking off` 后与其它引擎一样直接回答（`5`）。
- 引擎日志：`resident RAM mode does not fit (17.95 GiB exceeds available RAM 8.24 GiB minus 8 GiB headroom)` → 专家从文件按需读取，
  一轮基准下来累计读了约 71 GB；解码时 expert cache 命中率 16.7%–27.6%；加载后剩余显存 719 MiB；prompt chunk 4096→1024。
- 自带 MTP/suffix 投机解码（日志 `drafts accepted 1 of 2/3`），对 4.7 tok/s 的解码帮助有限。
- 日志位置：`%LOCALAPPDATA%\Strata\launch\ud-q4_k_m-4k.engine.log`；停止：`strata.cmd launch --stop`。

## 4. Colibri v2.4.0（已实测，旧数据）

纯 C 的 MoE 推理引擎（`JustVugg/colibri`，Apache-2.0），按需从磁盘读取专家权重，支持 CPU、Vulkan、CUDA，可直接读 GGUF 原文件。
以下为驱动 512.89 下测得，驱动更新后未重测（官方另有 `colibri-v2.4.0-windows-x86_64-cuda.zip`，89 MB，未测）。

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
| Colibri v2.4.0（Vulkan） | 32.11 | 4.157 | 64.98 | 5.38 | 3.03 | 5 |

- 长提示 869 token；代码题最多 128 token，实际输出约 28 token（"```python def add…```"）。
- 驱动更新前：Colibri Vulkan 预填充比当时的 InferSSD Vulkan 包快约 1.4 倍（64.98 vs 46.62）；
  驱动更新后 InferSSD CUDA 包预填充 135.33 tok/s，反超 Colibri Vulkan 约 2.1 倍，解码 15.81 vs 5.38 tok/s 快约 2.9 倍。
- Colibri 加载更快（3.6 s CPU / 32 s Vulkan，InferSSD CUDA 15.4 s、Strata 40 s）、工作集最低（2.9–3.0 GB）。

## 5. Project Maya v1.2.35（驱动过了，缺编译工具链）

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

## 6. Basalt v0.11.0（硬件代际不符）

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

## 7. 宣传口径

可以写：

- “同一台 15.7 GiB 内存的 RTX 3060 笔记本，驱动升级到 621.47 后，InferSSD 的 CUDA 包把 Qwen4-35B-A3B 的长提示预填充从 Vulkan 包的 46.6 tok/s 提到 135.3 tok/s（约 2.9 倍），解码从 12.0 提到 15.8 tok/s；首次启动有一次约 4 分钟的硬件标定，之后加载 15 s。”
- “四个新引擎里，Colibri（CPU/Vulkan）和 Strata（CUDA）都跑完了 32.8 GiB 的 Qwen4-35B-A3B：Strata TTFT 2.53 s 最低、工作集 3.6 GB，但解码 4.7 tok/s；InferSSD CUDA 解码 15.8 tok/s，约为 Strata 的 3.4 倍、Colibri Vulkan 的 2.9 倍。”
- “Colibri Vulkan 预填充 65.0 tok/s、Strata 69.7 tok/s，都低于 InferSSD CUDA 的 135.3 tok/s；三者都在这块 6 GB 显存的卡上靠按需读盘跑 35B MoE。”

不要写：

- 不要把 Colibri 旧数据（驱动 512.89）和 InferSSD CUDA（621.47）当成同一驱动下的对比；Colibri 未在 621.47 下重测，且它走 Vulkan/CPU，驱动版本对它影响小。
- 不要把 Colibri 与 InferSSD/Strata 的计时混为一谈——Colibri 是客户端计时，另外两个是服务端 timings。
- 不要把 Maya 写成“不支持 Qwen4”或“性能差”——它过了 GPU/驱动检查，只是缺 CUDA Toolkit 和 VS Build Tools 没有安装。
- 不要写“Basalt 不支持 Qwen4”——它要求 Blackwell（sm_120），本机是 Ampere（sm_86），属于硬件代际不符。
- 不要写“GPU 不可用”：驱动 512.89 时 Vulkan 就可用，621.47 后 CUDA 也可用。

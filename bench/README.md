# 端侧模型基准测试包（InferSSD / Ollama / Magnitude / Colibri / Strata）

这是一套可复制到其他机器的测试标准：固定模型、固定提示词、固定参数、固定记录格式。
本目录随教程仓库一起分发；本机跑出的基线结果在 `baseline/`，分析与可直接引用的结论见 `REPORT.md`
（最新环境 621.47 下六引擎跑 Qwen4-35B-A3B 的大横评在第 1–3 节，扩展引擎的安装与门槛见 `ENGINES.md`）。

## 1. 目录

| 文件 | 作用 |
| --- | --- |
| `bench.py` | 单模型单引擎基准：InferSSD、Ollama、Colibri 三个引擎的启动/加载、TTFT、长提示预填充、128 token 代码题解码、内存 |
| `run_all.py` | 按 `models.json` 依次跑引擎（`--engine both\|inferssd\|ollama\|colibri`），追加写入 `results.csv` |
| `download.py` | 按 `models.json` 从 ModelScope（默认）或 Hugging Face 下载 GGUF |
| `strata_bench.py` | 单模型单引擎基准：Strata（`strata.cmd launch` 启动，服务端 `timings`），输出字段与 `bench.py` 相同 |
| `magnitude_bench.py` | 单模型单引擎基准：Magnitude（`magnitude serve` 的 OpenAI 兼容接口，服务端 `timings`），输出字段与 `bench.py` 相同 |
| `patch_nemochonk_template.py` | 就地修补 NemoChonk（Mistral 5 Nano）GGUF 内嵌聊天模板里的 `-1`，长度不变；`--revert` 还原 |
| `mistral5_bench.py` | 对已在运行的 InferSSD 服务测 Mistral 5 Nano（带 `reasoning_effort`，TTFT 取首个可见 `content` 块），输出字段与 `bench.py` 相同 |
| `collect_meta.py` | 采集操作系统、CPU、内存、GPU、驱动和引擎版本，写入 `machine.json` |
| `prompts.json` | 固定提示词与采样参数（含 `{nonce}` 防缓存） |
| `models.json` | 模型矩阵：仓库、文件名、大小、相对路径、Ollama 模型名、Colibri 支持情况 |
| `baseline/results.csv` | 基线机器（i7-12700H / 15.7 GiB / RTX 3060 Laptop）的原始结果；`engine` 列区分 `inferssd-cuda`（驱动 621.47 CUDA 包，预热后）、`inferssd-cuda-cold`（CUDA 包首次启动，含硬件标定）、`magnitude`（四次运行四行）、`strata`（三次运行三行）、`colibri`（CPU）、`colibri-vulkan` / `colibri-vulkan-cold`、`colibri-cuda`；前 10 行小模型基线是驱动更新前（512.89 Vulkan 包）的 `inferssd` / `ollama` 对照 |
| `baseline/machine.json` | 基线机器的硬件与软件快照 |
| `baseline/logs/` | 最新环境（621.47）各行对应的引擎原始日志（InferSSD Qwen4 冷/热、Mistral 5 Nano 失败与成功、Strata、Colibri、Magnitude），说明见其中的 `README.md` |
| `REPORT.md` | 基线结果表、分析与可直接用于宣传的结论 |
| `ENGINES.md` | 扩展引擎（Magnitude / Colibri / Strata / Basalt / Project Maya）的硬件门槛与实测记录 |

脚本只依赖 Python 3.12 标准库，不需要额外 pip 包。模型文件、`Modelfiles/`、日志、
本机生成的 `machine.json` / `results.csv` 都已在 `.gitignore` 中，不会进仓库。

## 2. 测试协议

每个模型、每个引擎都执行同一组请求，`temperature=0`，`context=4096`：

1. **数学题**：`只回答数字，2 加 3 等于几？`，最多 64 token，记录回答是否为 `5`。
2. **TTFT**：带唯一编号的另一道题，流式请求，记录首个非空内容块的时间，避免 prompt 缓存拉低结果。
3. **长提示预填充**：一段约 950–2600 token 的中文材料 + 一个问题，最多 8 token，记录预填充吞吐。
4. **代码题**：`Write a Python function add(a, b) ...`，最多 128 token，记录解码吞吐（比 1 token 的数学题更稳定）。

其他规则：

- 同一份 GGUF 文件同时用于两个引擎；Ollama 用 `ollama create` 从该文件导入。
- 每次只运行一个引擎；测完卸载/停止服务，避免内存竞争。
- 每次测量使用唯一编号，绕过 InferSSD 的上下文检查点缓存和 Ollama 的 prompt cache。
- `load_s`：InferSSD 为进程启动到 `/health` 就绪；Ollama 为 `load_duration`（服务已在运行，不含服务启动）；Colibri 同 InferSSD，为 `coli serve` 进程启动到 `/health` 就绪。
- `peak_mem_gb`：工作集（Linux/macOS 为 RSS）。InferSSD 读取 `inferssd-server`；Ollama 汇总 `ollama` + `llama-server`；Colibri 读取引擎进程（Qwen4 为 `qwen38`，可用 `COLI_PROCESSES` 覆盖），不含 Python 网关。InferSSD 与 Colibri 使用 mmap，工作集可能低估实际驻留。
- Colibri 服务端不返回 timings，它的指标在客户端计算：`math_ttft_s` 为流式首个 `content` 块时间；`long_prefill_tok_s` = `prompt_tokens / TTFT`；`code_decode_tok_s` = `(completion_tokens - 1) / (最后一个内容块时间 - 第一个内容块时间)`，`completion_tokens` 来自流式最后的 `usage`（请求带 `stream_options.include_usage`）。因此 Colibri 的预填充/解码与 InferSSD、Ollama 的服务端自报吞吐统计方式不同，比较时只看量级。
- Colibri 的 Qwen4 默认先输出 `reasoning_content`；基准请求统一带 `enable_thinking: false`，与 InferSSD、Ollama 的直接回答对齐（否则 8 token 的长提示预算全被推理占满）。

## 3. 模型矩阵

| 标签 | 参数 | 文件大小 | 来源 |
| --- | --- | --- | --- |
| SmolLM2-135M-Instruct Q4_K_M | 0.135B | 105 MB | QuantFactory/SmolLM2-135M-Instruct-GGUF |
| Qwen2.5-0.5B-Instruct Q4_K_M | 0.5B | 491 MB | Qwen/Qwen2.5-0.5B-Instruct-GGUF |
| Llama-3.2-1B-Instruct Q4_K_M | 1B | 808 MB | bartowski/Llama-3.2-1B-Instruct-GGUF |
| Qwen2.5-3B-Instruct Q4_K_M | 3B | 2.10 GB | Qwen/Qwen2.5-3B-Instruct-GGUF |
| Qwen2.5-7B-Instruct Q4_K_M | 7B | 4.68 GB | bartowski/Qwen2.5-7B-Instruct-GGUF（单文件） |
| Qwen4-35B-A3B UD-Q4_K_M | 35B（激活 3B） | 32.8 GiB，两片 | unsloth/Qwen4-35B-A3B-GGUF |

7B 特意选单文件版本：Ollama 0.40.22 的本地导入不接受分片 GGUF，官方分片版会报
`invalid split GGUF: ... has 1 shards, expected 2`。Qwen4-35B 只有分片版，因此 Ollama 无法从本地文件导入；这不代表 Ollama 不能运行其官方仓库里的大模型。

## 4. 权重来源（国内）

**ModelScope（推荐，基线机实测约 23.5 MB/s）**

```bash
python download.py                       # 默认从 ModelScope 下载到 bench/models/
python download.py --source hf-mirror    # 或 Hugging Face 镜像
python download.py --source hf           # 或 Hugging Face 官方
python download.py --only qwen2.5-3b     # 只下一个
```

直链格式（浏览器/curl 需跟随 302）：

```
https://www.modelscope.cn/models/<repo>/resolve/master/<file>
https://hf-mirror.com/<repo>/resolve/main/<file>
```

注意：InferSSD 的 `-hf` 只认 Hugging Face 仓库 ID，不能直接填 ModelScope 仓库。
用 ModelScope 时先下载到本地，再 `inferssd serve -m <本地文件>`；Ollama 用
`ollama create` 从同一个文件导入。`download.py` 先写 `.part` 再改名，已存在且大小正确会跳过；
如果某个仓库在所选源上找不到，换 `--source` 再试。

## 5. 在新机器上跑

```powershell
# 0. 准备：Python 3.12、InferSSD、Ollama；装在非默认位置时设置环境变量
$env:INFERSSD_EXE = "C:\path\to\inferssd.exe"
$env:INFERSSD_RESOURCES = "C:\path\to\engine-resources.json"
$env:OLLAMA_EXE = "C:\path\to\ollama.exe"
#   不设置时会依次查 PATH，再查 Windows 默认安装目录（%LOCALAPPDATA%\inferssd、%LOCALAPPDATA%\Programs\Ollama）

cd bench

# 1. 记录机器基线（每台机器一份，建议放进 runs/<机器名>/）
python collect_meta.py --out runs/my-pc/machine.json

# 2. 下载模型（已存在且大小正确会跳过）
python download.py

# 3. 先空跑确认命令和路径
python run_all.py --dry-run

# 4. 运行全部模型（或 --only qwen2.5-3b --engine inferssd）
python run_all.py --out runs/my-pc/results.csv

# 5. 查看结果
Get-Content runs/my-pc/results.csv
```

想让 `runs/` 以外的本机输出也不进仓库，直接把结果写到 `runs/<机器名>/` 即可（`runs/` 已忽略）。
如果模型放在别处，可以复制 `models.json` 到 `runs/` 下并给对应条目加 `"local_path"`，用
`--manifest runs/my-models.json` 指定；`local_path` 存在时优先于 `dest`。

运行前确认：

- 目标盘至少留出模型体积 + 10 GiB；Qwen4 需要约 40 GiB。
- 没有其他模型服务占用 8080/11434 端口，也没有其他大模型占用内存。
- 测 Qwen4 前关闭不必要的程序；基线机 15.7 GiB 内存下服务约占用 8 GiB 工作集。
- 如果 NVIDIA 驱动低于 576.57，InferSSD 会装 Vulkan 包；`nvidia-smi` 失败时结果只能标为 CPU/Vulkan，不能写成 CUDA 验证。
- 驱动升到 576.57+ 后重跑 InferSSD 安装器会自动换装 CUDA 包（`engine-resources.json` 的 `capabilities.gpu_backends` 变为 `["CUDA"]`）；
  换 GPU 后端后的首次启动会做一次硬件标定（基线机约 245 s），第二次起加载约 15 s。基线机的升级过程见 `ENGINES.md` 第 0 节。

### 用 Magnitude 跑 Qwen4-35B-A3B

Magnitude（`magnitudedev/magnitude`）用 CLI 管理推理服务，`magnitude serve` 在 `127.0.0.1:10100` 提供 OpenAI 兼容接口，
响应带 llama.cpp 风格 `timings`，详见 `ENGINES.md`。

```powershell
# 1. 安装（per-user，不需要管理员）
irm https://magnitude.dev/install.ps1 | iex
magnitude models folders add "D:\models\unsloth--Qwen4-35B-A3B-GGUF\UD-Q4_K_M"
magnitude models list              # 记下模型 id，例如 local:qwen4-35b-a3b-q4_k_m:fa33852bdc3c

# 2. 15.7 GiB 内存的机器先压低内存上限，否则会 InsufficientMemory / MemoryPressure
magnitude memory set --ram-max 8G --ram-reserve 512M
magnitude serve                    # 后台常驻，/inference/v1
magnitude models load <模型 id>    # 异步加载，用 magnitude status 看 "Active model"

# 3. 测量（默认用基线机的模型 id，可用环境变量覆盖）
$env:MAGNITUDE_LOAD_S = "23.4"     # 可选：日志里 loading → model ready 的秒数
python magnitude_bench.py          # 写 magnitude_results.csv
```

`MAGNITUDE_URL`（默认 `http://127.0.0.1:10100/inference/v1`）、`MAGNITUDE_MODEL`、`MAGNITUDE_OUT`、`MAGNITUDE_PROCESSES`（默认 `magnitude-inference`）可覆盖。
基准请求带 `"reasoning_effort": "none"`，关掉默认的 thinking，与其它引擎的直接作答对齐。
它不会自动启动/停止服务：跑之前确认 `magnitude status` 显示 `Runtime Ready` 且 `Active model` 是目标模型。

### 用 Colibri 跑 Qwen4-35B-A3B

Colibri（`JustVugg/colibri`）是纯 C 的 MoE 引擎，可直接读 GGUF 原文件，详见 `ENGINES.md`。

```powershell
# 1. 解压 Colibri Windows 发行包到任意目录，例如 D:\engines\colibri，并用 COLI_HOME 指向它
$env:COLI_HOME = "D:\engines\colibri"
$env:COLI_PROCESSES = "qwen38"        # 可选：内存统计用的引擎进程名

# 2. 跑 Qwen4（首次会自动 coli import 成模型目录；默认 CPU，设 COLI_VULKAN=1 走 Vulkan）
python run_all.py --engine colibri --only qwen4 --out runs/my-pc/results.csv
$env:COLI_VULKAN = "1"
python run_all.py --engine colibri --only qwen4 --out runs/my-pc/results-vulkan.csv
```

矩阵里只有 Qwen4-35B-A3B 属于 Colibri 支持的架构（`qwen4exp`）；其余小模型（Llama / Qwen2.5）Colibri 不识别，`run_all.py` 会跳过。
`COLI_PYTHON` 可指定运行 `coli` 启动器的 Python（默认用当前解释器）。

### 用 Strata 跑 Qwen4-35B-A3B

Strata（`Niko1221/Strata`）通过 `strata.cmd launch` 下载模型专用的 CUDA 引擎并启动服务，详见 `ENGINES.md`。

```powershell
# 1. 解压 Strata Windows 发行包，STRATA_APP 指向含 bin\strata.cmd 的目录
$env:STRATA_APP        = "D:\engines\strata\app"
$env:STRATA_MODEL_PATH = "D:\models\unsloth--Qwen4-35B-A3B-GGUF\UD-Q4_K_M"
$env:STRATA_DATA_DIR   = "D:\engines\strata\data"   # 引擎下载与模型 pack，可省略（默认 bench/strata-data）

# 2. 跑 Qwen4（--thinking off 对齐其它引擎的直接回答；默认 8091 端口；结束自动 strata launch --stop）
python strata_bench.py                                 # 写 strata_results.csv
```

`STRATA_PROCESSES`（默认 `strata`）用于内存统计，`STRATA_OUT` 改输出文件，`STRATA_THINKING=on` 可恢复默认 thinking。
Strata 的吞吐取自服务端返回的 `timings`（`prompt_per_second` / `predicted_per_second`），TTFT 为流式首个 `content` 块时间。
它要求 NVIDIA 驱动 580+，引擎日志在 `%LOCALAPPDATA%\Strata\launch\*.engine.log`。

### 用 InferSSD 跑 Mistral 5 Nano（`nemochonk`，UD-IQ2_XXS）

Mistral 5 Nano（`NemoChonk-Nano-95B-A7B-Preview`，95B-A7B MoE）的 GGUF 架构名是 `nemochonk`。InferSSD 261222.730 的 `llama.dll` 认识它，
但内嵌聊天模板里的 `-1` 负数字面量会让它启动失败（`common_chat_templates_init: error: Unexpected token: -`），而 `inferssd serve` 没有
`--no-jinja` / `--chat-template` 开关。仓库里的 `patch_nemochonk_template.py` 把模板就地改成 `(0-1)`（字节长度不变），`--revert` 可还原。

```powershell
# 1. 下载最小量化（26.76 GB，ModelScope 镜像）
#    https://www.modelscope.cn/models/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF/resolve/master/NemoChonk-Nano-95B-A7B-Preview-UD-IQ2_XXS.gguf
#    sha256 72a642e0b534291b6af359d08813d31d674d33cd0c5312ee035c0dc081b55839
# 2. 修补聊天模板（原模板存为 <gguf>.chat_template.jinja；还原加 --revert）
python patch_nemochonk_template.py "<...>\NemoChonk-Nano-95B-A7B-Preview-UD-IQ2_XXS.gguf"
# 3. 启动服务（首次会做一次 IQ1_S/IQ2_S/IQ2_XS/IQ2_XXS 的 CPU 标定并缓存到 machine.json）
inferssd serve -m "<...>\NemoChonk-Nano-95B-A7B-Preview-UD-IQ2_XXS.gguf" --port 8080 --context 4096
# 4. 另一终端测量（该模型默认 thinking，脚本用 reasoning_effort=low；写 mistral5_results.csv）
$env:MISTRAL_LOAD_S = "10.1"
python mistral5_bench.py
```

基线机的布局：dense 41/41 层在 GPU（CUDA0 2846 MiB），21.7 GiB 专家走 CPU mmap/SSD 流式读；解码 20 线程、预填充 19 线程。
`reasoning_effort` 只接受 low/high/max（没有关闭 thinking 的选项，`turns thinking off = 0`），默认 high 时 8 token 的长提示预算全被思考吃掉。
`INFERSSD_URL`、`INFERSSD_EFFORT`、`MISTRAL_OUT`、`MISTRAL_LABEL` 可覆盖默认值。

### 平台说明

- 基线在 Windows 11 上实测。脚本对 Windows 用 PowerShell 取工作集、`taskkill` 停服务。
- Linux/macOS 路径按 `PATH`/环境变量查找引擎，内存改用 `ps` 汇总 RSS，停服务用 `terminate()`；
  这部分**未在实机验证**，首次在非 Windows 上跑请先用 `--dry-run` 和一个最小模型确认。

## 6. 结果字段

`results.csv` 一行 = 一个模型在一个引擎上的一次测量：

| 字段 | 含义 |
| --- | --- |
| `load_s` | 模型加载/服务就绪时间（两引擎口径见第 2 节） |
| `peak_mem_gb` | 加载后的工作集 |
| `math_prompt_tokens` | 数学题提示 token 数 |
| `math_ttft_s` | 流式请求首个内容块时间 |
| `math_decode_tok_s` | 数学题解码吞吐（输出很短，仅作参考） |
| `long_prompt_tokens` / `long_prefill_tok_s` | 长提示 token 数与预填充吞吐 |
| `code_decode_tok_s` | 128 token 代码题的解码吞吐（推荐用于对比） |
| `math_answer` / `code_answer` | 实际回答，便于人工核对 |

跨机器对比前先核对 `machine.json`：引擎版本、驱动/后端、内存和是否 GPU 加速一致，数据才可比。
`engine` 列带后缀的行表示同一引擎的不同后端或冷/热启动：`inferssd-cuda`（CUDA 包预热后）、`inferssd-cuda-cold`（CUDA 包首次启动，含硬件标定）、
`colibri`（CPU）、`colibri-vulkan` / `colibri-vulkan-cold`、`colibri-cuda`；`magnitude` 与 `strata` 行由各自的脚本生成，重复运行会追加多行；
`inferssd`（Mistral 5 Nano，`reasoning_effort=low`）与 `inferssd-thinking`（同模型默认 `reasoning_effort=high`）两行由 `mistral5_bench.py` 生成。

## 7. 已知限制

- 单次运行、单台机器；建议在目标机器上重复 3 次取中位数，尤其是 7B 以上的解码。
- 两组引擎默认的批大小、线程数不同；这是“默认配置”对比，不是调优后的极限对比。
- 内存是工作集（POSIX 为 RSS），不是峰值；InferSSD 的 mmap 权重可能被低估。
- 驱动过旧、GPU 未启用时，数据不能代表 CUDA 或 Metal 性能。
- 数学题输出只有 1–2 个 token，解码吞吐波动大；横评请以代码题的解码吞吐为主。
- 合成提示词只用于可重复对比，不代表真实业务负载。

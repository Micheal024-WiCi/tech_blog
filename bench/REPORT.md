# 端侧六引擎横评：InferSSD vs Magnitude vs Colibri vs Strata（Qwen4-35B-A3B）

测试日期：2026-12-23　机器：Windows 11 / i7-12700H / 15.7 GiB 内存 / RTX 3060 Laptop 6 GB（Ampere sm_86）
驱动：**NVIDIA 621.47（32.0.16.2147，CUDA 13.5）**　软件：InferSSD `261222.730 (dc8145e)`（CUDA 包）、
Magnitude CLI `0.3.50`、Colibri `v2.4.0`（CPU / Vulkan / CUDA）、Strata `v0.2.40`（引擎 `0.1.89 cuda13`）
模型：同一份 **Qwen4-35B-A3B UD-Q4_K_M**（2 个分片，32.8 GiB，MoE，激活约 3B）
原始数据：`baseline/results.csv`；硬件快照：`baseline/machine.json`；复现方法：`README.md`。

> 本轮所有数字都在**驱动 621.47** 下重测，旧驱动（512.89）的 35B 数据已从 `results.csv` 删除。
> `results.csv` 中另有 10 行小模型基线（第 7 节，驱动更新前测得），不参与本轮横评。

## 1. 大横评总表

同一份 GGUF、同一组提示词、`temperature=0`、`context=4096`；重复运行的引擎给区间。
**长提示预填充**是约 869 token 提示的首 token 前吞吐，**代码题解码**是 128 token 的 `def add(a, b)` 题。

| 引擎 | 版本 / 后端 | 加载 s | 工作集 GB | TTFT s | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| **InferSSD** | 261222.730 / **CUDA（预热后）** | 15.38 | 10.06 | 3.493 | **135.33** | **15.81** | 5 |
| InferSSD | 261222.730 / CUDA（首次，含硬件标定） | 245.18 | 9.99 | 3.482 | 136.19 | 13.58 | 5 |
| Magnitude | 0.3.50 / 自动混合（CUDA+RAM） | 23.4 | 8.33–8.41 | **1.94–2.26** | 117.5–124.0 | 6.2–6.7 | 5 |
| Strata | v0.2.40 / CUDA（engine 0.1.89） | 40–49 | **3.23–4.06** | 2.38–2.91 | 55.7–70.7 | 4.6–7.1 | 5 |
| Colibri | v2.4.0 / **Vulkan**（第 2 次起，预热） | 8.95 | 2.89 | 3.183 | 61.14 | 4.95 | 5 |
| Colibri | v2.4.0 / Vulkan（第 1 次，含着色器编译） | 36.23 | 3.08 | 3.573 | 21.21 | 3.71 | 5 |
| Colibri | v2.4.0 / **CUDA**（`COLI_CUDA=1`） | 5.57–5.59 | 3.20 | 2.72–3.18 | 24.1–24.4 | 4.1–5.1 | 5 |
| Colibri | v2.4.0 / **CPU** | **3.53** | **2.85** | 6.059 | 10.13 | 5.34 | 5 |
| Ollama | 0.40.22 | — | — | — | — | — | 无法导入\*\* |
| Project Maya | v1.2.35 | — | — | — | — | — | 缺工具链\*\*\* |
| Basalt | v0.11.0 | — | — | — | — | — | 需 Blackwell\*\*\*\* |

\*\* Ollama 0.40.22 从本地分片 GGUF 导入报 `invalid split GGUF: ... has 1 shards, expected 2`，不能用同一份文件对比。
\*\*\* Maya 通过了 GPU/驱动检查，但缺 CUDA Toolkit 12.8（`nvcc`）与 VS 2022 “Desktop development with C++”。
\*\*\*\* Basalt 要求 Blackwell（sm_120），本机是 Ampere sm_86；驱动已满足（621.47 / CUDA 13.5），换驱动无法解决。

## 2. 全字段数据

与 `baseline/results.csv` 列一一对应。Colibri 不返回服务端 `timings`，数学题解码一栏没有数据（`—`）；
它的数学题预填充/TTFT 是客户端计时，其余引擎是服务端 `timings`。

| 引擎 | 后端 / 备注 | 加载 s | 工作集 GB | 数学题 tok | 数学题预填充 tok/s | TTFT s | 数学题解码 tok/s | 长提示 tok | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| InferSSD | CUDA 预热后 | 15.38 | 10.06 | 35 | 5.56 | 3.493 | 9.53 | 868 | **135.33** | **15.81** | 5 |
| InferSSD | CUDA 首次标定 | 245.18 | 9.99 | 35 | 10.83 | 3.482 | 9.37 | 868 | 136.19 | 13.58 | 5 |
| Magnitude | 第 1 次 | 23.4 | 8.33 | 36 | 28.22 | 1.944 | 7.04 | 869 | 117.53 | 6.23 | 5 |
| Magnitude | 第 2 次 | 23.4 | 8.37 | 36 | 15.12 | 1.945 | 8.04 | 869 | 120.58 | 6.66 | 5 |
| Magnitude | 第 3 次 | 23.4 | 8.37 | 36 | 18.33 | 2.257 | 5.18 | 869 | 123.97 | 6.34 | 5 |
| Magnitude | 第 4 次（仓库脚本） | 23.4 | 8.41 | 36 | 15.73 | 2.106 | 8.06 | 869 | 120.97 | 6.56 | 5 |
| Strata | 第 1 次 | 40.17 | 3.55 | 36 | 15.6 | 2.526 | 9.0 | 869 | 69.7 | 4.7 | 5 |
| Strata | 第 2 次 | 48.24 | 3.23 | 36 | 15.7 | 2.383 | 9.6 | 869 | 55.7 | 4.7 | 5 |
| Strata | 第 3 次 | 49.28 | 4.06 | 36 | 10.9 | 2.908 | 4.6 | 869 | 70.7 | 7.1 | 5 |
| Colibri | CPU | 3.53 | 2.85 | 36 | 8.25 | 6.059 | — | 869 | 10.13 | 5.34 | 5 |
| Colibri | Vulkan 第 1 次（冷） | 36.23 | 3.08 | 36 | 13.99 | 3.573 | — | 869 | 21.21 | 3.71 | 5 |
| Colibri | Vulkan 第 2 次（预热） | 8.95 | 2.89 | 36 | 15.71 | 3.183 | — | 869 | 61.14 | 4.95 | 5 |
| Colibri | CUDA 第 1 次 | 5.57 | 3.20 | 36 | 18.35 | 2.724 | — | 869 | 24.38 | 5.07 | 5 |
| Colibri | CUDA 第 2 次 | 5.59 | 3.20 | 36 | 15.73 | 3.179 | — | 869 | 24.08 | 4.12 | 5 |

- **数学题预填充只有 35–36 token**，主要反映首个请求的冷启动开销，不同引擎之间可比性差；比较预填充请按长提示一列。
  数学题解码只有 2 token，波动大，仅作参考。
- 代码题答案：InferSSD 带 docstring 版（`Return the sum of a and b.`，约 28 token），其余引擎是 `return a + b`（约 18 token），
  解码 tok/s 按各自输出速率算。
- 工作集是常驻内存读数（mmap 的权重可能被低估），不能单独用来断言“内存效率”，只作为口径说明。

## 3. 倍数关系（以 InferSSD CUDA 预热后为 1.00）

| 引擎 | 长提示预填充 | 代码题解码 | 加载 | TTFT |
| --- | ---: | ---: | ---: | ---: |
| InferSSD CUDA | 1.00（135.3 tok/s） | 1.00（15.8 tok/s） | 1.00（15.4 s） | 1.00（3.49 s） |
| Magnitude | 0.89× | 0.42× | 1.52× 用时 | **0.56× 用时（更快）** |
| Strata | 0.52× | 0.30× | 2.9× 用时 | 0.72× 用时 |
| Colibri Vulkan（预热） | 0.45× | 0.31× | 0.58× 用时 | 0.91× 用时 |
| Colibri CUDA | 0.18× | 0.29× | 0.36× 用时 | 0.79× 用时 |
| Colibri CPU | 0.07× | 0.34× | **0.23× 用时** | 1.74× 用时 |

读法：**InferSSD 的长提示预填充和代码题解码是全场第一**；Magnitude 首 token 最快（1.9 s，约 InferSSD 的一半），
长提示预填充也接近 InferSSD（0.89×）；Colibri 加载最快、内存最低，但长提示预填充只有 InferSSD 的 2 成（CUDA）到 4.5 成（Vulkan）。

## 4. 各引擎说明

- **InferSSD（CUDA 包）**：安装器在 621.47 下自动改选 CUDA 后端（`gpu_backends = ["CUDA"]`），首次启动做一次硬件标定（加载 245 s），
  之后 15.38 s 加载、10.06 GB 工作集、TTFT 3.49 s、长提示预填充 135.33 tok/s、代码题解码 15.81 tok/s。
- **Magnitude（0.3.50）**：`magnitude serve` 提供 OpenAI 兼容接口（`127.0.0.1:10100/inference/v1`），返回 llama.cpp 风格 `timings`。
  默认开 thinking（先输出 `reasoning_content`），基准用 `reasoning_effort: "none"` 对齐直接作答。VRAM 约 4.6 GB、工作集 8.4 GB。
  **TTFT 全场最低（1.94–2.26 s）**，长提示预填充 117.5–124.0 tok/s（约为 InferSSD 的 0.89×），
  但代码题解码 6.2–6.7 tok/s（约 0.42×）。加载 23.4 s（日志 `loading → model ready`）。
  15.7 GiB 内存机器上要先腾出 commit（`memory set --ram-max 8G --ram-reserve 512M` 才稳定加载成功）。
- **Strata（v0.2.40 / engine 0.1.89 cuda13）**：要求驱动 580+，自动下载 Qwen4 专用 CUDA 引擎；`--thinking off` 对齐。
  工作集 3.2–4.1 GB（专家从文件按需读，一轮基准读盘约 71 GB），TTFT 2.38–2.91 s，长提示预填充 55.7–70.7、
  代码题解码 4.6–7.1 tok/s（约 InferSSD 的 3 成）；加载 40–49 s。
- **Colibri（v2.4.0）**：三种后端都测了。CPU 加载 3.5 s、工作集 2.85 GB（全场最省），长提示预填充 10.1 tok/s；
  Vulkan 预热后 61.14 tok/s、解码 4.95；CUDA 包（`COLI_CUDA=1`）加载最快（5.6 s），但长提示预填充只有 24 tok/s，
  说明该 CUDA 构建的专家层仍在主机侧。不返回服务端 `timings`，口径为客户端计时。
- **Ollama**：0.40.22 不支持本地分片 GGUF 导入，本机无法用同一份文件对比；不代表 Ollama 跑不了它官方仓库的大模型。
- **Project Maya / Basalt**：见第 6 节，都是环境门槛，不是性能问题。

## 5. 可直接用于宣传的表述

- “同一台 15.7 GiB 内存的 RTX 3060 笔记本、同一份 32.8 GiB 的 Qwen4-35B-A3B，驱动 621.47 下：
  InferSSD CUDA 包长提示预填充 **135 token/s**，是 Magnitude（121）的 1.1 倍、Strata（70）的 1.9 倍、
  Colibri Vulkan（61）的 2.2 倍；代码题解码 **15.8 token/s**，是其余引擎（4.6–6.6）的 2.4–3.4 倍。”
- “35B 的 MoE 模型在 6 GB 显存的笔记本上跑出 15.8 token/s 解码，预热后加载 15 秒、首 token 3.5 秒。”
- “四家引擎同场：Magnitude 首 token 最快（1.9 s）、Colibri 加载最快（3.5 s CPU / 5.6 s CUDA）、
  Strata 内存最低（3.2 GB），但只有 InferSSD 同时把长提示预填充做到 135 token/s、解码保持 15+ token/s。”

### 不要这样写

- 不要说“InferSSD 全面第一”：TTFT 比 Magnitude 慢约 1.8 倍，工作集（10.06 GB）是全场最高；加载也不是最快（Colibri 5.6 s）。
- 不要用数学题预填充（35–36 token）比较引擎；那列是冷启动噪声。
- 不要把 Colibri 的 CPU/Vulkan/CUDA 数字混为一谈；三种后端差距很大。
- 不要把工作集直接当“内存占用倍数”宣传，口径不同（mmap / 按需读 / 全量驻留）。
- 不要把单次测量当稳定基准；表中区间是 3–4 次运行的实测范围。

## 6. 不可运行的引擎（环境门槛）

| 引擎 | 状态 | 卡在哪里 |
| --- | --- | --- |
| Project Maya v1.2.35 | 检查通过、构建失败 | `START-MAYA.bat --check` 认出 `GPU 0 (RTX 3060 Laptop GPU, 6 GB) - can be used`、`NVIDIA driver 621.47`；但缺 CUDA Toolkit 12.8（`nvcc`）与 VS 2022 Build Tools “Desktop development with C++”，setup 停止；另建议页面文件调到 14 GB |
| Basalt v0.11.0 | 拒绝启动 | `no Blackwell GPU of compute capability 12.0 is visible (found GPU 0 RTX 3060 Laptop GPU (8.6))`；驱动已满足（`the NVIDIA driver 621.47 (CUDA 13.5)`），但硬件代际不符；另缺 cuBLAS 13 DLL 与 `uv`/Python |
| Ollama 0.40.22 | 无法导入 | 本地分片 GGUF：`invalid split GGUF: ... has 1 shards, expected 2` |

## 7. 小模型基线（驱动更新前，InferSSD vs Ollama）

这 10 行在驱动 512.89（Vulkan 包）下测得，保留在 `results.csv` 里作为小模型对照；**不参与第 1 节横评**，
也不要在宣传里与 CUDA 数字混用。同一份 GGUF、相同提示词与参数。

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

- 同后端（Vulkan）下 InferSSD 预填充快 2.2–10 倍、解码快 1.7–4.6 倍；Ollama 加载更快（其 `load_duration` 不含服务启动）。
- \* SmolLM2-135M 中文能力很弱，回答不是 5；这是模型能力，不是引擎错误。

## 8. 复现

```powershell
# Magnitude：先 magnitude serve + magnitude models load，再跑
$env:MAGNITUDE_LOAD_S = "23.4"
python magnitude_bench.py
# Strata：STRATA_APP / STRATA_MODEL_PATH 见 README
python strata_bench.py
# Colibri：COLI_HOME / COLI_PROCESSES=qwen38，CUDA 包另加 COLI_CUDA=1
python run_all.py --engine colibri --only qwen4 --out runs/my-pc/results.csv
```

每个脚本的输出字段与 `bench.py` 完全相同，直接追加到同一份 CSV。跨机器比较前先跑 `collect_meta.py`，确认驱动与后端一致。
基线机最新环境各行的引擎原始日志在 `baseline/logs/`（说明见其中的 `README.md`）。

## 9. 附加模型：Mistral 5 Nano（`nemochonk`，UD-IQ2_XXS）在 InferSSD 上

模型：`mistralai/NemoChonk-Nano-95B-A7B-Preview`（Mistral 5 Nano），95B 参数 MoE / 约 7B 激活 / 1M 上下文 / 文本+图像，
GGUF 架构名 `nemochonk`，许可 mistral-5-ecosystem-open-weight-license。用的是 unsloth 最小量化 **UD-IQ2_XXS**（26.76 GB 单文件，
`file type = IQ2_XXS - 2.0625 bpw`，按文件大小摊到 95.2B 参数约 2.25 bits/参数）。ModelScope 镜像下载，sha256 `72a642e0…` 与仓库一致。

**这是一次额外的试跑，不和第 1 节的 Qwen4 横评混在一起**：模型不同（95B-A7B 对 35B-A3B），量化也不同（2 bit 对 UD-Q4_K_M）。

| 运行 | 加载 s | 工作集 GB | 数学题 tok | 数学题预填充 tok/s | TTFT s | 数学题解码 tok/s | 长提示 tok | 长提示预填充 tok/s | 代码题解码 tok/s | 2+3 | 代码题 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| InferSSD，`reasoning_effort=low` | 10.1 | 9.53 | 26 | 18.48 | 4.99 | 24.39 | 1145 | 173.67 | 15.04 | 5 | `def add(a, b): return a + b` |
| InferSSD，默认（`reasoning_effort=high`） | 10.1 | 8.76 | 26 | 9.41 | — | 10.98 | 1145 | 176.94 | 14.96 | 5 | 同上 |

- **能跑**：`llama.dll` 认识 `nemochonk`；41/41 层 dense 放 GPU（CUDA0 2846 MiB），21.7 GiB 专家走 CPU mmap/SSD 流式读（20 线程解码 / 19 线程预填充）。
  预热后 `main: loading model` → `model loaded` 10.1 s，工作集约 9 GB。首次启动会做一次 IQ1_S/IQ2_S/IQ2_XS/IQ2_XXS 的 CPU 标定，结果缓存到 `machine.json`。
- **需要修补聊天模板**：GGUF 内嵌的 Mistral v15 模板用了 `-1` 负数字面量（`namespace(idx=-1)`、`strip_idx=-1`、`else -1`），
  InferSSD 这一版 Jinja 解析器报 `common_chat_templates_init: error: Unexpected token: - of type 21` 并退出，`inferssd serve` 又没有 `--no-jinja` / `--chat-template`。
  `patch_nemochonk_template.py` 把 4 处 `-1` 改成等价的 `(0-1)`（并在注释里补空格，字节长度严格不变），之后正常启动；`--revert` 还原。
  两次日志都在 `baseline/logs/inferssd-mistral5-ud-iq2_xxs/`。
- **这个模型总是 thinking**：模板只接受 `reasoning_effort` = low/high/max（默认 high），llama.cpp 报 `turns thinking off = 0`。
  所以上表 "low" 行是接近直接作答的配置，TTFT 4.99 s 是思考后第一个可见 `content` 块的时间；high 行的流式请求在 64 token 预算内没等到 `content`
  （`math_ttft_s` 为空），长提示 8 token 预算全被思考吃掉（`content` 为空，预填充数字不受影响）。
- **题面 token 数不同**：模板在首条用户消息前加 `[MODEL_SETTINGS]{"reasoning_effort":…}[/MODEL_SETTINGS]`，加上 tokenizer 不同，
  数学题 26 token（Qwen4 为 35）、长提示 1145 token（Qwen4 为 868），比较预填充时请连同 token 数一起看。
- **速度印象**（单次、单机、IQ2_XXS）：长提示预填充约 174–177 tok/s，解码约 15 tok/s，与第 1 节里 Qwen4-35B-A3B 在 InferSSD CUDA 上的
  135 tok/s / 15.8 tok/s 同一量级或更高；但 IQ2_XXS 是很低的量化，不能据此说"Mistral 5 Nano 比 Qwen4 快"。

同一台机器上其他引擎对 `nemochonk` 的支持（查各引擎本地程序/文档，未实测）：Magnitude 0.3.50 的 `magnitude-inference.exe` 含 `nemochonk`、
Strata v0.2.40 自带 `nemochonk` 专用引擎源码、Basalt v0.11.0 有 `docs/models/mistral5.md`（需 Blackwell，本机不能）、
Project Maya v1.2.35 有 `maya-nemochonk` 引擎（本机缺 CUDA Toolkit 12.8 + VS Build Tools，不能）；
Colibri v2.4.0 不支持；本机 Ollama 0.40.22 的二进制里也没有 `nemochonk`（它的模型库已有 `mistral-5-nano` 标签，较新版本可能支持）。

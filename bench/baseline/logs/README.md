# 基线运行日志（驱动 621.47）

本目录保存 `baseline/results.csv` 中最新环境（NVIDIA 621.47 / CUDA 13.5）各行对应的引擎原始日志，便于核对加载方式、后端选择和报错。
时间均为本机时间（UTC+8）。旧驱动（512.89）的小模型日志没有收录。

| 目录 / 文件 | 对应结果 | 内容要点 |
| --- | --- | --- |
| `inferssd-qwen4-cuda/cold-run.server.log` | `inferssd-cuda-cold`（加载 245.18 s） | Qwen4-35B-A3B UD-Q4_K_M 换 CUDA 后端后的第一次启动：`ggml_cuda_init` 找到 RTX 3060（6143 MiB）、`main: loading model` 16:34:12 → `model loaded` 16:34:24（服务进程本身 12 s，245 s 的其余时间是外层 `inferssd.exe` 在启动前的硬件标定，标定输出在已被覆盖的 wrapper 日志里） |
| `inferssd-qwen4-cuda/warm-run.server.log` | `inferssd-cuda`（加载 15.38 s） | 预热后的 Qwen4 CUDA 运行（run `d3f56d…`，16:36:48 → 16:37:01） |
| `inferssd-qwen4-cuda/warm-run.wrapper.log` | 同上 | `inferssd.exe serve` 的外层输出：策略 JSON（`vram.budget`、`host.budget_mib`、`place.costs` 等）与启动信息 |
| `inferssd-mistral5-ud-iq2_xxs/first-attempt-template-error.server.log` | — | Mistral 5 Nano（`nemochonk`，UD-IQ2_XXS）第一次启动：权重、MoE 层（40 层 / 512 专家取 10）都加载完成，死在 `common_chat_templates_init: error: Unexpected token: - of type 21`（模板里 `-1` 负数字面量），随后 `exiting due to model loading error` |
| `inferssd-mistral5-ud-iq2_xxs/first-attempt-smoke.log` | — | 第一次 90 秒快速试跑的外层日志（CPU 标定 IQ1_S/IQ2_S/IQ2_XS/IQ2_XXS） |
| `inferssd-mistral5-ud-iq2_xxs/run.server.log` | `inferssd` / `inferssd-thinking`（Mistral 5 Nano 两行） | 模板就地修补后的成功运行：`offloaded 41/41 layers to GPU`（CUDA0 2846 MiB dense）+ `CPU_Mapped 24807 MiB`（专家按需 mmap）、`chat template, thinking = 1, reasoning_effort = [low, high, max], default = 'high'`、`model loaded` 11:33:50 → 11:34:00（10.1 s）、四条基准请求的 `print_timing` |
| `inferssd-mistral5-ud-iq2_xxs/run.wrapper.log` | 同上 | 外层策略输出：解码 20 线程 / 预填充 19 线程、`vram.max_slots 0`（专家不上显存）等 |
| `strata/engine.log` | `strata` 三次运行之一 | Strata 引擎 0.1.89 cuda13：`resident RAM mode does not fit (17.95 GiB exceeds available RAM 8.24 GiB minus 8 GiB headroom)`、专家读盘统计、expert cache 命中率 |
| `strata/strata-bench.log`、`strata/repo-bench.log`、`strata/launch2.log` | `strata` | `strata.cmd launch` 的外层输出（模型校验、引擎下载）与仓库 `strata_bench.py` 的运行记录 |
| `colibri/bench_cpu.log`、`bench_vulkan-cold.log`、`bench_vulkan-warm.log`、`bench_cuda-1.log`、`bench_cuda-2.log` | 五行 Colibri | 每次 `coli serve` 的 395 字节启动头（`qwen38 engine, qwen4 chat template` 等） |
| `colibri/serve_8090-wrapper.log` | Colibri CUDA 第 2 次 | `bench.py --engine colibri` 写的完整服务日志（RAM plan、`COLI_CUDA` 行为） |
| `magnitude/service.log` | `magnitude` 四行 | `magnitude-service.exe` 服务日志（模型加载/驻留、`model ready`） |
| `magnitude/inference.log` | `magnitude` 四行 | `magnitude-inference` 推理工作进程日志（2.7 MB，加载时间取自这里：`loading` 11:04:53.116Z → `model ready` 11:05:16.538Z = 23.4 s） |
| `magnitude/serve-wrapper.log` | 同上 | `magnitude serve` 前台输出 |

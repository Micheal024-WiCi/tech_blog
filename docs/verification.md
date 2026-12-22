<!-- SPDX-License-Identifier: Apache-2.0 -->
[返回课程首页](index.md)

# 课程验证记录

2026-12-14 · 覆盖 00–07 章 · 代码阅读基准 2a36bcbd

## 第 01 章的实机对话

| 检查项 | 观察结果 |
| --- | --- |
| 机器 | Windows 11 专业版，可见内存约 31.7 GiB，Intel Iris Xe 核显，驱动 32.0.101.7026 |
| 本机安装 | CLI 报告 `261208.564 (5980ec0)`。8080 监听进程为本机已安装的 inferssd-server |
| 默认目录下的两个分片 | 23,664,328,800 + 11,520,258,240 = 35,184,587,040 字节 |
| 服务检查 | 健康状态为 ok，模型 ID 为 `Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf` |
| 浏览器 | 新对话输入「只回答数字，2 加 3 等于几？」，点击 Send，生成期间出现 Stop，最终回复 5 |
| 独立 API 验证 | 同题，关闭思考，温度 0，最多生成 64 个 token。返回正文 5，用量为输入 36、输出 2 个 token。网页使用自身设置，两次结果仅核对内容 |

本次复用已有服务，保留了原进程。没有重新安装、下载、冷启动或停服。尚未测量下载临时空间峰值、最低内存和显存要求。这次记录只覆盖 Windows 已启动的本机服务，不能推断 CUDA、macOS Metal 或 Linux 后端的实测表现。安装包与源码阅读版本不同，不能用下面的源码推演认定这次回答具体调用了哪些专家。

## 第 04 章的源码与离线练习

以仓库提交 `2a36bcbd` 的 [CPU 测试](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/tests/ssd/test-ssd-cpu-sink.cpp) 为核对依据。两槽前四轮对应 policy_cold、policy_miss_before_later_hit_protected、policy_all_residents_protected_duplicate_hit 和 policy_layer_skip_retains_entries。三槽与追加探测是教学扩展。

Python 3.12.16 运行 [cache_walk.py](../examples/cache_walk.py) 两次，自检均通过。两槽和三槽在 A–D 轮都产生 12 个模拟读取请求，追加访问 4 后累计分别为 15 和 12。未编译运行原生 C++ 测试，未测物理磁盘流量。

### 贡献练习复核

将第 04 章参考补丁应用于内存中的脚本副本，模拟错误时得到 `B: expected [1, 3], got [2, 3]`。移除错误后两种容量都通过自检。示例标题已通过仓库的 check-pr-title.py。练习脚本保留原状，供读者自己动手修改。

## 三个平台的复测清单

| 平台 | 当前证据 | 发布前需复测 |
| --- | --- | --- |
| macOS | 依据仓库安装和架构文档编写，未用 Mac 实测 | Apple 芯片、macOS 15+、Metal、统一内存与完整启停 |
| Windows | Windows 11 本机聊天与 API 实测，PowerShell 语法检查 | 全新安装、Windows 10 兼容性及 NVIDIA CUDA 路径 |
| Linux | 依据仓库启动器和 Docker 文档编写，未用 Linux 主机实测 | 编译依赖、systemd/cgroup v2、CPU 或 CUDA/ROCm、容器限制与完整启停 |

各平台独立记录系统、架构、后端、引擎与模型版本、分片大小、启动结果、API 响应、停服和异常。命令语法检查不能替代设备运行。此次未执行新的安装、下载或服务重启。

## 后续对照实验的可行性

| 需要的证据 | 已确认 | 仍需验证 |
| --- | --- | --- |
| 两档缓存容量 | macOS / Windows 使用 `--set host.budget_mib=数值`。依据[配置说明](https://github.com/wici-ai/inferssd/blob/main/docs/reference/configuration.md)，它是进程主机内存预算，受系统可用量等因素影响 | Linux 单独检查 cgroup 限额。独占测试机上分别启动两档，核对 `ssd.settings` 生效值与实际可用槽位。固定上下文、后端和其他参数。若无法确认槽位变化，只报告主机预算对照 |
| 读取量 | `--layer-events` 可开启逐层记录。[事件发布代码](https://github.com/wici-ai/inferssd/blob/2a36bcbd5d85719d38118ddf6c24ed4d534b6794/engine/src/ssd/cpu-runtime.h) 中 `ssd.prefill.layer` 包含 `read_bytes` | 该字段描述预填充。需另行验证解码阶段计数与请求的对应关系。逐层记录会持续写盘，仅在短测时启用 |
| 时间窗口 | [基准方法](https://github.com/wici-ai/inferssd/blob/main/docs/benchmarks/methodology.md) 定义后 128 个输出 token 的速度为 `128 / (T256 - T128)`，时间单位为秒 | 当前短回答不足 256 个 token。需采集两个累计时间点；若只有整段耗时，改报整段吞吐并单列口径 |

## 其余章节的验证范围

| 章节 | 核对内容 | 边界 |
| --- | --- | --- |
| 00 | 对照模型清单与两片文件大小，核算 GB 和 GiB | 40 GiB 是建议预留量，未测最低要求 |
| 02 | [实测请求](../examples/replay-example.json) 来自本机已运行的 Qwen4 服务。脚本得到 5，耗时 7.293 秒，输入 36、输出 2 个 token | 仅一次非流式请求，无法还原 TTFT |
| 03 | 对照 expert-layout.h 与 test-source-index.cpp，复核起点 8192、跳过 128、读取 8192 | 表格为虚构布局 |
| 05 | 依据 cpu-runtime.h 核对逐层事件字段 | 两行均为合成数据，未验证独显实际路由 |
| 06–07 | 六条合成数据使用汇总脚本复算。两档生成中位数均为 8.00 token/s | 尚无真机两档性能结论，不能宣称加速 |

**发布前待做**　全新环境安装与冷启动、上述三端设备复测、实际预算和时点采集、目标读者独立试学。请按实际完成的检查填写贡献说明。

## 实测与故意制造的错误

2026-12-15，在 Windows 用 Python 3.12 和 pytest 8.4.2 加载 b77d3a76 的框架源码。原路由估算文件与课程三层测试共 8 项通过。在内存副本中分别让主机或 GPU 平均值向下取整，原四层用例仍通过，新用例分别检测到 125610 和 113322。恢复后得到 125611 和 113323。未运行 GPU 内核，未发现上游取整错误。

[cache_slot_bytes](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/src/inferssd/strategy/routing.py) · [test_routing_estimate.py](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/tests/test_routing_estimate.py) · [test_slot_budget.py](../examples/test_slot_budget.py)

## 第 04、05、07 章的内核实验

2026-12-16，使用 Windows 和 Zig 0.14.1 编译独立 C++17 用例，调用 ad6ceedb 的 ssd_place_layer。四个等大专家都在锁页主存。2,250 组搬运数、CPU 和 GPU 结束时间及整层估算均符合手算。未加载模型，未测两款引擎的实际速度。

同一程序还用 ssd_place_ring_time 核对了 9 种到达时间。第 7 毫秒到齐时，两种安排分别在第 12 和第 8 毫秒结束。两种安排都来自 InferSSD 代价模型，未对两个引擎进行计时。

[llama.cpp × InferSSD](compare.md) · [compare_placement.cpp](../examples/compare_placement.cpp) · [layer-plan.h](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h)

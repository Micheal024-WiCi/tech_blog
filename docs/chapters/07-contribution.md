<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)

# 结课实验与 PR：多一个槽位值得吗？

<!-- lesson answer=1 -->
### 只改一行，也能帮人少走一趟弯路

有人在 InferSSD 的模型表里点了一个失效的链接。PR #576 的作者核对旧地址和新地址，确认新位置有同名文件，最后只改了 README 的一行。打开下方差异，先看红色旧行，再看绿色新行。无需下载那个大文件。

Issue 是公开讨论一个问题的地方。PR 是把具体改动交给别人评审。你也可以从自己卡住的那一步开始，先想谁会因此少做一次无用功。

[PR #576 · README.md](https://github.com/wici-ai/inferssd/pull/576/files)

**你在最新版发现另一条坏链接，已查重。先准备哪份材料？**

- 错误位置、替代地址和核对办法
- 把所有章节都重新排版

<details><summary>先猜一次，再看解释</summary>

改动越聚焦，下一位读者越容易独立确认效果。旧案例已经解决。若自己的疑问也已有答案，把入口留给同伴即可。

</details>

<!-- investigate -->
### 把实验变成一次可评审的选择

评审问“已经测过四层，为什么再测三层？”用第 05 章的失败输出和一个不等式回答。再去最新主分支和已有讨论查重。如果相同边界已有覆盖，留下复现笔记。若仍有缺口，解释实际影响并独立设计用例。

把练习文件加入暂存区只为看差异。看到的应只有一个测试文件。不要推送练习分支。真正贡献时从最新主分支另开分支，按下方指南准备独立改动。

```sh
git add -- framework/tests/test_slot_budget.py
git diff --cached --check
git diff --cached --stat
git diff --cached -- framework/tests/test_slot_budget.py
```

[InferSSD · Issues & PRs](https://github.com/wici-ai/inferssd/issues?q=cache_slot_bytes) · [PR · AGENTS.md](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md#pre-pr-self-check)

<a id="c07-kernel"></a>

### 同样是 100 微秒，哪种方案少搬一次？

把第 05 章的预测交给评审。四个空槽，每 MB 传输 15 μs，搬三个或四个专家都在 100 μs 完成。InferSSD 在这条路径上选三个，同样的预计耗时少搬 1 MB。只有耗时断言，能保护这个选择吗？

[回到第 05 章调节传输耗时](05-placement.md#c05-kernel)

<details><summary>复查三个边界值</summary>

如果一次改动在平局时选择了四个，时间检查仍会通过，搬运数检查会失败。下面是第 05 章 C++ 实验的三行输出摘要。向评审解释为什么要保留两项检查。

```text
μs/MB    GPU    μs
   14      4    96
   15      3   100
   16      3   100
```

[ssd_place_best_prefix](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-ssd/place/layer-plan.h#L155-L163) · [compare_placement.cpp](../../examples/compare_placement.cpp)

</details>

第一次改文档时，试着改写“GPU 越忙就越快”。用推演中的一组数字解释哪一步在等，注明是假设值。请同伴据此预测空槽减少时的结果。

先查最新版的测试和已有讨论。相同情形已有覆盖就记录答案。若仍有缺口，写清输入、预期、实际、复查命令和未测设备，再独立准备一个小改动。

[test-ssd-prefill-cost.cpp](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/tests/ssd/test-ssd-prefill-cost.cpp#L979-L995) · [Issues & PRs](https://github.com/wici-ai/inferssd/issues?q=ssd_place_layer)

<!-- journal -->
### 你的贡献笔记

假设读者说“照做还是找不到”。补上他缺的入口，再写一句你会怎样复查。

回答三层用例的评审问题。写下查重结果，选择保留笔记、补充讨论或准备 PR。
<!-- /lesson -->

第 04 章多给一个槽位，直到追加访问专家 4 才看见收益。第 06 章里读取得更少，生成却没有明显变快。现在把两个观察写成别人可以检查的结论，再完成一次模拟评审。

> **完整实验的两件作品**　一份能复算的缓存实验报告，以及一个只改教学脚本的本地补丁与 PR 草稿。两件作品分别验收。无需公开发帖或等待合并。

## 1　开跑前先写下判断标准

假设增加主机内存预算后，更多专家能留在 RAM 中，重复读取可能减少。如果原先的计算已经覆盖大部分读盘等待，生成速度也可能几乎不变。先决定怎样区分这两种结果。

| 证据 | 可以做的比较 | 不能做的推断 |
| --- | --- | --- |
| 两槽和三槽的 Python 推演 | 指定访问顺序下的命中、准入、申请次数 | 推出真实 Qwen4 的吞吐 |
| 六条配对的合成数据 | 练习计算变化幅度和判断证据是否充足 | 宣称某台设备实际加速 |
| 两档可复核的实机记录 | 在相同条件下比较这台机器的表现 | 直接推广到其他硬件或模型 |

从[实验报告模板](../../examples/report.md)开始。所有人先走离线路线。具备条件时，再另存一份实机报告。不要把模拟数据填进缺失的真机字段。

## 2　离线复现两组对照

下载 [cache_walk.py](../../examples/cache_walk.py)、[summarize.py](../../examples/summarize.py) 和 [timing-example.csv](../../examples/timing-example.csv)，放在同一练习目录。在终端用 Python 3.12 执行。无需联网或模型。保留第 04 章已有改动时，不要用下载文件覆盖练习稿。

<!-- os:win -->

**Windows · PowerShell**

```powershell
python cache_walk.py --slots 2
python cache_walk.py --slots 3
python summarize.py timing-example.csv
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
python3 cache_walk.py --slots 2
python3 cache_walk.py --slots 3
python3 summarize.py timing-example.csv
```

<!-- endos -->

第一项实验给定请求顺序。两组前四轮都申请读取 12 次，追加探测后分别累计 15 和 12 次。三槽组为保存专家 4 多占用了一个槽位。若不再访问 4，增加容量未必带来读取收益。

第二项实验是独立的合成表。A、B 两档有效主机预算设为 16384、20480 MiB，假设可用槽位从 2 增至 3。这些是出题条件，不是推荐的机器配置，也没有固定的 MiB 到槽位换算关系。每组有三次有效请求。

| 组别与轮次 | 预填充读取 MiB | 首 token 秒 | 后 128 个 token/s | 请求秒 |
| --- | ---: | ---: | ---: | ---: |
| A1 | 96 | 4.4 | 8.00 | 37.5 |
| B1 | 64 | 4.2 | 8.05 | 37.0 |
| A2 | 100 | 4.5 | 7.90 | 37.9 |
| B2 | 68 | 4.3 | 7.95 | 37.5 |
| A3 | 92 | 4.3 | 8.10 | 37.1 |
| B3 | 60 | 4.1 | 8.00 | 37.1 |

先自己填模板，再核对下表。方括号为最小值和最大值，不能当成置信区间。

<details><summary>展开中位数、范围与参考结论</summary>

| 指标 | A | B |
| --- | --- | --- |
| 加载秒 | 12.20 [12.10, 12.30] | 12.40 [12.30, 12.50] |
| 预填充 token/s | 128.00 [124.88, 131.28] | 134.74 [131.28, 138.38] |
| 首 token 秒 | 4.40 [4.30, 4.50] | 4.20 [4.10, 4.30] |
| 后 128 个 token/s | 8.00 [7.90, 8.10] | 8.00 [7.95, 8.05] |
| 请求秒 | 37.50 [37.10, 37.90] | 37.10 [37.00, 37.50] |
| 预填充读取 MiB | 96 [92, 100] | 64 [60, 68] |

B 组预算多 4096 MiB，不能说实际常驻内存就多了 4096 MiB。样例中预填充读取量下降、首 token 更早到达，两组生成吞吐中位数相同。仅三对数据，请求耗时范围也有重叠。若目标是减少首字等待，值得在目标设备继续测；若只想提高稳定生成速度，目前没有充分依据增加预算。

</details>

## 3　可选：在自己的机器上验证

使用第 01 章已经下载的模型和同一发行版本。不要停止别人的服务。先用 `inferssd serve --help` 确认当前版本支持相关选项。以下命令仅展示如何启动一档，在终端任意目录执行，不下载权重。按本机资源评估选择值，切勿直接套用合成表数字。

<!-- os:mac -->

**macOS · 终端**

按本轮计划输入主机预算。统一内存还要供系统与 GPU 使用，保留余量。每次运行只测一档，正常停止后再测下一档。

```sh
printf '第一片完整路径（不加引号）：'
IFS= read -r first
printf '本轮主机预算 MiB：'
IFS= read -r budget
if [ -f "$first" ] && [ "$budget" -gt 0 ]; then
    inferssd serve -m "$first" --context 8192 --set "host.budget_mib=$budget" --layer-events
else
    echo '请核对预算和模型路径'
fi
```

<!-- endos -->

<!-- os:win -->

**Windows · PowerShell**

```powershell
$first = Read-Host '本地第一片完整路径，不带引号'
$budget = [int](Read-Host '本轮主机预算 MiB')
if ($budget -le 0 -or !(Test-Path -LiteralPath $first -PathType Leaf)) { throw '请核对预算和模型路径' }
inferssd serve -m "$first" --context 8192 --set "host.budget_mib=$budget" --layer-events
```

<!-- endos -->

<!-- os:linux -->

**Linux · Bash**

**不要传 `host.budget_mib`。** 该设置只适用于 macOS 和 Windows。原生 Linux 的启动器会为服务器创建 systemd scope。下面先记录一次基线；两次相同的默认启动不能充当两档实验。

```sh
printf '第一片完整路径（不加引号）：'
IFS= read -r first
if [ -f "$first" ]; then
    inferssd serve -m "$first" --context 8192 --layer-events
else
    echo '请核对模型路径'
fi
```

要做两档对照，已有 NVIDIA 容器环境可按 [Docker 指南](https://github.com/wici-ai/inferssd/blob/main/docs/getting-started/docker.md)固定镜像版本、模型挂载和所有其他参数。每档把 `--memory` 与 `--memory-swap` 设为同一数值以禁止容器交换，A、B 分别用两档安全额度。只在本机访问时将端口绑定到回环地址。核对服务器所在 cgroup 及其父级的有效 `memory.max`、交换限制与实际槽位数。无法获得可比的两档时，仅提交基线和离线报告。

<!-- endos -->

1. **看生效值。** 检查两档都通过资源检查，记录启动日志中的实际上下文。macOS、Windows 核对 `ssd.settings` 中的 `host.budget_mib`，Linux 核对 cgroup 限额。两档必须来自同一系统、设备和后端。若实际值相同，对照无效。若没有实际槽位证据，只能比较预算；不要编造槽位数来通过脚本。
2. **固定负载。** 固定机器、引擎版本、模型分片、后端、输入文本、模板、采样和上下文。单请求串行，在支持的请求中设置 `cache_prompt: false` 并核对实际复用计数。上面的 serve 示例不会关闭磁盘缓存，`--prompt-cache-mib` 只接受正数。若使用支持 `--prompt-cache off` 的底层启动入口，可在该入口关闭提示缓存。无法确认没有前缀复用时，记录为探索结果，不纳入严格对照。
3. **统一顺序。** 每次按同样规则重启、预热和测量。预热用不同前缀。按 A1、B1、A2、B2、A3、B3 交替，每次正常停止自己启动的实例，记录系统文件缓存、后台任务、是否提前结束和重测原因。
4. **计时与归档。** 使用能记录预填充结束、T128 和 T256 的计时工具，保存实际输入 token 数、首 token、有效输出长度与读取量。第 02 章的短请求只用于连通性。流式分块可能包含多个 token，不能把块号当作 token 序号。缺少时间点时只报已测口径。
5. **核对替代解释。** 若读取下降而生成速度不变，下一步在同一解码窗口对照计算忙碌时间与未被计算覆盖的 I/O 等待。不要把预填充字节当作解码字节，也不要将引擎请求量当作物理 SSD 流量。

只有具备表中全部字段、三对有效请求且 B 组预算和槽位均更高时，才使用本课汇总脚本。其余情况保留原始数据与未知项，手工报告可比指标。真实设备不适合做对照时，完成第 2 节即可。

## 4　整理一个维护者能复核的补丁

回到第 04 章，检查工作副本里是否仍有那行故意写错的 `slots = [2, 3]`。删掉临时注入，只保留 B 轮断言。**选一个主题**，不要把模型路径、实验日志和无关格式修改塞进同一份补丁。

若脚本已受 Git 跟踪，在教程仓库根目录检查。标题检查需另在完整的 InferSSD 引擎仓库根目录运行。建议分支名 `cache-check`。确认当前目录和改动后再导出，输出文件放在仓库外并使用新名称。

<!-- os:win -->

**Windows · PowerShell**

```powershell
git status --short
git diff HEAD --check -- examples/cache_walk.py
git diff HEAD -- examples/cache_walk.py
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
git status --short
git diff HEAD --check -- examples/cache_walk.py
git diff HEAD -- examples/cache_walk.py
```

<!-- endos -->

引擎 PR 才需要按[引擎自检清单](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md#pre-pr-self-check)检查标题和改动范围。

只有独立文件时，进入练习目录，用 `git diff --no-index -- before.py cache_walk.py` 查看两份文件。若第 04 章忘了备份，可把未改的原始脚本另存为 `before.py`。差异返回码 1 属于正常情况。将差异交给评审时注明这是两文件对比。没有 Git 时，可用编辑器的文件比较导出差异。

### 如何判断是否应该真的提交

你可以在本地结课。想请人评审时，在[教程仓库](https://github.com/Micheal024-WiCi/tech_blog)的个人分支或 fork 中加入自己的脱敏报告和补丁，按[教程模板](https://github.com/Micheal024-WiCi/tech_blog/blob/main/.github/PULL_REQUEST_TEMPLATE.md)发起作业 PR。标明第 07 章、模拟数据和希望评审的问题。仓库迁移后，以教程首页的 GitHub 链接为准。

如果离开教学脚本仍能在最新引擎复现问题，点「在 AI 中打开」里的「准备 PR」，从预期和实际的差异开始。按[贡献指南](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md)查重并准备独立修复。下方规则只适用于上游 PR。

标题采用 `area: summary`，英文祈使句，普通单词小写开头，不加句号，使用可打印 ASCII，最多 72 字符。测试按被测模块命名。提交前检查所有改动和适用测试，按 [PR 模板](https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md) 如实填写未覆盖项。如果用过 AI 辅助，需要能逐行解释并维护这份改动。

## 5　从本地练习走到真实 PR

只有找到尚未解决的真实问题时才走这一步。不要把课堂模拟投给上游。第一次贡献可以从你亲自验证过的官方文档缺口开始。

1. **准备独立分支。** 在 GitHub 上 fork InferSSD，克隆自己的副本。在干净的副本根目录执行 `git remote -v`，确认 origin 指向自己的 fork。先从最新的主分支创建一个简短分支，例如 `git switch -c reader-note`，再做实际修改。
2. **只暂存相关差异。** 在终端运行 `git status --short`，用 `git add -p` 逐段选择已跟踪文件的改动。新文件需要按文件名明确添加。运行 `git diff --cached --check` 和 `git diff --cached`，核对没有私人路径、无关文件或临时错误。
3. **验证后提交。** Windows 运行框架测试，bench 测试仅在 Linux 或 macOS 上运行。针对原生改动，按实际后端记录编译与测试结果。按[贡献指南的检查清单](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md#pre-pr-self-check)运行与改动相关的检查，保存输出。用 `git commit` 编写准确的提交说明。确认准备公开且有权分享后，执行 `git push -u origin HEAD` 将当前分支推到自己的 fork。
4. **发起评审。** 在 GitHub 选择 Compare & pull request，确认目标是 wici-ai/inferssd 的 main，来源是自己的工作分支。检查 Files changed，填写标题和模板。迭代期间保持 Draft。本地自检通过后再标记 Ready for review，说明未覆盖的设备。
5. **回应反馈。** 在同一分支修订、重测、提交，再用 `git push` 更新原 PR。逐条说明改了什么、在哪里验证、还有哪些限制。若评审发现问题不成立，解释证据并结束该提案。

**自测**　同一条意见要求你修正测试并重命名不相关的目录，应该怎样处理？

<details><summary>查看建议</summary>

先修正测试并在原 PR 中附上新的失败和通过记录。目录调整单独讨论，避免评审者必须从大量移动记录中找出行为变化。

</details>

## 贡献练习　完成 PR 并回应一次评审

把八章成果收在一个私人练习目录。00–03 用于说明选题、复现与定位，04 是实际补丁，05 列出影响范围，06–07 提供测量练习。写 PR 时只取和这次补丁直接相关的材料。

```text
Title
Problem / reproduction
Change and scope
Validation (commands, observed failure, passing runs)
Limitations / remaining checks
Review comment → revision → recheck
```

**模拟评审意见**　“计数已经检查了，为什么还要查成员？三槽时为什么没有换掉 2？请去掉解码提速的说法，并说明你实际运行了哪些测试。”

先独立回答，再修改 PR 草稿。附修订前后各一句和复查结果。

<details><summary>参考 PR 与回复</summary>

**docs: verify cache contents after round B**

B 轮只核对计数时，即使把两槽结果显示为 [2, 3]，命中和准入计数仍可正确。增加成员检查后，错误会在 B 轮直接暴露。三槽时还有空位，3 可以直接进入，预期保留 [1, 2, 3]。

参考验证记录：临时注入错误后出现 `B: expected [1, 3], got [2, 3]`。移除错误后分别运行（macOS 和 Linux 将 `python` 换成 `python3`） `python cache_walk.py --slots 2` 和 `python cache_walk.py --slots 3`，两次均通过。仅验证教学脚本，未测试原生 CPU、CUDA 或 macOS 引擎。请用自己的运行结果替换参考记录。

参考回复：“已补充计数相同但成员错误的反例，并列出两种容量的输出。原稿中的‘提升解码速度’已改成‘在 B 轮定位成员错误’。重新运行了两个容量的自检，未修改引擎。”

</details>

- [ ] 我交付了原始记录、汇总、结论和不能确认的事项。
- [ ] 补丁只解决一件事，标题、复现、测试和未覆盖范围齐全。
- [ ] 我依据评审意见修订了草稿，并重新检查了补丁与结果。

[查看全套验证记录](../verification.md)

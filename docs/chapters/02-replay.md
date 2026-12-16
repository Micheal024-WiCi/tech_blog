<!-- SPDX-License-Identifier: Apache-2.0 -->
[课程首页](../index.md)

# 留下一次可重放的请求

<!-- lesson answer=2 -->
### 把网页的一次点击拆成三封短消息

API 是程序之间约好的问答方式。127.0.0.1 指你这台电脑，8080 是找到服务的端口。路径告诉服务你想做什么。读下面这组简写，GET 查询信息，POST 递交问题。

模型把文字切成叫 token 的小段。一次实测只显示一个数字，服务却报告生成了 2 个 token。用量还要看接口记录，数屏幕上的字会算错。

```text
GET  /health                → ok
GET  /v1/models             → id = Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf
POST /v1/chat/completions   → 5  (36 in, 2 out)
```

**服务已就绪，程序却把模型名简写成 Qwen4。先比对哪一项？**

- 显卡占用率
- 模型列表的 id 与请求的 model

<details><summary>先猜一次，再看解释</summary>

抄回完整 ID，其他字段保持原样。这样才知道改动的是哪一步。离线只能确认字符串不同，服务会怎样回应仍要实测。

</details>

<!-- investigate -->
### 把三层模型缩成九个数字

阅读下面的测试。每层取一位专家，三组权重叫 gate、up、down。先照原例用四层，再去掉一个小层。三层共九组，八组各 36864 字节，仅一层的 down 为 45056。固定每层专家数，稍后只改变取整方式。

[test_routing_estimate.py · _experts](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/tests/test_routing_estimate.py#L58-L82)

```python
gate = up = (("Q4_K", 3, 36864),)
down = (("Q4_K", 2, 36864), ("Q5_K", 1, 45056))
```

三元组依次给出格式名、层数、每组字节数。每个角色的层数之和都要等于 3。这里给估算函数提供元数据，完全不读取权重内容。

<a id="c02-kernel"></a>

### 两个 token 用到同一位专家，能省下什么？

把请求中的两个输入 token 放在同一批、同一层来看。两边都能通过 Top-K 选出专家。在 InferSSD 的多行共享路径上，重复出现的专家可以共用一份权重请求。切换第二行，看看少了几份请求。

<!-- routes-demo -->

本例假设同一层同时处理两行输入。权重请求按不同的专家编号统计。一次权重请求可能命中缓存，也可能拆成多次读取。

<details><summary>为什么保留四条路由？</summary>

假设模型正在续写一句话。一个 token 是模型处理的一小段文本。到了混合专家层，路由器给一组小网络打分。每个小网络就是一个专家。假设这一层按分数选前两名，称为 Top-2。

取专家 7 和 3。假设它们在某一维的输出分别是 4 和 8，最后按 0.75 和 0.25 加权。这一维得到 0.75 × 4 + 0.25 × 8 = 5。这里的 5 只是向量中的一个数，还要经过后续计算才能生成下一个 token。

[llama.cpp · Top-K](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-graph.cpp#L2541-L2556) · [InferSSD · Top-K](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/src/llama-graph.cpp#L2291-L2323)

**再来一个 token，选中 7 和 9。两行输入一共要做几次专家计算，需要几份不同的专家权重？**

四条路由，三份不同的权重。InferSSD 的多行共享路径可以把两次对 7 的需求合成一份权重请求。两个 token 的输入不同，各自仍要算一次。缓存命中、分块和对齐还会改变实际读盘量。

[InferSSD · requests / routes](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L4508-L4549) → [Σ](https://github.com/wici-ai/inferssd/blob/ad6ceedb7980bf7e413bdcde2671e575d7098f73/engine/ggml/src/ggml-cpu/ssd/cpu-sink.cpp#L6095-L6126)

</details>

<!-- journal -->
### 你的贡献笔记

写一条能让别人看到同一现象的最短操作，去掉私人输入和路径。

写出三层输入和四层对照，解释为什么不必下载 GGUF。
<!-- /lesson -->

浏览器能聊天，同事的程序却一直等不到回答。你会把整段聊天历史发给他，还是交给他一个只问加法题的请求？一份小到能直接重放的记录，能让两个人先确认自己连的是同一个服务。

> **本章任务**　沿用第 01 章的问题，查询模型 ID、保存请求和回复，并把计时范围写清楚。需要正在运行的本地服务和 Python 3.12；也可以直接分析下方的实测文件。

## 1　先确认请求发给谁

如果第 01 章已停服，先按本地双分片方式启动。在另一个终端窗口的任意目录执行，以下检查不下载模型。

<!-- os:win -->

**Windows · PowerShell**

```powershell
$base = 'http://127.0.0.1:8080'
(Invoke-RestMethod "$base/health").status
(Invoke-RestMethod "$base/v1/models").data | Select-Object id
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
base=http://127.0.0.1:8080
curl -fsS "$base/health"
echo
curl -fsS "$base/v1/models"
echo
```

<!-- endos -->

在返回内容中先找 `status` 的值 `ok`，再看到模型 ID。界面会把文件名排成更易读的标签。请求中的 `model` 应使用接口返回的原值，保留大小写、下划线和分片后缀。若端口有变，两处都要改。

## 2　把网页操作缩成一条消息

下载 [replay.py](../../examples/replay.py)，在脚本所在目录打开终端。仓库用户可进入 `examples`。脚本只访问本机，发送固定的公开问题，不读取浏览器聊天记录。

<!-- os:win -->

**Windows · PowerShell**

```powershell
python replay.py --port 8080 --out trial-01.json
Get-Content -Raw -Encoding UTF8 trial-01.json
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
python3 replay.py --port 8080 --out trial-01.json
python3 -m json.tool --no-ensure-ascii trial-01.json
```

<!-- endos -->

它依次查询健康状态和模型列表，确认列表中只有一个符合本课命名的模型，再向 `/v1/chat/completions` 发送下面的 JSON。若你使用模型别名，先手动确认模型来源，再在自己的副本中调整名称判断。不要靠删除所有检查来排障。

```json
{
  "model": "Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf",
  "messages": [{"role": "user", "content": "只回答数字，2 加 3 等于几？"}],
  "temperature": 0, "max_tokens": 64, "stream": false,
  "chat_template_kwargs": {"enable_thinking": false}
}
```

这里限制最多生成 64 个 token，关闭流式输出，按这份模型模板请求关闭思考。`temperature` 设为 0 便于对照。不同模板可能不识别同一组选项。再次运行时换用 `trial-02.json`，脚本拒绝覆盖已有结果。

## 3　检查记录够不够重放

打开[本地实测记录](../../examples/replay-example.json)。没有服务时，下载后在所在目录执行以下命令，把第 2 步的请求和记录中的 `request` 逐项比较。

<!-- os:win -->

**Windows · PowerShell**

```powershell
$r = Get-Content -Raw -Encoding UTF8 replay-example.json | ConvertFrom-Json
$r.request.messages
$r.answer
$r.usage
$r.elapsed_s
```

<!-- endos -->

<!-- os:mac linux -->

**macOS / Linux · 终端**

```sh
python3 -m json.tool --no-ensure-ascii replay-example.json
```

<!-- endos -->

| 看到什么 | 可以判断什么 |
| --- | --- |
| 最终正文 5 | 得到一次完整且符合要求的回复 |
| 输入 36、输出 2 个 token | 接口报告的用量。可见字符数与 token 数不一定相同 |
| elapsed_s 为 7.293 | 从发出聊天请求到收完并解析响应的客户端耗时，未包含前两次查询 |

只拿到最终响应，无法知道第一个 token 在第几秒到达。也不能用 2 除以 7.293 来代表稳定生成速度。计时前是否已有缓存、机器上有没有别的负载，也没有在这份 JSON 中记录。

## 4　从失败位置判断问题归属

| 最早失败的步骤 | 先做什么 | 何时值得继续追踪 |
| --- | --- | --- |
| 连接失败或健康检查返回 503 | 核对端口，等启动日志显示就绪 | 同一实例启动结束仍无法通过检查 |
| 健康通过，脚本提示预期模型不符 | 比较实际 ID、别名和服务端口 | 正确模型被课程脚本的命名限制挡住，应定位到脚本 |
| 请求返回 4xx | 核对路径、JSON、模型名与服务版本 | 用列表原值及最少字段仍能重现，保留脱敏错误摘要 |
| 输出文件已存在 | 改用新的输出名 | 本地文件保护发生在发送请求之前 |

**自测**　把客户端的模型字符串改错后，一定会得到 404 吗？

<details><summary>展开答案</summary>

不能预先认定状态码。不同服务可能拒绝、忽略或映射这个字段。比较请求值、模型列表与实际响应，注明是客户端预检查失败，还是服务端真的返回了错误。

</details>

## 贡献练习　把反馈缩成最小复现

沿用上章的反馈，补上一个别人能独立运行的请求。若研究分片显示问题，只需要健康检查、模型列表和文件清单；聊天请求作为确认服务可用的对照。

1. 复制实测记录到私人练习目录，保留原件。在副本中仅把 `request.model` 改成 `Qwen4`，对照原始 ID，标出差异。离线练习只比较字符串，不能虚构 HTTP 响应。
2. 写出最短步骤、预期、实际和最早出现差异的位置。从“调用方配置、文档说明、引擎行为、证据不足”中选一项，说明依据。
3. 分享前删除个人路径、主机标识、凭证、运行 ID 和私人对话。把端口写成可替换参数。写明系统版本、终端和 Python 版本，让使用另一系统的人也能检查相同的 JSON 字段。保留版本、量化与复现所需的非敏感字段。

<details><summary>参考归类</summary>

样例中的副本把完整 ID 缩写了，差异出现在请求发出之前。先改调用方配置。模型列表只显示入口文件名属于另一个观察，单独把它记在第 01 章反馈里。

</details>

- [ ] 我能说明请求在哪个环节开始计时。
- [ ] 我保留了只改变一个字段的对照和可重放的输入。
- [ ] 我区分了实测、离线比较和推测，并检查过隐私信息。

[下一章 · 从路由到文件](03-routing.md)

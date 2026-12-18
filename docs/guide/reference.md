<!-- SPDX-License-Identifier: Apache-2.0 -->
# 命令与接口速查

先用本机帮助核实当前版本的选项。遇到差异，在问题记录里附上版本、系统和实际参数。

```console
inferssd --version
inferssd serve --help
inferssd cli --help
```

## 模型和服务参数

| CLI | 用途 |
| --- | --- |
| `-hf` | 从 Hugging Face 下载或复用指定模型与量化版本 |
| `-m` | 加载本地 GGUF，多片模型指定第一片 |
| `--model-dir` | 指定下载目录，先核对目标卷空间 |
| `--port` | 修改服务端口，客户端和探测命令同步更新 |

[完整命令示例](../chapters/01-first-chat.md#c01-2) · [引擎配置](https://github.com/wici-ai/inferssd/blob/main/docs/reference/configuration.md)

## 常用请求

| HTTP | 检查项 |
| --- | --- |
| `GET /health` | status 是否为 ok |
| `GET /v1/models` | 复制 data 中的 id，保留大小写和分片后缀 |
| `POST /v1/chat/completions` | 非流式请求查看 choices 和 usage |

[调用本地 API](api.md) · [服务日志](https://github.com/wici-ai/inferssd/blob/main/docs/reference/server-log.md)

## 原始资料与版本

模型兼容性查当前清单。追踪一次实验时使用章节中的固定提交。对外分享测试前请去除令牌、本机路径和私人对话。

[模型兼容性](https://github.com/wici-ai/inferssd/blob/main/docs/models/compatibility.md) · [版本发布](https://github.com/wici-ai/inferssd/releases) · [引擎架构](https://github.com/wici-ai/inferssd/blob/main/docs/architecture/overview.md) · [遥测字段](https://github.com/wici-ai/inferssd/blob/main/docs/reference/telemetry.md)

[术语速查](../index.md#home-3) · [验证记录](../verification.md) · [如何贡献教程](../contributing/index.md)

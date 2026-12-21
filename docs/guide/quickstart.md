<!-- SPDX-License-Identifier: Apache-2.0 -->
# 第一次用 InferSSD

InferSSD 在 llama.cpp 的基础上，让部分专家权重留在 SSD 上。运行混合专家模型时，每一步只用到其中一部分。这样，即使模型文件比内存大，也有机会在本机运行。

## 先选一个能马上完成的目标

没有模型也能开始。拿四张纸模拟专家，再用两槽和三槽重放同一组请求。试着找出多一个位置究竟在哪一轮省了读取。

<!-- first-read-demo -->

[四张纸实验](../chapters/00-readiness.md#c00-start) · [缓存推演](../chapters/04-cache-miss.md#c04-start)

## 想先聊一句

macOS 和 Windows 用户可以安装 WiCi Infer，选择并下载一个适合设备的模型，加载后打开 Local Assistant。Linux 用户或需要 API 的读者可以直接走命令行路线。

[WiCi Infer](https://wici.ai/wici-infer) · [Local Assistant](../agents/local-assistant.md) · [安装与首次启动](install.md)

只想试通命令行时，可在安装页选约 105 MB 的 SmolLM2，按那里的英文测试句验证。下方加法题使用课程模型 Qwen4。

```text
只回答数字，2 加 3 等于几？
```
看到 5 后，在引擎日志里核对这次请求的时间和模型。答案正确只能验证对话，日志才能帮你确认是哪台服务接到了请求。

## 想从使用走到贡献

先重放一次请求，记录预期和实际，再用源码测试复核一个边界。最后用同一份证据写草稿，已解决的问题留作学习笔记。

[重放请求](../chapters/02-replay.md#c02-2) · [源码研究](../chapters/00-readiness.md#c00-source) · [整理 PR 草稿](../chapters/07-contribution.md#c07-journal)

[图片与视频](media.md) · [图片识别](image-read.md) · [视频理解](video-read.md) · [图片生成](image-gen.md) · [视频生成](video-gen.md)

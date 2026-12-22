<!-- SPDX-License-Identifier: Apache-2.0 -->
# 模型、对话与客户端

从同一个模型开始，按使用场景选择入口。只想试一句用终端，想连续对话用网页，需要让工具调用模型就保留服务并接入客户端。

## 从 Hugging Face 或本地加载

终端对话可用下方命令。首次运行会下载权重。不要与同一模型的网页服务同时启动，避免重复占用内存。

```console
inferssd cli -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M
```

已有分片时，把同一量化版本的所有分片放在一个目录。进入这个目录，指定第一片启动服务。模型列表只显示一个 ID 时也不要删除第二片。

```console
inferssd serve -m "Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf" --port 8080
```

[模型目录与分片检查](../chapters/01-first-chat.md#c01-2) · [已测试的 GGUF](https://github.com/wici-ai/inferssd#models)

## 让常用助手访问本机模型

桌面端先在 Local Assistant 测试，再按应用卡片连接。手动配置 OpenAI 兼容客户端时，将下方地址填入 Base URL，将模型列表返回的 id 原样填入模型栏。两种方式选一种。

```text
http://127.0.0.1:8080/v1
```

[模型列表](http://127.0.0.1:8080/v1/models) · [应用接入总览](../agents/index.md) · [调用本地 API](api.md)

## 验证和恢复

发送一句公开测试题，对照服务日志里的时间和模型。结束时先切回原提供方或关闭应用开关，再停止自己启动的服务。保留本机回环地址，避免把无认证接口暴露到网络。

## 用 AI 读懂课程

点击顶栏的「在 AI 中打开」。默认推荐 WiCi Infer，任务预览包含当前语言的题面。试读第 04 章时，先选零基础体验或源码研究，再选「带我实操」。

打开练习或 PR 作业时，可以先回答「先想一想」的问题，无需模型。需要提示时，加载一个模型，核对端口和预览，再点「获取本机提示」。可随时停止，最多等 45 秒。要继续对话，点「发送到本机完整对话」会立即提问。也可以复制任务，粘贴到空白对话。

使用桌面端时，复制任务到 Local Assistant 的新对话。使用 Linux 时，先启动 InferSSD CLI。若希望离线练习，请关闭助手的联网工具。需要使用云端服务时再选「其他助手」。

章节里的「用 AI 陪我学」与顶栏使用同一面板。点「选章与补充进度」可换路线或补充脱敏进度，手填内容只用于自己复制的任务。也可直接选「安装学习 Skill」。

[试读第 04 章](../chapters/04-cache-miss.md#c04-source) · [学习 Skill](https://github.com/Micheal024-WiCi/tech_blog/tree/main/skills/learn-inferssd)

[回到首页，自由选学 →](../index.md#home-1)

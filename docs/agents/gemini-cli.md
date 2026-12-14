<!-- SPDX-License-Identifier: Apache-2.0 -->
# Gemini CLI

WiCi Infer 面板标记为即将支持。目前可以先装 Gemini CLI，单独检查本机模型服务。

### 1　安装 Gemini CLI

安装 [Node.js](https://nodejs.org/)，再按 [Gemini CLI 快速开始](https://google-gemini.github.io/gemini-cli/docs/get-started/)运行以下命令。

```console
node --version
npm install -g @google/gemini-cli
gemini --version
```

### 2　检查启动与本机服务

在空目录执行 `gemini`，确认可以进入首次设置或交互页面。只验证安装时可以直接退出，无需填写云端密钥。

<!-- service -->

[启动服务与模型 ID 查询方法](index.md#本地服务准备)

### 3　确认接入状态

当前没有可验证的 WiCi Infer 开关步骤。即使 `gemini` 启动成功，两项测试也只表明客户端和引擎各自可用。若需立即使用终端连接本地模型，可以先按 Pi 页面部署。

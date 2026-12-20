<!-- SPDX-License-Identifier: Apache-2.0 -->
# 选择任务与准备环境

第一次尝试建议从图片识别开始。用一套权重就能做两项实验，先读图上的字，再看小球往哪边移动。

## 选择一条路线

| 任务 | 运行方式 | 权重下载量 | 验收目标 |
| --- | --- | --- | --- |
| [图片识别](image-read.md) | InferSSD + Qwen3-VL | 1.93 GB | 读出编号、颜色和数量 |
| [视频理解](video-read.md) | FFmpeg → InferSSD + Qwen3-VL | 沿用上一步 | 三帧顺序颠倒后，判断也应反转 |
| [图片生成](image-gen.md) | InferSSD → SD-Turbo | 1.97 GB | 检查苹果和绿叶 |
| [视频生成](video-gen.md) | Wan 2.1 · [独立运行](video-gen.md) | 4.73 GB | 黄鸭可辨认，水面有变化 |

只下载所选路线的文件。表中是磁盘上的权重大小，运行时还要留出内存、缓存和临时空间。先停掉自己开着的闲置模型，逐项测试。

## 准备工作目录

新建空目录，所有终端都在这里打开。下载下方脚本到目录根部。把各自包含可执行文件和配套库的目录命名为 infer 或 sd，权重放在 models 下。

[下载 media.py](../../examples/media.py) · [InferSSD 261218.696](https://github.com/wici-ai/inferssd/releases/tag/261218.696) · [stable-diffusion.cpp 83a4084](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1264-83a4084)

```text
media-lab/
  media.py
  infer/
    inferssd-server
  sd/
    sd-server
    sd-cli
  models/
```

识别和理解用 infer，图片生成需要 infer 和 sd，视频生成只用 sd。检查下载来源、文件校验值和许可证。Windows 保留 .exe 后缀。

以下记录来自 Windows x64、InferSSD 261218.696 与 stable-diffusion.cpp 83a4084 的本机测试。macOS 和 Linux 请选对应平台的包或按项目说明编译，核对参数后再运行。

## 安装示例依赖

在运行脚本的终端用 Python 3.12 建立虚拟环境。下文的 python 都指这个环境。PowerShell 若不允许激活，可直接用 ./.venv/Scripts/python.exe 替换 python。

**Windows · PowerShell**

```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
```

**macOS / Linux**

```sh
python3 -m venv .venv
. .venv/bin/activate
```

**Windows / macOS / Linux**

```console
python -m pip install "Pillow>=10.1" imageio-ffmpeg
python media.py --help
```

## 检查端口与退出

本例只用本机回环地址。先确认 18961 和 18962 未被占用。更换端口时同步修改脚本和启动命令。不要让脚本向陌生服务发送图片。

```console
python -c "import socket; a=socket.socket(); b=socket.socket(); a.bind(('127.0.0.1',18961)); b.bind(('127.0.0.1',18962)); print('OK')"
```

结束时在自己的服务窗口按 Ctrl+C。若内存告急或出现 ErrorDeviceLost，停止本次实验，保存日志并检查系统资源。换端口不会释放内存。

本实验关闭了聊天网页。使用「在 AI 中打开」时，复制任务或选择已有的聊天服务。不要把陪学端口改成 18961 或 18962。

[图片识别](image-read.md) · [视频理解](video-read.md) · [图片生成](image-gen.md) · [视频生成](video-gen.md)

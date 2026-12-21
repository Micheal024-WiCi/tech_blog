<!-- SPDX-License-Identifier: Apache-2.0 -->
# 图片识别

让 Qwen3-VL 读取一张图卡上的编号、圆的颜色和数量。三个字段单独核对，漏掉一个数字也要记下来。

[选择任务与准备环境](media.md) · [下载 media.py](../../examples/media.py)

## 配对模型和视觉投影

从同一仓库下载下面两个文件到 models。主模型负责回答，视觉投影把图片转换成模型能读的输入。不要混用其他模型的投影。

- [Qwen3-VL-2B-Instruct-Q4_K_M.gguf](https://huggingface.co/unsloth/Qwen3-VL-2B-Instruct-GGUF/blob/main/Qwen3-VL-2B-Instruct-Q4_K_M.gguf)
- [mmproj-F16.gguf](https://huggingface.co/unsloth/Qwen3-VL-2B-Instruct-GGUF/blob/main/mmproj-F16.gguf)

## 终端 A · 启动视觉服务

在工作目录运行原生服务，保持窗口打开。这里关闭了视觉投影的 GPU 卸载。检查健康状态和模型能力后再发图片。

```console
./infer/inferssd-server -m models/Qwen3-VL-2B-Instruct-Q4_K_M.gguf --mmproj models/mmproj-F16.gguf --host 127.0.0.1 --port 18961 -c 4096 -np 1 -ngl 0 -t 4 --no-mmproj-offload --no-warmup --no-webui --timeout 600
```

[/health](http://127.0.0.1:18961/health) · [/props](http://127.0.0.1:18961/props)

健康检查应返回 ok，属性中的 modalities.vision 应为 true。若为 false，检查端口、文件配对及启动日志中的 mmproj。

## 终端 B · 生成图卡并提问

在虚拟环境中运行第一条命令。脚本创建 chart.png，用 image_url 发送本机图片，再从 /v1/chat/completions 读取答案。重复测试用第二条命令。

```console
python media.py image
```

```console
python media.py image chart.png
```

## 核对三个字段

```text
K72 BLUE 3
```

用图片查看器打开图卡逐项比对。此前的 Windows 测试使用另一种字体，模型曾把 K72 读成 K2。提高分辨率后，一张图读对，另一张把 M39 读成 N39。关键编号请人工复核。

<div class="run-grid">
  <figure><img src="../assets/media/chart-a.png" width="512" height="384" loading="lazy" alt="图卡 A，K72 和三个蓝色圆"><figcaption><a download="chart-a.png" href="../assets/media/chart-a.png">下载输入图 A</a><p>模型漏读了数字 7</p><code>K2 BLUE 3</code></figcaption></figure>
  <figure><img src="../assets/media/chart-b.png" width="512" height="384" loading="lazy" alt="图卡 B，M39 和两个红色圆"><figcaption><a download="chart-b.png" href="../assets/media/chart-b.png">下载输入图 B</a><p>模型读对了三个字段</p><code>M39 RED 2</code></figcaption></figure>
</div>

保留终端 A 可以继续做视频实验。切换到生成任务前，先在终端 A 按 Ctrl+C。

[视频理解](video-read.md) · [调用本地 API](api.md)

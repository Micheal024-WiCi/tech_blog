<!-- SPDX-License-Identifier: Apache-2.0 -->
# 图片生成

用一句话生成带绿叶的红苹果。InferSSD 接收请求，转发给本机的 SD-Turbo。三个终端分别负责生成、转发和检查结果。

[选择任务与准备环境](media.md) · [下载 media.py](../../examples/media.py)

## 准备三个文件

先关闭上一节的视觉服务。以下文件放入 models。下载后将第二个文件改名为 taesd.safetensors，把第三个文件改名为 chat.gguf。

- [sd_turbo_q4_0.gguf](https://huggingface.co/samoudi/sd-turbo-gguf/blob/main/sd_turbo_q4_0.gguf)
- [diffusion_pytorch_model.safetensors](https://huggingface.co/madebyollin/taesd/blob/main/diffusion_pytorch_model.safetensors) → taesd.safetensors
- [SmolLM2-135M-Instruct.Q4_K_M.gguf](https://huggingface.co/QuantFactory/SmolLM2-135M-Instruct-GGUF/blob/main/SmolLM2-135M-Instruct.Q4_K_M.gguf) → chat.gguf

小型文本模型供 InferSSD 启动。绘图由 SD-Turbo 完成。这里选用完整 TAESD，单独下载解码器会缺少编码器权重。

## 终端 A · 启动绘图后端

```console
./sd/sd-server --listen-ip 127.0.0.1 --listen-port 18962 -m models/sd_turbo_q4_0.gguf --taesd models/taesd.safetensors --steps 4 --cfg-scale 1 --sampling-method euler --scheduler simple --mmap -t 4 -s 42 --no-media-view
```

确认日志显示服务已监听 18962，再开下一个终端。

## 终端 B · 连接 InferSSD

```console
./infer/inferssd-server -m models/chat.gguf --host 127.0.0.1 --port 18961 --image-gen-url http://127.0.0.1:18962 -c 1024 -np 1 -ngl 0 -t 4 --no-webui --no-warmup --timeout 600
```

参数填写后端根地址。InferSSD 会添加 /v1/images/generations，重复添加路径会导致请求失败。

## 终端 C · 保存并打开图片

[/health](http://127.0.0.1:18961/health)

健康检查返回 ok 后，在虚拟环境运行下方命令。脚本向 18961 发送提示词，解码 b64_json，检查 PNG 尺寸并保存。再次运行前先移走旧文件。

```console
python media.py generate
```

```text
apple.png | PNG 512 x 512
```

打开图片检查苹果、绿叶和背景。本机四步样例能辨认苹果，仍有横纹。HTTP 200 只说明请求返回，画质要单独评估。

## 按返回码排查

| HTTP | 检查项 |
| --- | --- |
| 503 | 检查终端 B 的 --image-gen-url |
| 502 | 检查终端 A 是否退出或内存不足 |
| 500 | 查看后端日志，核对 TAESD 是否完整 |

结束时先在终端 B、再在终端 A 按 Ctrl+C。

[图片识别](image-read.md) · [视频生成](video-gen.md)

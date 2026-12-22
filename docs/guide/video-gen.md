<!-- SPDX-License-Identifier: Apache-2.0 -->
# 视频生成

让黄色橡皮鸭漂在蓝色水面上。Wan 2.1 生成连续画面，FFmpeg 把画面编码为 MP4。全程使用本地文件。

<figure class="run-preview">
  <video controls playsinline loop muted preload="none" width="224" height="144" poster="../assets/media/wan-first.png" src="../assets/media/wan-duck.mp4" aria-label="黄鸭生成实测，蓝色背景上的黄黑色块在移动"></video>
  <figcaption>
    <small>Wan 2.1 · T2V 1.3B</small>
    <h3>黄鸭短片 · 实测回放</h3>
    <p class="run-spec">224 × 144 · 8 fps · 1.625 s</p>
    <p>点击播放，观察黄色区域。色块在移动，但很难看出鸭子的轮廓。播放器会循环播放。</p>
    <a download="duck.mp4" href="../assets/media/wan-duck.mp4">下载实测 MP4</a>
  </figcaption>
</figure>

[选择任务与准备环境](media.md) · [下载 media.py](../../examples/media.py)

## 准备独立后端

在测试的 InferSSD 版本中，/v1/videos 和 /v1/videos/generations 均返回 404。本页直接运行 stable-diffusion.cpp 的 sd-cli。先停止自己启动的图片服务，释放内存。

把下面三个文件放在 models。它们依次负责生成、理解提示词和解码画面。

- [Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf](https://huggingface.co/off-grid-ai/Wan2.1-T2V-1.3B-GGUF/blob/main/Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf)
- [umt5-xxl-encoder-Q4_K_M.gguf](https://huggingface.co/city96/umt5-xxl-encoder-gguf/blob/main/umt5-xxl-encoder-Q4_K_M.gguf)
- [wan_2.1_vae.safetensors](https://huggingface.co/off-grid-ai/Video-Companions-GGUF/blob/main/wan_2.1_vae.safetensors)

## 生成 13 帧

在工作目录创建空的 frames 文件夹。若同名文件夹已存在，先将上次的结果另存，避免新旧帧混用。Windows 使用 PowerShell。

```console
mkdir frames
```

```console
./sd/sd-cli -M vid_gen --diffusion-model models/Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf --t5xxl models/umt5-xxl-encoder-Q4_K_M.gguf --vae models/wan_2.1_vae.safetensors -p "Close-up of a single yellow rubber duck floating and gently bobbing on blue water. Small circular ripples move across the water. Bright daylight, realistic photography, stationary camera." -n "blurry, low quality, still frame, text, watermark, duplicate, distorted" -W 224 -H 144 --video-frames 13 --fps 8 --steps 14 --cfg-scale 5 --sampling-method euler --flow-shift 3 --seed 42 --rng cpu --mmap --disable-prefetch --vae-tiling -t 3 -o "frames/frame_%03d.png"
```

等进程正常退出并确认 frame_000.png 到 frame_012.png 都存在。采样结束后还要解码和写盘。若缺帧，先检查权重路径、可用内存和磁盘空间。

## 合成并回放

在虚拟环境运行下方命令。脚本检查每张图的尺寸，编码后再解码 MP4。若已有 duck.mp4，先把它移走。

```console
python media.py pack
```

```text
duck.mp4 | 13 frames, 8 fps, 1.625 s
```

除了检查 224 × 144 的画面和时长，还要观察黄鸭轮廓是否稳定、水面是否在动。不同帧的数量只能帮助发现重复画面。

<figure class="run-strip">
  <img src="../assets/media/wan-frames.png" width="896" height="144" loading="lazy" alt="同一短片的四个时刻，黄色区域在蓝色背景中变形">
  <figcaption><a href="../assets/media/wan-frames.png" target="_blank" rel="noopener noreferrer">查看第 1、5、9、13 帧</a></figcaption>
</figure>

## 怎样记录一次失败

本机 CPU 实测从启动到写完帧约 531 秒。13 帧各不相同，但黄鸭很难辨认。小尺寸实验验证了文件生成流程，画质未通过。记录模型版本、种子、尺寸、步数和失败现象，再只改一个参数复测。

[视频理解](video-read.md) · [保存复现记录](../chapters/02-replay.md#c02-2)

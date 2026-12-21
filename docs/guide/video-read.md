<!-- SPDX-License-Identifier: Apache-2.0 -->
# 视频理解

同一个红球，倒放后往哪边移动？让模型看三帧，再反转顺序提问，排除只猜一个方向的情况。

[选择任务与准备环境](media.md) · [下载 media.py](../../examples/media.py)

## 复用视觉服务

先按图片识别页在终端 A 启动 Qwen3-VL。若 18961 已加载这套模型且视觉功能开启，直接复用。无需再下载视频模型。

[启动视觉服务](image-read.md#image-read-2) · [/props](http://127.0.0.1:18961/props)

实测版本接收 video_url 时返回 HTTP 400。脚本用 FFmpeg 在本机解码 MP4，按顺序把三张图片放进同一条消息。这个实验只检查画面顺序，不处理声音。

## 终端 B · 正放与倒放

脚本生成一段 3 秒、每秒 8 帧的临时视频，取第 1、13、24 帧。两次问题相同，第二次反转三帧的顺序。

```console
python media.py video
python media.py video --reverse
```

```text
RIGHT
LEFT
```

两次都答对才通过。若两次答案相同，先查看三帧位置和提交顺序。看对方向也不能证明模型可以直接处理整段视频。

下方是实测用的两段输入视频。先播放，再对照 Qwen3-VL 看过三帧后的原答。

<div class="run-grid">
  <figure>
    <video controls playsinline muted preload="none" width="384" height="256" poster="../assets/media/motion-a.png" src="../assets/media/motion-a.mp4" aria-label="输入视频 A，红球从左向右移动"></video>
    <figcaption><a download="motion-a.mp4" href="../assets/media/motion-a.mp4">下载输入视频 A</a> · <code>RIGHT</code></figcaption>
  </figure>
  <figure>
    <video controls playsinline muted preload="none" width="384" height="256" poster="../assets/media/motion-b.png" src="../assets/media/motion-b.mp4" aria-label="输入视频 B，红球从右向左移动"></video>
    <figcaption><a download="motion-b.mp4" href="../assets/media/motion-b.mp4">下载输入视频 B</a> · <code>LEFT</code></figcaption>
  </figure>
</div>

## 换成本机短片

把至少 24 帧的红球横移视频保存为 ball.mp4。换题材时也要修改脚本里的英文问题。帧号固定，长视频需要重新选帧。

```console
python media.py video ball.mp4
```

记录起止位置、帧号和两次回答。完成后回到终端 A 按 Ctrl+C。想让模型生成新视频，请看独立运行的 Wan 实验。

[图片识别](image-read.md) · [视频生成](video-gen.md)

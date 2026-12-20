<!-- SPDX-License-Identifier: Apache-2.0 -->
# 调用本地 API

保持服务运行，在第二个终端按顺序检查就绪状态、模型列表和生成结果。以下命令只访问本机，预期只有一个已加载的模型。

## 检查服务和模型 ID

**Windows · PowerShell**

```powershell
$base = 'http://127.0.0.1:8080'
Invoke-RestMethod "$base/health"
(Invoke-RestMethod "$base/v1/models").data.id
```

**macOS / Linux**

```sh
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/v1/models
```

## 发送一条可重放的请求

将下面的代码保存为 ask.py。它从列表读取真实 ID，关闭流式输出，打印回复和用量。Windows 运行 python ask.py，macOS 和 Linux 运行 python3 ask.py。

```python
import json
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8080/v1"
with urlopen(base + "/models", timeout=10) as response:
    model, = json.load(response)["data"]
body = {"model": model["id"], "stream": False,
        "messages": [{"role": "user", "content": "2 + 3 = ? Reply with one digit."}],
        "temperature": 0, "max_tokens": 64,
        "chat_template_kwargs": {"enable_thinking": False}}
request = Request(base + "/chat/completions", json.dumps(body).encode(),
                  {"Content-Type": "application/json"})
with urlopen(request, timeout=180) as response:
    result = json.load(response)
print(result["choices"][0]["message"]["content"])
print(result.get("usage"))
```

## 判断请求是否成功

预期看到 5 和用量记录。一个可见数字可能对应多个 token。若列表为空或有多个条目，先确认要用的服务与模型。保留模型 ID、时间、请求和脱敏后的结果。

[保存复现记录](../chapters/02-replay.md#c02-2) · [常见问题](troubleshooting.md)

[图片与视频](media.md) · [图片识别](image-read.md) · [视频理解](video-read.md) · [图片生成](image-gen.md) · [视频生成](video-gen.md)

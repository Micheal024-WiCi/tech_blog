<!-- SPDX-License-Identifier: Apache-2.0 -->
# 常见问题与排查

沿着安装、文件、服务、客户端的顺序检查。每次只改一个条件，重新运行上一步失败的检查。

## 找不到命令或磁盘空间不足

安装后新窗口找不到命令时，先在当前窗口恢复路径。下载中断时核对目标盘的可用空间，换盘可以用 --model-dir 指向另一块 SSD。

[检查设备](../chapters/01-first-chat.md#c01-1) · [模型目录与分片检查](../chapters/01-first-chat.md#c01-2)

**Windows · PowerShell**

看到 Installed 后出现 “The system cannot find the path specified.” 或“系统找不到指定的路径”，先检查含中文的安装路径。执行下方整段可在当前窗口直接调用内核。新开窗口需要再执行一次。自定义安装时核对第一行的安装目录。

```powershell
$root = if ($env:INFERSSD_HOME) { $env:INFERSSD_HOME } else { Join-Path $env:LOCALAPPDATA 'inferssd' }
$bin = Join-Path $root 'current\bin'
$resources = Join-Path $root 'current\engine-resources.json'
if (!(Test-Path -LiteralPath "$bin\inferssd.exe") -or !(Test-Path -LiteralPath $resources)) {
    throw 'Check the installation directory.'
}
$env:INFERSSD_RESOURCES = $resources
$env:Path = "$bin;$env:Path"
Get-Command inferssd
inferssd --version
```

**macOS / Linux · 终端**

```sh
export PATH="$HOME/.local/bin:$PATH"
inferssd --version
```

## 无法创建虚拟环境

`python -m venv .venv` 报 `ensurepip` 失败，或 `python` 打开 Microsoft Store，说明当前终端没有可用的 Python 3.12。Windows 可先运行下方命令安装，装完重开终端再执行第 01 章的虚拟环境步骤。安装包自带的 `current\python` 没有 pip，不能代替系统 Python。

**Windows · PowerShell**

```powershell
winget install -e --id Python.Python.3.12
python --version
```

[第 01 章源码测试](../chapters/01-first-chat.md)

## 服务连不上或启动失败

下载时看到 0/2，表示两片都还没下完。检查窗口 A 的下载目录、网络和可用空间，保留临时文件。网络恢复后在原目录重试相同的命令。若只想先验证安装，停止当前下载后可改用[小模型试用](install.md#install-2)。

| 窗口 A 或 B 的提示 | 下一步 |
| --- | --- |
| `inferssd-memprobe still not found` | Windows Vulkan 包可能缺少这项内存测量。若日志仍在继续，保留窗口 A，用健康检查和实际回复确认能否使用。 |
| `measuring the model's decode steps` | 首次运行正在测量模型。此时端口可能还没开放。等测量结束后重试检查，不要重复启动。 |
| `503` | 已经连到服务。若窗口 A 还在加载，稍后在 B 重试。若 A 已退出，先查看退出前的报错。 |

先看启动终端。若端口已占用，核实已有进程或换到 8081，并同步修改客户端。若资源预算未通过，先释放其他负载或选择更小的兼容模型。健康检查成功后再测试对话。

[检查服务](../chapters/01-first-chat.md#c01-3) · [资源检查](../chapters/00-readiness.md#c00-manual)

## 显卡没有被识别

Windows 安装器提示 `the CUDA package needs NVIDIA driver 576.57 or later here and this machine has 512.89`，或启动日志出现 `GPUs unknown: nvidia-smi failed` 和 `Failed to initialize NVML`，说明这次没有用上 NVIDIA 显卡。安装器会改装 Vulkan 包，服务仍可能通过 Vulkan 或 CPU 运行。

先记录当前驱动和查看方式：

**Windows · PowerShell**

```powershell
nvidia-smi --query-gpu=driver_version --format=csv,noheader
```

命令同样报 `Failed to initialize NVML` 时，先到 NVIDIA 官网把驱动更新到 576.57 或更高版本，重启后重开终端，再运行第 01 章的安装命令。安装器会重新选择 CUDA 包；`inferssd --version` 不变不代表包没有更换。更新后仍无法初始化时，保留报错并标注“GPU 未确认”，不要把 Vulkan 或 CPU 的结果写成 CUDA 验证。

## 网页能聊但助手不响应

先在同一台机器重放最短 API 请求。成功时核对客户端协议、端口和模型 ID，检查是否重复拼接了 /v1。若助手在容器或另一台机器里，127.0.0.1 指的是助手自己的环境。

[调用本地 API](api.md) · [应用接入总览](../agents/index.md) · [反馈前先查重](https://github.com/wici-ai/inferssd/issues)

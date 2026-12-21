<!-- SPDX-License-Identifier: Apache-2.0 -->
# 常见问题与排查

沿着安装、文件、服务、客户端的顺序检查。每次只改一个条件，重新运行上一步失败的检查。

## 找不到命令或磁盘空间不足

重开终端，按安装器提示核对 PATH。下载中断先看模型目录所在的盘。空间不足时用 --model-dir 指向有余量的 SSD，确认分片都在同一目录。

[检查设备](../chapters/01-first-chat.md#c01-1) · [模型目录与分片检查](../chapters/01-first-chat.md#c01-2)

**Windows · PowerShell**

官方安装器提示成功，但重开终端后仍找不到命令，或路径含中文时启动器报找不到路径，可以让当前窗口直接使用已安装的程序。自定义安装时把第一行指向安装目录。先确认版本再继续，关闭窗口后需要重新设置。

```powershell
$root = if ($env:INFERSSD_HOME) { $env:INFERSSD_HOME } else { Join-Path $env:LOCALAPPDATA 'inferssd' }
$bin = Join-Path $root 'current\bin'
$resources = Join-Path $root 'current\engine-resources.json'
if (!(Test-Path (Join-Path $bin 'inferssd.exe')) -or !(Test-Path $resources)) {
    throw 'Check the installation directory.'
}
$env:INFERSSD_RESOURCES = $resources
$env:Path = "$bin;$env:Path"
Get-Command inferssd
inferssd --version
```

## 服务连不上或启动失败

先看启动终端。若端口已占用，核实已有进程或换到 8081，并同步修改客户端。若资源预算未通过，先释放其他负载或选择更小的兼容模型。健康检查成功后再测试对话。

[检查服务](../chapters/01-first-chat.md#c01-3) · [资源检查](../chapters/00-readiness.md#c00-manual)

## 网页能聊但助手不响应

先在同一台机器重放最短 API 请求。成功时核对客户端协议、端口和模型 ID，检查是否重复拼接了 /v1。若助手在容器或另一台机器里，127.0.0.1 指的是助手自己的环境。

[调用本地 API](api.md) · [应用接入总览](../agents/index.md) · [反馈前先查重](https://github.com/wici-ai/inferssd/issues)

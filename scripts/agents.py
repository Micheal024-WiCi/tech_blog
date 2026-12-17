# SPDX-License-Identifier: Apache-2.0
"""Build the offline agent index and per-client guides from docs/agents."""
import base64
import re

# IDs and icon windows on the original, unmodified WiCi Infer panel.
CLIENTS = [
    ("local-assistant", "Local Assistant", 177, 233, 112, "内置"),
    ("claude-code", "Claude Code (CLI)", 1108, 239, 112, "AI Coding"),
    ("chatgpt", "ChatGPT", 2025, 233, 90, "AI Agent"),
    ("claude-desktop", "Claude Desktop", 149, 698, 66, "AI Coding"),
    ("grok-build", "Grok Build", 837, 698, 60, "AI Coding"),
    ("opencode", "OpenCode", 1530, 698, 60, "AI Coding"),
    ("openclaw", "OpenClaw", 2223, 698, 59, "AI Agent"),
    ("hermes", "Hermes", 145, 890, 58, "AI Agent"),
    ("pi", "Pi", 837, 890, 42, "AI Coding"),
    ("minimax-code", "MiniMax Code", 1530, 890, 60, "AI Coding"),
    ("kimi-code", "Kimi Code", 2223, 890, 58, "AI Coding"),
    ("deepseek-harness", "DeepSeek Harness", 144, 1082, 60, "AI Coding"),
    ("oh-my-pi", "Oh My Pi", 837, 1082, 60, "AI Coding"),
    ("gemini-cli", "Gemini CLI", 1530, 1082, 60, "即将支持"),
    ("antigravity", "Antigravity", 2223, 1082, 60, "即将支持"),
    ("cursor", "Cursor", 144, 1274, 60, "即将支持"),
]


def build_agents(root, d, md, link, block):
    def render(text):
        value = re.sub(r'href="([^"]+)"', link, md.render(text))
        value = re.sub(r'<pre><code(?: class="language-(\w+)")?>(.*?)</code></pre>', block, value, flags=re.S)
        value = re.sub(r'<!-- os:([a-z ]+) -->',r'<div class="platform-note" data-platform="\1">',value)
        value = value.replace('<!-- endos -->','</div>')
        value = value.replace('<h3>', '<h2>').replace('</h3>', '</h2>')
        return value.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')

    raw = (d/'agents/index.md').read_text('utf8').split('# Connect your agent\n', 1)[1].split('<!-- directory -->')[0]
    intro, *parts = re.split(r'^## (.+)\n', raw, flags=re.M)
    sections = dict(zip(parts[::2], parts[1::2]))
    desktop, cli, verify = [render(sections[key]) for key in list(sections)[:3]]
    service = '<details class="service"><summary>启动 InferSSD 并查询模型 ID</summary>'+render(sections['本地服务准备'])+'</details>'
    setup = service + '''<div class="model-setup">
        <label>本机模型 ID<input type="text" autocomplete="off" spellcheck="false" placeholder="粘贴 /v1/models 返回的 data[].id"></label>
        <small aria-live="polite">填写后自动替换本页示例中的 MODEL_ID。也可复制后手动替换。</small>
        </div><p>以下示例使用同机、无鉴权的 8080 服务。若改过端口，请同步修改地址。<code>local-only</code> 是占位值。先备份原配置，已有文件只合并新增字段。<code>~</code> 为用户主目录，Windows 可在资源管理器中打开 <code>%USERPROFILE%</code>。</p>'''
    src = base64.b64encode((d/'assets/agent-panel.png').read_bytes()).decode()
    art = f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><image id="panel-art" width="2871" height="1530" href="data:image/png;base64,{src}"/></defs></svg>'
    def icon(x,y,size):
        return f'<svg class="agenticon" aria-hidden="true" viewBox="{x-size/2} {y-size/2} {size} {size}"><use href="#panel-art"/></svg>'
    menu = [f'''<details id="agent-list" open>
        <summary><svg class="icon" aria-hidden="true"><use href="#apps"/></svg><span>Connect your agent</span><small>{len(CLIENTS)}</small></summary>
        <div class="subnav"><a href="#agents"><svg class="icon" aria-hidden="true"><use href="#apps"/></svg>接入总览</a>''']
    cards, guides = [], []
    for slug,name,x,y,width,kind in CLIENTS:
        mark = icon(x,y,width)
        soon = kind=='即将支持'
        badge = '<small>即将支持</small>' if soon else ('<small>内置</small>' if kind=='内置' else '')
        menu.append(f'<a href="#agent-{slug}">{mark}{name}{badge}</a>')
        cards.append(f'<a href="#agent-{slug}"><span class="app-name">{mark}{name}<i aria-hidden="true">›</i></span><small>{kind}</small></a>')
        raw_client = (d/'agents'/f'{slug}.md').read_text('utf8').split('\n# ',1)[1].split('\n',1)[1]
        content = render(re.sub(r'\[启动服务与模型 ID 查询方法\]\(index.md#本地服务准备\)', '', raw_client))
        content = content.replace('<!-- service -->', service).replace('<!-- setup -->', setup)
        content = content.replace('2B　手动连接 InferSSD', '2B　手动连接 InferSSD · macOS / Windows / Linux')
        content = content.replace('直接跳到第 3 步', f'直接<a href="#agent-{slug}-verify">跳到第 3 步</a>')
        content = content.replace('<h2>3　验证本地推理', f'<h2 id="agent-{slug}-verify">3　验证本地推理')
        content = content.replace('<p>', '<p class="intro">', 1)
        if slug in ('deepseek-harness', 'opencode', 'claude-code'):
            install = '<button type="button" class="ask-coach" data-coach="install" aria-haspopup="dialog">安装学习 Skill（可选）</button>'
            content = content.replace('</p>', '</p>' + install, 1)
        if not soon:
            content += '<details><summary>怎样排查连接问题？</summary>'+verify+'</details>'
        else:
            content += '<p><a href="#agents">查看其他接入方式 →</a></p>'
        guides.append(f'''<article class="agent-page" id="agent-{slug}" hidden>
          <a class="trail" href="#agents">← Connect your agent</a>
          <div class="agent-title">{mark}<div><small>{kind}</small><h1>{name}</h1></div></div>
          {content}<div class="bottom"><a href="#agents">全部 Agent</a><a href="#c02">验证本地 API →</a></div></article>''')
    menu.append('</div></details>')
    overview = f'''<article class="agent-page" id="agents" hidden>
       <h1>Connect your agent</h1>{render(intro)}
       <div class="app-filter">
         <label><svg class="icon" aria-hidden="true"><use href="#magnifier"/></svg>
           <input id="app-query" type="search" placeholder="搜索应用" aria-label="搜索应用" autocomplete="off">
         </label>
         <output id="app-count"></output>
       </div>
       <p id="no-apps" hidden>没有匹配结果，请尝试其他关键词。</p>
       <div class="agent-grid">{''.join(cards[:13])}</div>
       <h2 class="upcoming">即将支持</h2><div class="agent-grid later">{''.join(cards[13:])}</div>
       <details><summary>查看 WiCi Infer 应用面板示例</summary>
       <svg viewBox="0 0 2871 1530" width="100%" role="img" aria-label="WiCi Infer 应用接入示例"><use href="#panel-art"/></svg>
       <p>截图仅说明界面位置。已安装的应用与开关状态因设备而异。</p></details>
       <div data-platform="mac win"><h2>桌面端接入</h2>{desktop}</div>
       <h2>命令行与 Linux</h2>{cli}<h2>怎样确认连对了</h2>{verify}
       <div class="bottom"><a href="#c01">← 启动模型</a><a href="#c02">验证本地 API →</a></div></article>'''
    return ''.join(menu), art+overview+''.join(guides)

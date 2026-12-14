# SPDX-License-Identifier: Apache-2.0
"""Source links and chapter-specific contribution prompts for the reader."""
from html import escape
from urllib.parse import urlencode

REPO = 'https://github.com/Micheal024-WiCi/tech_blog'
ENGINE = 'https://github.com/wici-ai/inferssd'
SITE = 'https://micheal024-wici.github.io/tech_blog/'
TASKS = [
    ('整理一条选题记录', 'docs/chapters/00-readiness.md', '记录安装条件、已查过的讨论和仍然无法回答的问题。'),
    ('提交一份最小反馈', 'docs/chapters/01-first-chat.md', '写明系统、版本、复现步骤、期望结果与实际结果。'),
    ('给出可重放的请求', 'examples/replay.py', '在本地用同一输入复现，移除路径、密钥和对话记录。'),
    ('复核文件偏移示例', 'docs/chapters/03-routing.md', '独立计算偏移、窗口和有效字节，标明依据。'),
    ('补充一个失败用例', 'examples/cache_walk.py', '先展示错误成员会触发失败，再附两槽、三槽的通过记录。'),
    ('核实设备差异', 'docs/chapters/05-placement.md', '列出已测试的后端，明确推测与实测的边界。'),
    ('复核性能口径', 'examples/summarize.py', '固定输入和配置，提供原始计时及可重复的汇总。'),
    ('完成一轮模拟评审', 'examples/report.md', '交付补丁、复现步骤和评审回复。真实引擎修复另向 InferSSD 提交。'),
]


def chapter_links(index):
    title, path, check = TASKS[index]
    return f"""<div class="assignment"><strong>{title}</strong>
        <p>练习文件　<a href="{REPO}/blob/main/{path}"><code>{path}</code></a></p>
        <p>验收标准　{check}</p>
        <p>练习可在本地完成。发现真实问题后先查重，再向对应仓库提 PR。</p>
        <div class="links"><a href="{REPO}/issues">教程 Issues ↗</a>
        <a href="{REPO}/blob/main/.github/PULL_REQUEST_TEMPLATE.md">教程 PR 模板 ↗</a>
        <a href="{ENGINE}/issues">引擎 Issues ↗</a>
        <a href="{ENGINE}/blob/main/CONTRIBUTING.md">引擎贡献指南 ↗</a></div></div>"""


def page_links(slug, path):
    query = urlencode({'template': 'tutorial.md', 'title': f'[{path.split("/")[-1]}] ',
                       'body': f'教程页面 {SITE}#{slug}\n\n问题与复现步骤\n\n预期结果\n\n系统和版本（请先脱敏）\n'})
    return f"""<div class="page-links links">
        <button type="button" class="share">复制本页链接</button>
        <a href="{REPO}/edit/main/{path}">编辑此页 ↗</a>
        <a href="{REPO}/issues/new?{escape(query)}">反馈问题 ↗</a>
    </div>"""

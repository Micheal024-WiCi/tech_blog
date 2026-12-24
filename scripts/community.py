# SPDX-License-Identifier: Apache-2.0
"""Source links and chapter-specific contribution prompts for the reader."""
COURSE = 'Micheal024-WiCi/tech_blog'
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


PR_QUESTIONS = (
    '你准备验证哪个具体问题？先写下设备条件和查过的资料。',
    '别人照着哪一步做，会看到和你预期不同的结果？',
    '要重放一次请求，最少需要保留哪些字段？',
    '从层、专家和矩阵角色出发，你会先核对哪个文件区间？',
    '只改 cache_walk.py 的自检。B 轮请求 3、1 前缓存有 1、2。两槽和三槽的计数相同，能证明留下的成员正确吗？先预测两份列表，再设计失败用例，恢复后复测并自己写草稿。',
    '哪些记录能证明预填充和解码分别在哪个设备上执行？',
    '怎样用一个无效的时间窗口检查吞吐计算？',
    '评审问为什么还要核对成员。你会拿哪条失败记录作证？',
)


def chapter_links(index):
    title, path, check = TASKS[index]
    # The assignment belongs to the course. Link its published copy even offline.
    resource = (path.replace('examples/', 'exercises/') if path.startswith('examples/')
                else f'md/c{index:02}.md')
    return f"""<div class="assignment"><strong>{title}</strong>
        <span class="pr-question" hidden>{PR_QUESTIONS[index]}</span>
        <p>练习文件　<a href="{resource}" target="_blank" rel="noopener noreferrer"><code>{path}</code></a></p>
        <p>验收标准　{check}</p>
        <p>可在本地完成，也可向当前教程仓库提交结课作业 PR。若发现引擎异常，先单独复现、查重，再准备上游修复。</p>
        <div class="links"><button type="button" data-prepare-pr aria-haspopup="dialog">用 AI 准备 PR</button>
        <a href="{ENGINE}">InferSSD GitHub ↗</a>
        <a href="{ENGINE}/pulls">查找已有 PR ↗</a>
        <a href="{ENGINE}/issues">引擎 Issues ↗</a>
        <a href="{ENGINE}/blob/main/AGENTS.md">引擎贡献指南 ↗</a></div></div>"""


def page_links():
    return f"""<div class="page-links links">
        <button type="button" class="share">复制本页链接</button>
        <a href="{ENGINE}">InferSSD GitHub ↗</a>
        <a href="{ENGINE}/issues">引擎 Issues ↗</a>
    </div>"""

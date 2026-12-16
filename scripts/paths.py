# SPDX-License-Identifier: Apache-2.0
"""Render the two chapter openings and the learner's private contribution notes."""
import re

FIELDS = (
    '谁遇到了问题', '预期与实际', '最小复现', '原因与位置',
    '改动与范围', '验证与环境', '证据与局限', '评审与修订',
)
ROUTES = [('start', '零基础体验'), ('source', '源码研究')]
COMPARISONS = (
    (1, '先跟一个 token 走过一层'), (2, '选完专家，两边接下来做什么？'),
    (1, '先跟一个 token 走过一层'), (2, '选完专家，两边接下来做什么？'),
    (3, '哪些等待可以省下来？'), (4, 'GPU 算得快，为什么不全搬过去？'),
    (5, '怎样验证自己的电脑能否受益？'), (6, '从一个反例开始贡献'),
)
HINTS = (
    ('例如，第一次下载分片模型的人', '例如，维护缓存容量估算的人'),
    ('我以为会列出两片，实际只看到第一片的名字。', '在原有四层用例中，整除掩盖了什么？'),
    ('打开模型列表，对照本地两份文件名。', '仅改层数分布，固定各组大小。'),
    ('模型 ID 和文件清单容易混淆。找出首次出现 ID 的段落。', '定位估算函数和现有断言，核对取整方向。'),
    ('改写一句，引导读者保留两片、用第一片启动。', '用最小覆盖条件检查主机与 GPU 的平均值。'),
    ('复查后，读者能否说出要保留几个文件？', '记录原值、注入错误后的失败和恢复后的结果。'),
    ('仅凭界面名称无法判断实际磁盘读取。', '只验证估算，未测试真实设备吞吐。'),
    ('当前指南已解释两片同目录。若问题已解决，就记录答案位置。', '同一反例能否独立检出两种舍尾？如何复查？'),
)


def structure(raw, slug, md):
    """Keep the Markdown usable without scripts. Only enhance marked lessons."""
    lesson, manual = raw.split('<!-- /lesson -->', 1)
    answer = int(re.match(r'<!-- lesson answer=([12]) -->', lesson)[1])
    intro, rest = lesson.split('<!-- investigate -->')
    research, prompts = rest.split('<!-- journal -->')
    hint, prompt_a, prompt_b = md.render(prompts).strip().splitlines()
    novice = md.render(intro.split('-->', 1)[1])
    lead, options = novice.split('<ul>', 1)
    choices, explanation = options.split('</ul>', 1)
    choices = re.findall(r'<li>(.*?)</li>', choices)
    if len(choices) != 2:
        raise ValueError(f'Expected two answers in {slug}')
    buttons = ''.join(f'<button type="button" aria-pressed="false">{text}</button>' for text in choices)
    tabs = ''.join(f'<a href="#{slug}-{key}" data-route="{key}">{label}</a>' for key, label in ROUTES)
    number = int(slug[1:])
    section, topic = COMPARISONS[number]
    context = '<p>先选一个你真想解决的困惑。后面七章都可以围绕它写，框里的例子只供参考。</p>' if number == 0 else ''
    next_link = (f'<a class="next-path" href="#c{number+1:02}-start">下一章体验 →</a>'
                 if number < 7 else '<a href="#contribute-4">从笔记到真实 PR →</a>')
    actions = ('<a href="#c07-journal">整理 PR 草稿</a>' if number < 7 else
               '<button class="primary export" type="button">导出 PR 草稿 ↓</button>')
    draft = ''
    if number == 7:
        draft = '''<div class="draft">
          <label>PR 标题<input class="draft-title" autocomplete="off" placeholder="area: summary"></label>
          <p>通读笔记，只留下同一个问题的证据。对照目标仓库的模板补充实测和未覆盖项。导出不会提交到 GitHub。</p>
          <div class="review-notes"></div></div>'''
    quick = f'''<div class="lesson">
      <nav class="route-tabs" aria-label="学习路线">{tabs}</nav>
      <section class="path" id="{slug}-start" data-path="start">
        {lead}<div class="predict" data-answer="{answer}">{buttons}<output aria-live="polite"></output></div>
        {explanation}
      </section>
      <section class="path" id="{slug}-source" data-path="source" hidden>{md.render(research)}</section>
      <section id="{slug}-journal" class="journal">{hint}{context}
        <div data-prompt="start">{prompt_a}<small class="example" hidden>{HINTS[number][0]}</small></div>
        <div data-prompt="source" hidden>{prompt_b}<small class="example" hidden>{HINTS[number][1]}</small></div>
        <label><span class="field-name">{FIELDS[number]}</span><textarea rows="3" autocomplete="off"></textarea></label>
        <small>只在此浏览器保存，切换路线分别记录。请勿填写密钥或私人信息。</small>
        <output aria-live="polite"></output>{draft}
        <div class="note-actions">{actions}{next_link}</div>
      </section>
      <div class="lesson-footer">
        <a href="#{slug}-manual">本章完整实操 ↓</a>
        <a href="#{slug}-pr">进阶 PR 作业 ↓</a>
      </div>
      <a class="compare-link" href="#compare-{section}"><small>llama.cpp × InferSSD</small><span>{topic}</span></a>
    </div>'''
    return quick + f'<div class="manual-start" id="{slug}-manual"></div>' + md.render(manual)


def entrances():
    return '''<div class="entrance">
      <a href="#c00-start"><strong>零基础体验 →</strong><span>用四张纸模拟缓存。只需浏览器，跟着八道小实验写出第一份文档建议。</span></a>
      <a href="#c00-source"><strong>源码研究 →</strong><span>从已合并的 PR 追到真实函数。用 Python 抓住一字节的误差，无需显卡。</span></a>
      <a class="entry-compare" href="#compare"><strong>从 llama.cpp 到 InferSSD</strong><span>读懂两者的共同基础，试试把几个专家搬到 GPU 才划算。</span></a>
    </div>'''

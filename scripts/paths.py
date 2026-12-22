# SPDX-License-Identifier: Apache-2.0
"""Render the two chapter openings and the learner's private contribution notes."""
import re

FIELDS = (
    '谁遇到了问题', '预期与实际', '最小复现', '原因与位置',
    '改动与范围', '验证与环境', '证据与局限', '评审与修订',
)
ROUTES = [('start', '零基础体验'), ('source', '源码研究')]
# Keep previously shared comparison links pointing into the matching lesson.
LEGACY = {'c02': 'compare-1', 'c03': 'compare-2', 'c04': 'compare-3',
          'c05': 'compare-4', 'c06': 'compare-5', 'c07': 'compare-6'}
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
    research, rest = rest.split(f'<a id="{slug}-kernel"></a>')
    kernel, prompts = rest.split('<!-- journal -->')
    title, content = kernel.strip().split('\n', 1)
    if not title.startswith('### '):
        raise ValueError(f'Missing engine heading in {slug}')
    legacy = f' id="{LEGACY[slug]}"' if slug in LEGACY else ''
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
    if number == 3:
        # Replace the plain-text diagram in the reader only. Markdown keeps
        # its accessible text equivalent for readers without styling.
        cells = ''.join(f'<span class="{"edge" if i in (9,16) else "within" if 9<i<16 else ""}">{i}</span>'
                        for i in range(24))
        diagram = ('<figure class="page-cells"><figcaption>每行一页。深色标出起点和终点，浅色是中间要取的格子。</figcaption>'
                   + '<div>' + cells + '</div></figure>')
        lead = re.sub(r'<pre><code[^>]*>.*?</code></pre>', diagram, lead, count=1, flags=re.S)
    context = '<p>先选一个你真想解决的困惑。后面七章都可以围绕它写，框里的例子只供参考。</p>' if number == 0 else ''
    next_link = (f'<a class="next-path" href="#c{number+1:02}-start">下一章体验 →</a>'
                 if number < 7 else '<a href="#contribute-4">从笔记到真实 PR →</a>')
    actions = ('<a href="#c07-journal">整理 PR 草稿</a>' if number < 7 else
               '<button class="primary export" type="button">导出 PR 草稿 ↓</button>')
    draft = ''
    if number == 7:
        draft = '''<div class="draft">
          <p class="journal-done" hidden>八条笔记已集齐。整理后即可导出草稿，进阶 PR 自检可另行完成。</p>
          <label for="draft-repo">改动交到哪里？</label>
          <select id="draft-repo">
            <option value="tutorial">结课作业、教程及示例</option>
            <option value="engine">已复现的引擎问题 · InferSSD</option>
          </select>
          <p id="draft-guidance" aria-live="polite"></p>
          <a id="draft-template" target="_blank" rel="noopener noreferrer">查看对应 PR 模板 ↗</a>
          <label>PR 标题<input class="draft-title" autocomplete="off" placeholder="area: summary"></label>
          <div id="course-draft">
            <p>通读笔记，只留下同一个问题的证据。对照目标仓库的模板补充实测和未覆盖项。导出不会提交到 GitHub。</p>
            <div class="review-notes"></div>
          </div>
          <div id="engine-draft" hidden>
            <p>上游草稿单独保存，不带入课堂笔记。只填写已脱敏的真实记录。导出前请补齐标题、复现和查重结果。</p>
            <label><span>上游版本、系统与后端</span><textarea data-key="environment" rows="2" autocomplete="off"></textarea></label>
            <label><span>最小复现、预期与实际</span><textarea data-key="reproduction" rows="3" autocomplete="off" required></textarea></label>
            <label><span>查重结果与相关 Issue 或 PR</span><textarea data-key="duplicates" rows="2" autocomplete="off" required></textarea></label>
            <label><span>修复范围、复测与未覆盖项</span><textarea data-key="verification" rows="3" autocomplete="off"></textarea></label>
          </div>
          <output id="draft-status" aria-live="polite"></output>
        </div>'''
    quick = f'''<div class="lesson">
      <div class="lesson-tools">
        <nav class="route-tabs" aria-label="学习路线">{tabs}</nav>
        <button class="ask-coach" type="button" data-coach aria-haspopup="dialog">用 AI 陪我学</button>
      </div>
      <section class="path" id="{slug}-start" data-path="start">
        {lead}<div class="predict" data-answer="{answer}">{buttons}<output aria-live="polite"></output></div>
        {explanation}
      </section>
      <section class="path" id="{slug}-source" data-path="source" hidden>{md.render(research)}</section>
      <section class="kernel"{legacy} aria-labelledby="{slug}-kernel">
        <div class="kernel-label">内核对照</div>
        <h2 id="{slug}-kernel">{title[4:]}</h2>
        {md.render(content)}
      </section>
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
    </div>'''
    return quick + f'<div class="manual-start" id="{slug}-manual"></div>' + md.render(manual)


def entrances():
    return '''<div class="entrance">
      <a href="#c00-start"><strong>零基础体验 →</strong><span>用四张纸模拟缓存。只需浏览器，跟着八道小实验写出第一份文档建议。</span></a>
      <a href="#c00-source"><strong>源码研究 →</strong><span>从已合并的 PR 追到真实函数。用 Python 抓住一字节的误差，无需显卡。</span></a>
      <a class="entry-compare" href="#compare"><strong>八章内核对照索引</strong><span>从模型能否运行到如何验证优化。任选一个问题，直接进入对应章节的实验和源码。</span></a>
      <button type="button" data-coach aria-haspopup="dialog"><strong>用 AI 陪我学</strong><span>从当前进度开始。先读首问，再用 WiCi Infer 获取提示，也可选章或安装 Skill。</span></button>
    </div>'''

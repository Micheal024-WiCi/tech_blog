from pathlib import Path
import re, html, json, runpy
from community import REPO, ENGINE, page_links, chapter_links
from agents import CLIENTS, build_agents
from paths import entrances, structure
from coach import coach
from markdown_it import MarkdownIt

root = Path(__file__).resolve().parents[1]
d = root / 'docs'
theme = root / 'theme'
examples = root / 'examples'
out = root / 'dist'
out.mkdir(exist_ok=True)
md=MarkdownIt().enable('table')
walk=runpy.run_path(str(examples/'cache_walk.py'))['walk']
states=json.dumps({n:list(walk(n)) for n in (2,3)})
lab='''<section class="lab"><div class="labtop"><strong>缓存推演 · 选择容量</strong><div><button data-n="2">两槽</button> <button data-n="3">三槽</button></div></div><div aria-live="polite"><p class="ask"></p><div class="slots"></div><p class="numbers"></p><p class="why"></p></div><div class="controls">''' + ''.join(f'<button data-i="{i}">{t}</button>' for i,t in enumerate(['A 轮','B 轮','C 轮','D 轮','探测 4']))+'''</div></section>'''
chapters=[
('chapters/00-readiness.md','下载前做判断','先选好存储位置和模型，再决定要不要下载','环境与选题'),
('chapters/01-first-chat.md','第一次对话','让本机的 Qwen4 回答一道加法题','动手入门'),
('chapters/02-replay.md','可重放的请求','用一条消息定位问题出在哪一步','接口与复现'),
('chapters/03-routing.md','从路由到文件','找到专家 3 的权重，算清读取的字节范围','索引与布局'),
('chapters/04-cache-miss.md','一次缓存未命中','专家 3 来了，为什么专家 1 还在？','源码与实验'),
('chapters/05-placement.md','权重在哪里计算','从有效配置和逐层记录判断 CPU 与 GPU 的分工','执行路径'),
('chapters/06-timing.md','读懂请求耗时','分开测量首个 token 的等待时间和后续生成速度','性能测量'),
('chapters/07-contribution.md','结课实验与 PR','用两组对照做判断，用一份补丁回应评审','协作与交付')]
ids={row[0]:f'c{i:02}' for i,row in enumerate(chapters)}
ids.update({'index.md':'home','verification.md':'check','agents/index.md':'agents',
            'contributing/index.md':'contribute','compare.md':'compare'})
ids.update({f'agents/{slug}.md': f'agent-{slug}' for slug,*_ in CLIENTS})
guide_groups = [
    ('入门指南', 'start-icon', ('quickstart', 'install')),
    ('使用 InferSSD', 'terminal', ('usage', 'api')),
    ('图片与视频', 'media-icon', ('media', 'image-read', 'video-read', 'image-gen', 'video-gen')),
    ('核心功能', 'layers', ('features', 'scheduling')),
    ('参考资料', 'lookup', ('reference', 'troubleshooting')),
]
guides = {}
guide_nav = []
for group, icon, slugs in guide_groups:
    items = ''
    for slug in slugs:
        file = f'guide/{slug}.md'
        ids[file] = slug
        title = (d/file).read_text('utf8').split('\n# ', 1)[1].splitlines()[0]
        guides[slug] = (file, title, group)
        items += f'<a href="#{slug}">{title}</a>'
    opened = ' open' if not guide_nav else ''
    guide_nav.append(f'''<details class="guide-group"{opened}>
      <summary><svg class="icon" aria-hidden="true"><use href="#{icon}"/></svg><span>{group}</span></summary>
      <div class="subnav">{items}</div>
    </details>''')
paths = {slug: 'docs/'+path for path,slug in ids.items()}


def link(m):
    f=m[1]
    if f.startswith('http://127.0.0.1:'):
        return f'{m[0]} target="_blank" rel="noopener noreferrer"'
    if f.startswith(('http://','https://','#')):
        return m[0]
    if f.startswith('../assets/media/'):
        return m[0]  # Shared by the five editions. Resolved at publish time.
    # Docs link to one another with relative paths so they also work on GitHub.
    path = re.sub(r'^(?:\.\./)+', '', f)
    if path.startswith('examples/'):
        name=path.split('/')[-1]
        if not re.fullmatch(r'[a-z0-9_-]+\.(?:md|py|json|cpp|csv)', name):
            raise ValueError(f'Unexpected exercise filename: {name}')
        return f'download="{name}" href="exercises/{name}"'
    path, _, fragment = path.partition('#')
    if 'guide/'+path in ids:
        path='guide/'+path
    if re.match(r'^0\d-',path):
        path='chapters/'+path
    if path not in ids:
        raise ValueError(f'Unknown link: {f}')
    return f'href="#{fragment or ids[path]}"'


def block(m):
    kind=m[1] or 'text'
    if kind=='mermaid':return '<div class="scroll"><table><tr><th>查找结果</th><th>权重从哪里来</th><th>计算完成后</th></tr><tr><td>命中</td><td>复用 RAM 中的权重</td><td>继续保留</td></tr><tr><td>未命中，准入</td><td>从 SSD 读入预留槽位</td><td>读取完成且使用者释放后标为有效</td></tr><tr><td>未命中，未准入</td><td>从 SSD 读入临时缓冲区</td><td>不占用缓存槽位</td></tr></table></div>'+lab
    return '<div class="code"><div class="bar">'+{'text':'TEXT','powershell':'PowerShell','python':'Python','console':'CLI','sh':'Shell'}.get(kind,kind)+'<button>复制</button></div><pre><code>'+m[2]+'</code></pre></div>'
def page(f,id,title,subtitle,kicker):
    raw=(d/f).read_text('utf8').split('\n# ',1)[1].split('\n',1)[1].strip()
    if id=='home':
        # The reader presents the Markdown introduction as three linked steps.
        raw=raw.split('<!-- explore -->',1)[1]
    if id.startswith('c0'):raw=raw.rsplit('\n[',1)[0]
    s=structure(raw, id, md) if id.startswith('c0') else md.render(raw)
    for widget in ('routes', 'overlap', 'placement', 'first-read'):
        marker = f'<!-- {widget}-demo -->'
        if marker in s:
            s = s.replace(marker, (theme/f'{widget}.html').read_text('utf8'))
    s=re.sub(r'<!-- os:([a-z ]+) -->',r'<div class="platform-note" data-platform="\1">',s)
    s=s.replace('<!-- endos -->','</div>')
    s=re.sub(r'href="([^"]+)"',link,s)
    s=re.sub(r'<pre><code(?: class="language-(\w+)")?>(.*?)</code></pre>',block,s,flags=re.S)
    s=s.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')
    idx=iter(range(1,15))
    def heading(m):
        t=m[1]; k=next(idx)
        if t.startswith('贡献练习'):
            return f'<section class="task"><div class="labtop"><div class="tag">贡献练习　/　PULL REQUEST</div><output></output></div><h2 id="{id}-pr"><span>PR</span>{t.split("　")[1]}</h2>'
        return f'<h2 id="{id}-{k}"><span>{k:02}</span>'+re.sub(r'^\d　','',t)+'</h2>'
    s=re.sub('<h2>(.*?)</h2>',heading,s)
    if id in ('home', 'c04', 'c07'):
        kit = '''<div class="exercise-kit">
          <a download="InferSSD-exercises.zip" href="exercises/InferSSD-exercises.zip">下载完整练习包 ↓</a>
          <a href="COURSE_REPO/tree/main/examples" target="_blank" rel="noopener noreferrer">在 GitHub 查看文件 ↗</a>
          <small>解压到新文件夹，在包含 cache_walk.py 的目录打开终端。已有练习请另存，避免覆盖。</small>
        </div>'''
        for section in {'home': ['4'], 'c04': ['3', 'pr'], 'c07': ['2']}[id]:
            s = re.sub(f'(<h2 id="{id}-{section}">.*?</h2>)', r'\1' + kit, s, count=1)
    s=re.sub(r'<li>\[ \] (.*?)</li>',r'<li style="list-style:none;margin-left:-24px"><label><input type="checkbox">\1</label></li>',s)
    if id.startswith('c0'):
        if id=='c07':
            report=html.escape((examples/'report.md').read_text('utf8').split('\n',1)[1])
            s=s.replace('<section class="task">',f'''<details class="sheet">
              <summary>在线填写实验报告</summary>
              <p>草稿按语言和学习路线保存在此浏览器。清除浏览器数据会删除草稿，请下载 Markdown 备份。</p>
              <textarea aria-label="实验报告内容" autocomplete="off">{report}</textarea>
              <output id="report-status" aria-live="polite"></output>
              <button class="primary" id="save">下载已填报告 ↓</button>
            </details><section class="task">''')
        s+=chapter_links(int(id[1:]))+'</section>'
    if not id.startswith('c0'):
        s=s.replace('<p>','<p class="intro">',1)
    order=['home']+list(ids.values())[:8]+['check','contribute']
    titles=['课程首页']+[f'{i:02}　'+row[1] for i,row in enumerate(chapters)]+['验证记录','如何贡献教程']
    if id == 'compare':
        order.insert(1, id)
        titles.insert(1, '八章内核对照索引')
    if id in guides or id == 'home':
        order=['home', *guides, 'c00']
        titles=[titles[0], *(row[1] for row in guides.values()), titles[1]]
    pos=order.index(id)
    foot=f'<a href="#{order[pos-1]}">← {titles[pos-1]}</a>' if pos else '<span></span>'
    nxt=(pos+1)%len(order)
    foot+=f'<a href="#{order[nxt]}">{titles[nxt]} →</a>'
    hero = f'<div class="hero"><small>{kicker}</small><h1>{title}</h1><p>{subtitle}</p></div>'
    if id == 'home':
        hero = (theme/'welcome.html').read_text('utf8').replace('HOME_TITLE',title)
        topics = '''<div class="guide-shortcuts">
          <a href="#usage">使用 InferSSD</a>
          <a href="#agents">接入 Agent</a>
          <a href="#api">调用本地 API</a>
          <a href="#media">图片与视频</a>
          <a href="#features">内核功能</a>
          <a href="#reference">命令速查</a>
        </div>'''
        search = '''<form id="start-search" role="search">
  <input type="search" aria-label="输入关键词" placeholder="搜索教程" autocomplete="off">
  <div class="suggestions">
    <button type="button">GGUF</button>
    <button type="button">Claude Code</button>
    <button type="button">PR</button>
    <button type="submit" class="submit" aria-label="搜索教程"><svg class="icon" aria-hidden="true"><use href="#forward"/></svg></button>
  </div>
</form>'''
        s=s.replace('<!-- topics -->', search + topics + entrances())
    return f'<article id="{id}" hidden>{hero}{s}<div class="bottom">{foot}</div></article>'
pages=page('index.md','home','InferSSD 贡献者教程','','')
pages+=page('compare.md','compare','八章内核对照索引','llama.cpp × InferSSD','00 — 07')
side=''
for i,(f,title,sub,kind) in enumerate(chapters):
    pages+=page(f,ids[f],title,sub,f'CHAPTER {i:02}　/　{kind}')
    side+=f'<a href="#{ids[f]}"><b>{i:02}</b>{title}</a>'
pages+=page('verification.md','check','课程验证记录','实机对话、离线练习与验证范围','APPENDIX　/　附录')
pages+=page('contributing/index.md','contribute','如何贡献教程','从反馈一个问题到提交可复现的改动','CONTRIBUTE　/　参与贡献')
for slug,(file,title,group) in guides.items():
    pages += page(file,slug,title,'',group)
agent_menu, agent_pages = build_agents(root,d,md,link,block)
pages += agent_pages


def add_links(match):
    slug=match[1]
    return match[0].replace('<div class="bottom">', page_links(slug, paths[slug])+'<div class="bottom">', 1)


pages = re.sub(r'<article[^>]* id="([^"]+)".*?</article>',add_links,pages,flags=re.S)
template=(theme/'layout.html').read_text('utf8')
result=(template.replace('AGENTMENU',agent_menu).replace('SIDEBAR',side)
        .replace('GUIDENAV','\n'.join(guide_nav[:-1])).replace('REFNAV',guide_nav[-1])
        .replace('EXTRACSS',(theme/'site.css').read_text('utf8'))
        .replace('EXTRAJS',(theme/'site.js').read_text('utf8')
                 .replace('/* LESSONS */',(theme/'paths.js').read_text('utf8'))
                 .replace('/* HANDOFF */',(theme/'handoff.js').read_text('utf8'))
                 .replace('/* COACH */',(theme/'coach.js').read_text('utf8')))
        .replace('STATES',states).replace('PAGES',pages)
        .replace('COACH_DIALOG', coach(root, out))
        .replace('COURSE_REPO', REPO).replace('ENGINE_REPO', ENGINE))
from i18n import publish
publish(result,root,out)
print(f'Built {len(paths)} pages in {out.name}/index.html')

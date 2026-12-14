from pathlib import Path
import re, html, json, runpy, base64
from community import page_links, chapter_links
from agents import CLIENTS, build_agents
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
art='''<svg viewBox="0 0 330 200" aria-hidden="true"><defs><pattern id="dotsNUM" width="13" height="13" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="1" fill="#6796e4" opacity=".42"/></pattern></defs><rect width="330" height="200" fill="url(#dotsNUM)"/><g transform="translate(15 0)"><path d="M20 120L160 51L288 111L149 182Z" fill="#87a6dd" opacity=".22"/>'''
for j,color in [(0,'#4977d5'),(1,'#89b3fe'),(2,'#f8fbff')]:
    art+=f'<g transform="translate(0 {-j*19})"><path d="M22 114v10l123 62 134-67v-10" fill="#224d9d"/><path d="M145 176v10l134-67v-10" fill="#123774"/><path d="M22 114L155 47L279 109L145 176Z" fill="{color}" stroke="#3263b7" stroke-width="1.4"/>'
    art+=''.join(f'<path d="M{x} {116+(x-22)/2}l3 1.5v5l-3-1.5Z" fill="#add8ff"/>' for x in range(33,128,8))+'</g>'
art+='''<g transform="matrix(1 .5 -1 .5 155 9)" stroke="#5185e4" fill="#deebff"><rect x="11" y="14" width="100" height="105" rx="7"/><path d="M0 25h123M0 105h123M25 0v133M98 0v133" stroke-dasharray="3 3"/><rect x="25" y="33" width="73" height="65" rx="6" fill="#1b4fbf"/><text x="61" y="72" fill="white" font-family="Consolas" font-weight="bold" text-anchor="middle" stroke="none" font-size="18">CHIP</text></g></g></svg>'''
lab='''<section class="lab"><div class="labtop"><strong>缓存推演 · 选择容量</strong><div><button data-n="2">两槽</button> <button data-n="3">三槽</button></div></div><div aria-live="polite"><p class="ask"></p><div class="slots"></div><p class="numbers"></p><p class="why"></p></div><div class="controls">''' + ''.join(f'<button data-i="{i}">{t}</button>' for i,t in enumerate(['A 轮','B 轮','C 轮','D 轮','探测 4']))+'''</div></section>'''
chapters=[
('chapters/00-readiness.md','下载前做判断','先选好存储位置和模型，再决定要不要下载','环境与选题','GB'),
('chapters/01-first-chat.md','第一次对话','让本机的 Qwen4 回答一道加法题','动手入门','SSD'),
('chapters/02-replay.md','可重放的请求','用一条消息定位问题出在哪一步','接口与复现','API'),
('chapters/03-routing.md','从路由到文件','找到专家 3 的权重，算清读取的字节范围','索引与布局','GGUF'),
('chapters/04-cache-miss.md','一次缓存未命中','专家 3 来了，为什么专家 1 还在？','源码与实验','RAM'),
('chapters/05-placement.md','权重在哪里计算','从有效配置和逐层记录判断 CPU 与 GPU 的分工','执行路径','GPU'),
('chapters/06-timing.md','读懂请求耗时','分开测量首个 token 的等待时间和后续生成速度','性能测量','TPS'),
('chapters/07-contribution.md','结课实验与 PR','用两组对照做判断，用一份补丁回应评审','协作与交付','PR')]
ids={row[0]:f'c{i:02}' for i,row in enumerate(chapters)}
ids.update({'index.md':'home','verification.md':'check','agents/index.md':'agents',
            'contributing/index.md':'contribute'})
ids.update({f'agents/{slug}.md': f'agent-{slug}' for slug,*_ in CLIENTS})
paths = {slug: 'docs/'+path for path,slug in ids.items()}


def link(m):
    f=m[1]
    if f.startswith(('http://','https://','#')):
        return m[0]
    # Docs link to one another with relative paths so they also work on GitHub.
    path = re.sub(r'^(?:\.\./)+', '', f)
    if path.startswith('examples/'):
        name=path.split('/')[-1]
        data=base64.b64encode((examples/name).read_bytes()).decode()
        return f'download="{name}" href="data:text/plain;base64,{data}"'
    if re.match(r'^0\d-',path):
        path='chapters/'+path
    if path not in ids:
        raise ValueError(f'Unknown link: {f}')
    return f'href="#{ids[path]}"'


def block(m):
    kind=m[1] or 'text'
    if kind=='mermaid':return '<div class="scroll"><table><tr><th>查找结果</th><th>权重从哪里来</th><th>计算完成后</th></tr><tr><td>命中</td><td>复用 RAM 中的权重</td><td>继续保留</td></tr><tr><td>未命中，准入</td><td>从 SSD 读入预留槽位</td><td>读取完成且使用者释放后标为有效</td></tr><tr><td>未命中，未准入</td><td>从 SSD 读入临时缓冲区</td><td>不占用缓存槽位</td></tr></table></div>'+lab
    return '<div class="code"><div class="bar">'+{'text':'TEXT','powershell':'PowerShell','python':'Python','console':'CLI','sh':'Shell'}.get(kind,kind)+'<button>复制</button></div><pre><code>'+m[2]+'</code></pre></div>'
def page(f,id,title,subtitle,kicker,chip):
    raw=(d/f).read_text('utf8').split('\n# ',1)[1].split('\n',1)[1].strip()
    if id.startswith('c0'):raw=raw.rsplit('\n[',1)[0]
    s=md.render(raw)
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
    s=re.sub(r'<li>\[ \] (.*?)</li>',r'<li style="list-style:none;margin-left:-24px"><label><input type="checkbox">\1</label></li>',s)
    if id.startswith('c0'):
        if id=='c07':
            report=html.escape((examples/'report.md').read_text('utf8').split('\n',1)[1])
            s=s.replace('<section class="task">','<details class="sheet"><summary>在线填写实验报告 · 保存到本机</summary><p>编辑后下载 Markdown 文件。刷新页面前请先保存。</p><textarea aria-label="实验报告内容">'+report+'</textarea><button class="primary" id="save">下载已填报告 ↓</button></details><section class="task">')
        s+=chapter_links(int(id[1:]))+'</section>'
    s=s.replace('<p>','<p class="intro">',1)
    order=['home']+list(ids.values())[:8]+['check','contribute']
    titles=['课程首页']+[f'{i:02}　'+row[1] for i,row in enumerate(chapters)]+['验证记录','如何贡献教程']
    pos=order.index(id)
    foot=f'<a href="#{order[pos-1]}">← {titles[pos-1]}</a>' if pos else '<span></span>'
    nxt=(pos+1)%len(order)
    foot+=f'<a href="#{order[nxt]}">{titles[nxt]} →</a>'
    return f'<article id="{id}" hidden><div class="hero"><div><small>{kicker}</small><h1>{title}</h1><p>{subtitle}</p></div>'+art.replace('NUM',id).replace('CHIP',chip)+'</div>'+s+'<div class="bottom">'+foot+'</div></article>'
pages=page('index.md','home','InferSSD 贡献者教程','从第一次本地对话到第一份可评审的 PR','学习路线　/　00 — 07','SSD')
side='<a href="#home">课程首页</a>'
for i,(f,title,sub,kind,chip) in enumerate(chapters):
    pages+=page(f,ids[f],title,sub,f'CHAPTER {i:02}　/　{kind}',chip)
    side+=f'<a href="#{ids[f]}"><b>{i:02}</b>{title}</a>'
pages+=page('verification.md','check','课程验证记录','实机对话、离线练习与验证范围','APPENDIX　/　附录','LOG')
pages+=page('contributing/index.md','contribute','如何贡献教程','从反馈一个问题到提交可复现的改动','CONTRIBUTE　/　参与贡献','PR')
agent_menu, agent_pages = build_agents(root,d,md,link,block)
pages += agent_pages


def add_links(match):
    slug=match[1]
    return match[0].replace('<div class="bottom">', page_links(slug, paths[slug])+'<div class="bottom">', 1)


pages = re.sub(r'<article[^>]* id="([^"]+)".*?</article>',add_links,pages,flags=re.S)
template=(theme/'layout.html').read_text('utf8')
result=(template.replace('AGENTMENU',agent_menu).replace('SIDEBAR',side)
        .replace('EXTRACSS',(theme/'site.css').read_text('utf8'))
        .replace('EXTRAJS',(theme/'site.js').read_text('utf8'))
        .replace('STATES',states).replace('PAGES',pages))
(out/'index.html').write_text(result,encoding='utf8')
print(f'Built {len(paths)} pages in {out.name}/index.html')

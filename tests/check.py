# SPDX-License-Identifier: Apache-2.0
"""Validate the generated reader and the offline exercises without contacting a model."""
from pathlib import Path
from io import BytesIO, StringIO
from unittest.mock import patch
from contextlib import redirect_stdout
from urllib.parse import urlsplit
import json
import re
import subprocess
import sys
from zipfile import ZipFile
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
guide_text = (ROOT/'agent.md').read_text('utf8')
assert '](agent.md)' in (ROOT/'AGENTS.md').read_text('utf8')
for name in ('agent.md', 'AGENTS.md'):
    assert (ROOT/'dist'/name).read_bytes() == (ROOT/name).read_bytes()
engine = 'https://github.com/wici-ai/inferssd'
assert engine in guide_text and 'Micheal024-WiCi/tech_blog' in guide_text


def check_github(url):
    parsed = urlsplit(url)
    if (parsed.hostname or '').removeprefix('www.') in ('github.com', 'raw.githubusercontent.com'):
        assert parsed.scheme == 'https' and parsed.netloc in ('github.com', 'raw.githubusercontent.com'), url
        assert parsed.path.split('/')[1:3] == ['wici-ai', 'inferssd'], url
        assert '/edit/main/' not in parsed.path and 'tutorial.md' not in parsed.query, url


def check_markdown(text):
    for url in re.findall(r'\]\(([^)\s]+)\)', text):
        check_github(url)


# The source edition must ship the original, untranslated example files.
src = (ROOT / 'dist/zh-CN/index.html').read_text('utf-8')
body = src.split('<script>')[0]
ids = re.findall(r'\bid="([^"]+)"', body)
assert len(ids)==len(set(ids)), 'duplicate IDs'
assert src.count('<article ')==42
assert src.count('class="task"')==8 and src.count('type="checkbox"')==24
assert src.count('class="assignment"')==8 and src.count('class="model-setup"')==10
assert not re.search(r'(?i)(?:[A-Z]:[\\/](Users|Windows|home|运营)|file:///|ghp_\w{12,}|github_pat_\w{12,}|sk-\w{18,})',src)
assert not re.search(r'<!-- (?:os:|endos|service|setup)|EXTRAJS|EXTRACSS',src)
for target in re.findall(r'href="#([^"]+)"', body):
    assert target in ids, target
examples = {p.name for p in (ROOT/'examples').iterdir() if p.is_file()}
for name in examples:
    assert (ROOT/'examples'/name).read_bytes() == (ROOT/'dist/zh-CN/exercises'/name).read_bytes(), name
bundle = ROOT/'dist/learn-inferssd.zip'
skill = ROOT/'skills/learn-inferssd'
cards = {f'{n}-{route}' for n in ('00', '04', '07') for route in ('start', 'source')}
with ZipFile(bundle) as z:
    prefix = 'learn-inferssd/'
    expected = {'SKILL.md', 'agents/openai.yaml', 'references/map.md', 'references/agent.md', 'LICENSE', 'NOTICE'}
    expected.update(f'references/{kind}/{key}.md' for kind in ('tasks','review') for key in cards)
    assert sorted(z.namelist()) == sorted(prefix + path for path in expected)
    body_md = z.read(prefix + 'SKILL.md').decode()
    assert body_md.startswith('---\nname: learn-inferssd\ndescription: ')
    revision = re.search(r'course: "([0-9a-f]{12})"', body_md)[1]
    assert '](references/agent.md)' in body_md and '../../agent.md' not in body_md
    assert z.read(prefix+'references/agent.md').decode() == guide_text
    for name in expected - {'SKILL.md', 'references/agent.md'}:
        parent = ROOT if name in ('LICENSE', 'NOTICE') else skill
        assert z.read(prefix + name) == (parent/name).read_bytes()
    for name in z.namelist():
        if name.endswith('.md'):
            check_markdown(z.read(name).decode())
    route_map = z.read(prefix + 'references/map.md').decode()
    assert all(f'#c{i:02}-{path}' in route_map for i in range(8) for path in ('start','source'))
languages = ['en', 'zh-CN', 'ja', 'fr', 'ko']
site = 'https://micheal024-wici.github.io/tech_blog/'
samples = {
    'image-gen': {'apple-4.png', 'apple-1.png', 'apple-2.png', 'duck-1.png', 'duck-2.png'},
    'image-read': {'chart-a.png', 'chart-b.png'},
    'video-gen': {'wan-duck.mp4', 'wan-first.png', 'wan-frames.png'},
    'video-read': {'motion-a.mp4', 'motion-b.mp4', 'motion-a.png', 'motion-b.png'},
}
for name in set.union(*samples.values()):
    assert (ROOT/'docs/assets/media'/name).read_bytes() == (ROOT/'dist/assets/media'/name).read_bytes(), name
for lang, path in [('en', 'index.html'), *[(code, f'{code}/index.html') for code in languages]]:
    page = ROOT/'dist'/path
    rendered = page.read_text('utf-8')
    document = html.document_fromstring(rendered, parser=html.HTMLParser(huge_tree=True))
    assert document.get('lang') == lang
    assert ('data-default-entry' in document.attrib) == (path == 'index.html')
    assert document.xpath('//select[@id="language"]/option/@value') == languages
    assert document.xpath('//select[@id="language"]/option[@selected]/@value') == [lang]
    assert document.xpath('//link[@rel="alternate"]/@hreflang') == [*languages, 'x-default']
    assert document.xpath('//link[@rel="alternate"]/@href') == [*(site + code + '/' for code in languages), site]
    assert len(document.xpath('//header//button[@id="open-ai"]')) == 1
    assert len(document.xpath('//*[@id="home"]//*[@data-coach]')) == 1
    assert not document.xpath('//*[@class="lesson"]//*[@data-coach]')
    for client in ('deepseek-harness', 'opencode', 'claude-code'):
        assert document.get_element_by_id('agent-'+client).xpath('.//button[@data-coach="install"]')
    assert revision in document.get_element_by_id('coach-version').text_content()
    href = document.get_element_by_id('coach-download').get('href')
    assert (page.parent / href).resolve() == bundle
    files = document.xpath('//article//a[@download and starts-with(@href, "exercises/")]')
    assert {a.get('download') for a in files} == examples | {'InferSSD-exercises.zip'}
    assert not document.xpath('//a[@download and starts-with(@href,"data:")]')
    for a in files:
        assert a.get('href') == 'exercises/' + a.get('download')
    with ZipFile(page.parent/'exercises/InferSSD-exercises.zip') as kit:
        assert sorted(kit.namelist()) == sorted(examples | {'LICENSE','NOTICE','agent.md','AGENTS.md'})
        for name in ('agent.md', 'AGENTS.md'):
            assert kit.read(name) == (ROOT/name).read_bytes()
        for name in examples:
            assert kit.read(name) == (page.parent/'exercises'/name).read_bytes()
        # A learner running chapter 04 inside the extracted ZIP has no examples/ subfolder.
        blocks = document.xpath('//article[@id="c04"]//pre/code/text()')
        for python in ('python', 'python3'):
            commands = [f'{python} cache_walk.py --slots {n}' for n in (2, 3)]
            assert any(block.splitlines() == commands for block in blocks), lang
        assert 'cache_walk.py' in kit.namelist()
    prompts = {el.get('data-card')[1:]: el.text_content() for el in document.xpath('//*[@data-card]')}
    assert set(prompts) == cards
    for key, prompt in prompts.items():
        assert not re.search(r'answer=|<details|125611|113323|\(mean - 1\)', prompt), key
        if lang == 'zh-CN':
            assert prompt == (skill/f'references/tasks/{key}.md').read_text('utf8').strip()
        else:
            assert prompt != (skill/f'references/tasks/{key}.md').read_text('utf8').strip()
    assert len(document.xpath('//article')) == 42
    editions = json.loads(document.get_element_by_id('public-docs').text)
    # New learners copy these blocks separately, in the same PowerShell window.
    def commands(key):
        return document.get_element_by_id(key).xpath('.//pre/code/text()')

    install = commands('install')
    activation, = [c for c in install if 'Get-Command inferssd' in c]
    assert all(s in activation for s in ('current\\bin', 'INFERSSD_RESOURCES',
                                         '$env:Path', 'inferssd --version')), lang
    assert activation in commands('troubleshooting')
    assert any(c.startswith(activation) for c in commands('c01'))
    steps = ['install.ps1', 'Get-Command inferssd', 'SmolLM2-135M-Instruct-GGUF',
             'Qwen4-35B-A3B-GGUF', 'Invoke-RestMethod', 'Reply with the word hello.']
    positions = [next(i for i, c in enumerate(install) if token in c) for token in steps]
    assert positions == sorted(positions), lang
    agent_ids = document.xpath('//article[starts-with(@id, "agent-")]/@id')
    assert len(agent_ids) == 16
    for key in ('install', 'c01', *agent_ids):
        assert any('serve -hf unsloth/Qwen4-' in c and '--context 8192' in c
                   for c in commands(key)), (lang, key)
    local = [c for c in commands('c01') if 'serve -m ' in c and '23664328800' in c]
    assert len(local) == 2 and all('GGUF--UD-Q4_K_M' in c and '11520258240' in c
                                   and 'GGUF/UD-Q4_K_M' in c.replace('\\', '/') for c in local)
    for token in ('Get-Command inferssd', 'SmolLM2-135M-Instruct-GGUF', 'Invoke-RestMethod'):
        assert token in editions['install'], (lang, token)
    prefix = ('../' if page.parent != ROOT/'dist' else '') + 'assets/media/'
    for key, names in samples.items():
        article = document.get_element_by_id(key)
        sources = article.xpath('.//figure//@src | .//figure//@poster')
        assert set(sources) == {prefix+name for name in names}, (path, key)
        assert not article.xpath('.//figure//img[not(@alt)] | .//video[not(@controls and @playsinline and @aria-label and @poster) or @autoplay]')
        links = article.xpath('.//figure//a/@href')
        assert set(links) == set(article.xpath('.//figure//@src')), (path, key)
        for link in links:
            assert site + 'assets/media/' + Path(link).name in editions[key], (path, link)
    assert len(document.xpath('//details[@class="guide-group"]//a')) == 13
    media = {
        'media': ['imageio-ffmpeg', 'media.py --help'],
        'image-read': ['--mmproj models/mmproj-F16.gguf', 'media.py image', 'modalities.vision'],
        'video-read': ['media.py video --reverse', 'video_url', '#image-read-2'],
        'image-gen': ['--image-gen-url http://127.0.0.1:18962', 'media.py generate', 'SD-Turbo'],
        'video-gen': ['-M vid_gen', '--video-frames 13', 'frames/frame_%03d.png', 'media.py pack'],
    }
    assert document.xpath('//div[@class="guide-shortcuts"]/a[@href="#media"]')
    assert document.xpath('//details[.//a[@href="#media"]]//a/@href') == ['#'+key for key in media]
    for key, markers in media.items():
        assert all(token in editions[key] for token in markers), (lang, key)
        assert f'({site}{lang}/exercises/media.py)' in editions[key]
        article = document.get_element_by_id(key)
        download, = article.xpath('.//a[@download="media.py"]/@href')
        assert (page.parent/download).read_bytes() == (ROOT/'examples/media.py').read_bytes()
        code = re.findall(r'```\w+\n(.*?)\n```', (ROOT/f'docs/guide/{key}.md').read_text('utf8'), re.S)
        assert article.xpath('.//pre/code/text()') == [c+'\n' for c in code], (lang, key)
    assert all(f'#{key})' in editions['media'] for key in list(media)[1:])
    articles = set(document.xpath('//article/@id'))
    variants = {f'c{i:02}-{name}' for i in range(8) for name in ('start','source','pr')}
    assert set(editions) == articles | variants
    tasks = json.loads(document.get_element_by_id('kernel-tasks').text)
    assert set(tasks) == {f'c{i:02}-kernel' for i in range(8)}
    assert all('data:' not in value and '<textarea' not in value for value in tasks.values())
    assert document.get_element_by_id('ai-local').get('aria-pressed') == 'true'
    assert document.get_element_by_id('external-connect').get('hidden') is not None
    assert document.get_element_by_id('local-port').get('value') == '8080'
    canonical = document.xpath('//link[@rel="canonical"]/@href')[0]
    assert canonical == site + lang + '/'
    for href in document.xpath('//a[@href]/@href'):
        check_github(href)
    assert document.xpath('//a[@class="repo"]/@href') == [engine]
    for article in document.xpath('//article'):
        footer = article.xpath('.//div[@class="page-links links"]//a/@href')
        assert footer == [engine, engine + '/issues'], (lang, article.get('id'), footer)
    assignments = document.xpath('//div[@class="assignment"]/p/a/@href')
    assert len(assignments) == 8
    for href in assignments:
        assert href.startswith(('md/', 'exercises/')) and (page.parent/href).is_file(), href
    template = page.parent/'course-pr-template.md'
    assert template.read_bytes() == (ROOT/'.github/PULL_REQUEST_TEMPLATE.md').read_bytes()
    check_markdown(template.read_text('utf8'))
    index = (page.parent/'llms.txt').read_text('utf8')
    full = (page.parent/'llms-full.txt').read_text('utf8')
    assert index.index(f'({site}agent.md)') < index.index(f'({canonical}md/home.md)')
    assert full.startswith(guide_text.strip() + '\n\n')
    assert json.loads(document.get_element_by_id('agent-guide').text) == guide_text
    assert (page.parent/document.get_element_by_id('guide-open').get('href')).resolve() == ROOT/'dist/agent.md'
    assert len(document.xpath('//section[@class="task"]//button[@data-prepare-pr]')) == 8
    assert not any(token in rendered for token in ('COURSE_REPO', 'COURSE_NAME', 'ENGINE_REPO'))
    check_markdown(full)
    for key, content in editions.items():
        assert (page.parent/'md'/f'{key}.md').read_text('utf8') == content
        assert f'({canonical}md/{key}.md)' in index
        check_markdown(content)
        assert content.startswith('# ') and content.endswith(f'<{canonical}#{key}>\n'), key
        assert 'data:text/' not in content and '<textarea' not in content
        if key in articles:
            assert content in full
    assert '125611' not in editions['c04-source'] and '376832' in editions['c04-source']
    assert 'test_slot_budget.py' not in editions['c04-start']
    for i in range(8):
        brief = editions[f'c{i:02}-pr']
        assert '\x60\x60\x60' not in brief and len(brief) < 1050
    for text in (editions['c04-pr'], editions['c04'], full):
        assert 'expected_slots =' not in text and 'docs: verify cache contents after round B' not in text
    assert 'cache_walk.py' in editions['c04-pr']
    start = ['quickstart', 'install', 'home-1']
    assert document.xpath('//*[@class="welcome"]//a[@href]/@href') == ['#' + key for key in start]
    steps = [editions['home'].index(f'({canonical}#{key})') for key in start]
    assert steps == sorted(steps) and steps[-1] < editions['home'].index(f'({canonical}#c00-start)')
    assert f'({canonical}#install)' in editions['quickstart']
    for key in ('quickstart', 'install', 'usage', 'agent-local-assistant'):
        assert f'({canonical}#home-1)' in editions[key]
    assert f'({canonical}#c04-kernel)' in editions['features']
    guide = document.get_element_by_id('compare')
    assert guide.xpath('./ul/li/a/@href') == [f'#c{i:02}-kernel' for i in range(8)]
    assert not guide.xpath('.//input | .//select')
    assert len(document.xpath('//*[@id="course-list"]//a')) == 8
    assert document.xpath('//*[@id="c05"]//a[@download="compare_placement.cpp"]')
    for index, field in ((2,'second-row'),(4,'arrival'),(5,'plan-rate'),(5,'plan-slots')):
        assert document.get_element_by_id(field).xpath('ancestor::article/@id') == [f'c{index:02}']
    for i in range(1,7):
        old = document.get_element_by_id(f'compare-{i}')
        assert old.find('h2').get('id') == f'c{i+1:02}-kernel'
    for sha in ('f42e29fd', '08c00f2b'):
        assert sha in guide.text_content(), (lang, sha)
    assert guide.xpath('.//a[contains(@href,"/blob/ad6ceedb")]')
    assert not re.search(r'<!-- (routes|overlap|placement)-demo -->', rendered)
    assert len(document.xpath('//section[@class="task"]')) == 8
    for chapter in range(8):
        slug = f'c{chapter:02}'
        tabs = document.get_element_by_id(slug).xpath('.//nav[@class="route-tabs"]/a/@data-route')
        assert tabs == ['start', 'source'], (lang, slug)
        start = document.get_element_by_id(slug + '-start')
        quiz = start.find('.//div[@class="predict"]')
        assert len(quiz.findall('button')) == 2 and quiz.getnext().tag == 'details', (lang, slug)
        assert document.get_element_by_id(slug + '-source').find('h3') is not None
        journal = document.get_element_by_id(slug + '-journal')
        block = journal.getprevious()
        assert block.get('class') == 'kernel' and block.find('h2').get('id') == slug+'-kernel'
        assert block.getprevious().get('id') == slug+'-source'
        assert block.xpath('.//a[contains(@href,"github.com/wici-ai/inferssd/blob/")]')
        assert block.find('details') is not None
        assert block.find('h2').text in guide.xpath('./ul/li/a')[chapter].text_content()
        assert len(journal.xpath('.//small[@class="example" and @hidden]')) == 2
    assert document.xpath('//*[@id="c04-source"]//a[@download="test_slot_budget.py"]')
    assert document.xpath('//*[@id="c07-journal"]//a[@href="#contribute-4"]')
    assert 'wici-ai/inferssd/blob/main/CONTRIBUTING.md' not in rendered
    assert not document.xpath('//*[@id="platform" or @data-platform]'), lang
    assert '⟦' not in rendered and '⟫' not in rendered, lang
    assert 'ANTHROPIC_BASE_URL=http://127.0.0.1:8080' in rendered
    assert "$env:ANTHROPIC_BASE_URL = 'http://127.0.0.1:8080'" in rendered
    for tag in document.xpath('//a[@download="replay.py" or @download="replay-example.json"]'):
        data = (page.parent/tag.get('href')).read_text('utf8')
        if tag.get('download').endswith('.py'):
            compile(data,'replay.py','exec')
        else:
            json.loads(data)
for p in [*ROOT.glob('*.md'),*(ROOT/'docs').rglob('*.md')]:
    raw=re.sub(r'```.*?```','',p.read_text('utf-8'),flags=re.S)
    check_markdown(raw)
    for path in re.findall(r'\]\((?!https?://)([^)\s]+)\)',raw):
        assert (p.parent/path.split('#')[0]).is_file(), (p,path)
# Execute the documented API example against a simulated server without a model or network.
api = (ROOT/'docs/guide/api.md').read_text('utf8')
sample = re.search(r'```python\n(.*?)\n```', api, re.S)[1]
responses = [BytesIO(b'{"data":[{"id":"Mixed-Case-GGUF"}]}'),
             BytesIO(b'{"choices":[{"message":{"content":"5"}}],"usage":{"total_tokens":17}}')]
with patch('urllib.request.urlopen', side_effect=responses) as http, redirect_stdout(StringIO()) as output:
    exec(compile(sample, 'ask.py', 'exec'), {})
assert http.call_count == 2 and http.call_args_list[0].args[0] == 'http://127.0.0.1:8080/v1/models'
request = http.call_args_list[1].args[0]
assert request.full_url == 'http://127.0.0.1:8080/v1/chat/completions' and request.get_method() == 'POST'
payload = json.loads(request.data)
assert payload['model'] == 'Mixed-Case-GGUF' and payload['stream'] is False
assert output.getvalue().splitlines() == ['5', "{'total_tokens': 17}"]
for slots in (2,3):
    subprocess.run([sys.executable,'examples/cache_walk.py','--slots',str(slots)],cwd=ROOT,check=True)
summary = subprocess.check_output([sys.executable,'examples/summarize.py','examples/timing-example.csv'],cwd=ROOT,text=True)
assert summary.count('last128_tok_s: 8.00')==2
json.loads((ROOT/'examples/replay-example.json').read_text('utf-8'))
print('Five languages, 42 pages, media guides, engine comparison, 8 dual-path lessons, links, downloads and fixtures OK')

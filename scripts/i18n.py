# SPDX-License-Identifier: Apache-2.0
"""Build self-contained localized editions from a checked-in translation catalog."""
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from collections import Counter
import json
import os
import re
import shutil
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from lxml import html
from ai_docs import export_docs
from community import REPO, SITE

LANGUAGES = ('en', 'zh-CN', 'ja', 'fr', 'ko')
SOURCE_LANGUAGE = 'zh-CN'
TRANSLATIONS = tuple(lang for lang in LANGUAGES if lang != SOURCE_LANGUAGE)
CHINESE = re.compile(r'[\u3400-\u9fff]')
TOKEN = re.compile(r'⟦(\d+)⟧')
JS_STRING = re.compile(r"'([^'\\\n]*[\u3400-\u9fff][^'\\\n]*)'")
MESSAGE = re.compile(r"""(["'])([^"'\n]*[\u3400-\u9fff][^"'\n]*)\1""")
CORE = frozenset('p li tr th td h1 h2 h3 h4 summary label strong small a span b button option code pre kbd'.split())
PLATFORM = {'mac': 'macOS', 'win': 'Windows', 'linux': 'Linux'}
LABELS = {
    'language': ('Language', '言語', 'Langue', '언어'),
    'agents': ('Connect your agent', 'エージェントを接続', 'Connecter un agent', '에이전트 연결'),
    'coding': ('AI Coding', 'AI コーディング', 'Programmation assistée', 'AI 코딩'),
    'agent': ('AI Agent', 'AI エージェント', 'Agent IA', 'AI 에이전트'),
    'panel': ('WiCi Infer app panel example', 'WiCi Infer のアプリ画面例',
              'Exemple du panneau d’applications WiCi Infer', 'WiCi Infer 앱 패널 예시'),
}


def put_platform_labels(document):
    for section in document.xpath('//div[@data-platform]'):
        names = ' / '.join(PLATFORM[p] for p in section.attrib.pop('data-platform').split())
        first = section[0] if len(section) else None
        if first is not None and first.tag == 'p' and first.find('strong') is not None:
            existing = first.find('strong').text_content()
            if any(p in existing for p in PLATFORM.values()):
                first.set('class', 'os-tag')
                continue
        tag = html.Element('span', {'class': 'os-tag', 'translate': 'no'})
        tag.text = names
        section.insert(0, tag)


def markdown(text, translate):
    # Keep report tables, headings, and list markers usable after translation.
    lines = []
    for line in text.splitlines():
        if line.startswith('|'):
            line = '|'.join(translate(cell) for cell in line.split('|'))
        elif not line.startswith('<!--'):
            prefix = re.match(r'^[#\- ]*(?:\d+\. )?', line)[0]
            line = prefix + translate(line[len(prefix):])
        lines.append(line)
    return '\n'.join(lines) + ('\n' if text.endswith('\n') else '')


def localize_issues(document, lang, translate=None):
    for link in document.xpath(f'//a[starts-with(@href, "{REPO}/issues/new?")]'):
        url = urlsplit(link.get('href'))
        params = []
        for key, value in parse_qsl(url.query, keep_blank_values=True):
            if key == 'body':
                if translate:
                    value = translate(value)
                value = value.replace(SITE + '#', SITE + lang + '/#')
            params.append((key, value))
        link.set('href', urlunsplit(url._replace(query=urlencode(params))))


def translate_reader(document, translate, lang):
    index = TRANSLATIONS.index(lang)
    exact = {
        'Connect your agent': LABELS['agents'][index],
        '← Connect your agent': '← ' + LABELS['agents'][index],
        'AI Coding': LABELS['coding'][index],
        'AI Agent': LABELS['agent'][index],
    }
    document.get_element_by_id('language').set('aria-label', LABELS['language'][index])
    for panel in document.xpath('//*[@aria-label="WiCi Infer 应用接入示例"]'):
        panel.set('aria-label', LABELS['panel'][index])

    def phrase(text):
        if not text:
            return text
        if text.strip() in exact:
            return text.replace(text.strip(), exact[text.strip()])
        if not CHINESE.search(text):
            return text
        padding = re.fullmatch(r'(\s*)(.*?)(\s*)', text, flags=re.S)
        before, core, after = padding.groups()
        return before + translate(core) + after

    def code(element):
        if element.getparent().tag != 'pre':
            return phrase(element.text)
        kind = element.getparent().getprevious().text
        if kind == 'TEXT':
            return '\n'.join(phrase(line) for line in element.text.split('\n'))
        def literal(match):
            quote, value = match.groups()
            result = phrase(value)
            return quote + result.replace(quote, {'"': '”', "'": '’'}[quote]) + quote
        return MESSAGE.sub(literal, element.text)

    def walk(element):
        if not isinstance(element.tag, str) or element.get('translate') == 'no' or element.tag in ('svg', 'style'):
            return
        if element.tag == 'script':
            element.text = JS_STRING.sub(lambda m: json.dumps(phrase(m[1]), ensure_ascii=False), element.text)
            return
        if element.tag == 'code':
            element.text = code(element)
            return
        if element.tag == 'textarea':
            element.text = markdown(element.text or '', phrase)
        for attr in ('aria-label', 'title', 'placeholder', 'alt'):
            if attr in element.attrib:
                element.set(attr, phrase(element.get(attr)))
        if element.tag == 'meta' and element.get('name') == 'description':
            element.set('content', phrase(element.get('content')))

        for child in element:
            walk(child)
        if element.tag == 'textarea':
            return
        children = list(element)
        if element.tag in CORE and element.tag != 'tr' and children and all(c.tag in ('a','strong','em','code','b','i','span','kbd','br','input','svg') for c in children):
            source = (element.text or '') + ''.join(f'⟦{i}⟧{c.tail or ""}' for i,c in enumerate(children))
            if not CHINESE.search(source):
                return
            result = phrase(source)
            elements = TOKEN.split(result)
            if Counter(TOKEN.findall(source)) == Counter(TOKEN.findall(result)):
                for child in children:
                    element.remove(child)
                element.text = elements[0]
                for index, tail in zip(elements[1::2], elements[2::2]):
                    child = children[int(index)]
                    child.tail = tail
                    element.append(child)
                return
        element.text = phrase(element.text)
        for child in children:
            child.tail = phrase(child.tail)

    localize_issues(document, lang, phrase)
    walk(document)
    return phrase


def prepare(source):
    doc = html.document_fromstring(source, parser=html.HTMLParser(huge_tree=True))
    # A reference should never replace the open exercise or the learner's draft.
    for a in doc.xpath('//a[starts-with(@href,"https://") or starts-with(@href,"http://")]'):
        a.set('target', '_blank')
        a.set('rel', 'noopener noreferrer')
        if '↗' not in a.text_content():
            a.set('data-outbound', '')
    put_platform_labels(doc)
    return doc


def exercise_files(document, root, phrase=None):
    # Package only files that the course links to, never local scratch files.
    names = set(document.xpath('//article//a[starts-with(@href,"exercises/")]/@download'))
    names.discard('InferSSD-exercises.zip')
    for name in sorted(names):
        data = (root/'examples'/name).read_bytes()
        if phrase and name in ('report.md', 'replay.py', 'replay-example.json'):
            raw = data.decode('utf8')
            if name == 'report.md':
                raw = markdown(raw, phrase)
            else:
                raw = MESSAGE.sub(lambda m: m[1]+json.dumps(phrase(m[2]),ensure_ascii=False)[1:-1]+m[1], raw)
            data = raw.encode()
        yield name, data


def write_exercises(document, root, folder, phrase):
    dest = folder/'exercises'
    dest.mkdir(exist_ok=True)
    with ZipFile(dest/'InferSSD-exercises.zip', 'w') as kit:
        for name, data in exercise_files(document, root, phrase):
            (dest/name).write_bytes(data)
            kit.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        for name in ('LICENSE', 'NOTICE', 'AGENTS.md', 'agent.md'):
            kit.writestr(ZipInfo(name), (root/name).read_bytes(), compress_type=ZIP_DEFLATED)


def collect(source, root):
    keys = {}
    doc = prepare(source)
    phrase = translate_reader(doc, lambda text: keys.setdefault(text, text), 'en')
    list(exercise_files(doc, root, phrase))
    return keys


def publish(source, root, out):
    if os.environ.get('INFERSSD_COLLECT_TRANSLATIONS') == '1':
        (out / 'messages.json').write_text(json.dumps(collect(source, root), ensure_ascii=False, indent=2), encoding='utf-8')
        return
    # The unqualified entry is a complete English reader even when opened offline.
    # Only publish explicitly referenced samples. Keep the media outside the HTML.
    published_media = set()
    guide = (root / 'agent.md').read_text('utf8')
    for name in ('agent.md', 'AGENTS.md'):
        shutil.copyfile(root / name, out / name)
    # Explicit language URLs always win over the saved preference.
    for directory in ('', *LANGUAGES):
        lang = directory or LANGUAGES[0]
        doc = prepare(source)
        doc.set('lang', lang)
        if not directory:
            doc.set('data-default-entry', '')
        folder = out / directory
        folder.mkdir(exist_ok=True)
        phrase = None
        if lang != SOURCE_LANGUAGE:
            catalog = json.loads((root/'locales'/f'{lang}.json').read_text(encoding='utf-8'))
            phrase = translate_reader(doc, catalog.__getitem__, lang)
        else:
            localize_issues(doc, lang)
        doc.get_element_by_id('language').find(f'option[@value="{lang}"]').set('selected', 'selected')
        write_exercises(doc, root, folder, phrase)
        doc.get_element_by_id('coach-download').set('href', ('../' if directory else '') + 'learn-inferssd.zip')
        head = doc.find('head')
        for available in LANGUAGES:
            head.append(html.Element('link', rel='alternate', hreflang=available, href=SITE+available+'/'))
        head.append(html.Element('link', rel='alternate', hreflang='x-default', href=SITE))
        canonical = SITE + lang + '/'
        head.append(html.Element('link', rel='canonical', href=canonical))
        doc.get_element_by_id('guide-open').set('href', ('../' if directory else '') + 'agent.md')
        export_docs(doc, folder, canonical, guide)
        # Source guides, localized readers and the canonical Markdown URLs all
        # resolve ../assets from a subdirectory. Only the root reader differs.
        for node in doc.xpath('//article//img | //article//video | //article//a'):
            for attr in ('src', 'poster', 'href'):
                path = node.get(attr, '')
                if not path.startswith('../assets/media/'):
                    continue
                if not re.fullmatch(r'\.\./assets/media/[a-z0-9-]+\.(png|mp4)', path):
                    raise ValueError(f'Invalid media path: {path}')
                asset = path.removeprefix('../')
                if asset not in published_media:
                    (out/asset).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(root/'docs'/asset, out/asset)
                    published_media.add(asset)
                if not directory:
                    node.set(attr, asset)
        (folder/'index.html').write_text(html.tostring(doc, encoding='unicode', doctype='<!doctype html>'), encoding='utf-8')

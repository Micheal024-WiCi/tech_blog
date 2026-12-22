# SPDX-License-Identifier: Apache-2.0
"""Export the localized, public reading material before the browser adds private state."""
import json
import re
from urllib.parse import urljoin

from lxml import html

SKIP = {'page-links', 'bottom', 'bar', 'sheet', 'journal', 'app-filter', 'lesson-tools',
        'lesson-footer', 'lab', 'placement', 'routes', 'first-read', 'trail', 'welcome-label', 'tag', 'exercise-kit'}
IGNORE = {'input', 'textarea', 'output', 'style', 'script', 'svg', 'img', 'form', 'select', 'button'}


def markdown(element, base, exercise=False):
    def inline(text):
        return ' '.join(text.splitlines()).strip() if text and '\n' in text else text or ''

    def render(node):
        tag = node.tag
        classes = set(node.get('class', '').split())
        if tag == 'img' and node.get('src', '').startswith('../assets/media/'):
            return f'\n\n![{node.get("alt", "")}]({urljoin(base, node.get("src"))})\n\n'
        if not isinstance(tag, str) or tag in IGNORE or classes & SKIP or node.get('id') == 'no-apps':
            return ''
        if tag == 'details' and exercise:
            return ''  # Keep the two learning paths separate and omit the worked solutions.
        if 'task' in classes:
            # Only the task brief and its acceptance criteria can reach AI.
            # The walkthrough may contain a full solution outside <details>.
            brief = node.find('.//div[@class="assignment"]')
            return render(node.find('h2')) + '\n\n'.join(
                render(item).strip() for item in [brief.find('span'), *brief.findall('p')[:2]])
        if tag == 'pre':
            bar = node.getprevious()
            language = bar.text if bar is not None and bar.get('class') == 'bar' else ''
            return '\n\n```' + language.lower() + '\n' + node.text_content().rstrip() + '\n```\n\n'
        if tag == 'code':
            return '`' + node.text_content() + '`'
        if tag == 'table':
            rows = []
            for row in node.xpath('.//tr'):
                cells = [render(cell).strip().replace('|', r'\|').replace('\n', ' ')
                         for cell in row.xpath('./th|./td')]
                rows.append('| ' + ' | '.join(cells) + ' |')
                if len(rows) == 1:
                    rows.append('|' + ' --- |' * len(cells))
            return '\n\n' + '\n'.join(rows) + '\n\n'
        if tag == 'br':
            return '  \n'
        if 'predict' in classes:
            return '\n' + ''.join('- ' + b.text_content().strip() + '\n' for b in node.findall('button'))
        if 'page-cells' in classes:
            values = [s.text_content() for s in node.findall('div/span')]
            rows = [' '.join(values[i:i+8]) for i in range(0, len(values), 8)]
            return '\n\n' + '\n'.join('    ' + row for row in rows) + '\n\n'
        value = inline(node.text) + ''.join(render(c) + inline(c.tail) for c in node)
        text = value.strip()
        if not text:
            return ''
        if tag == 'a':
            url = urljoin(base, node.get('href', ''))
            if not url.startswith(('http://', 'https://')):
                return text
            name = node.find('.//*[@class="app-name"]')
            if name is not None:
                text = name.text_content().strip().rstrip('›')
            link = '[' + ' '.join(text.split()) + '](' + url + ')'
            if 'welcome-step' in classes or node.getparent().get('class', '').split(' ')[0] in (
                    'agent-grid', 'entrance', 'welcome-actions', 'guide-shortcuts'):
                return '- ' + link + '\n'
            return link
        if tag in ('h1', 'h2', 'h3', 'h4'):
            return '\n\n' + '#' * int(tag[1]) + ' ' + text + '\n\n'
        if tag == 'span' and node.getparent().tag == 'h2':
            return text + ' '
        if tag == 'b' and node.getparent().get('class') == 'welcome-step':
            return ''
        if tag == 'li':
            prefix = '1. ' if node.getparent().tag == 'ol' else '- '
            return prefix + text + '\n'
        if tag == 'strong':
            return '**' + text + '**'
        if tag in ('p', 'div', 'section', 'ol', 'ul', 'summary', 'blockquote', 'details', 'figure', 'figcaption') or 'os-tag' in classes:
            return '\n\n' + text + '\n\n'
        if tag == 'small':
            return '' if node.xpath('ancestor::*[@class="hero" or @class="agent-title"]') else ' ' + text + ' '
        return value

    return re.sub(r'\n{3,}', '\n\n', render(element).strip()) + '\n'


def export_docs(doc, folder, base, guide):
    dest = folder/'md'
    dest.mkdir(exist_ok=True)
    index = ['# InferSSD', '', f'- [agent.md]({urljoin(base, "../agent.md")})']
    pages = {}
    kernel_tasks = {}
    full = [guide.strip()]
    for article in doc.xpath('//article'):
        slug = article.get('id')
        title = article.find('.//h1').text_content().strip()
        url = base + '#' + slug
        body = markdown(article, base, exercise=article.find('.//div[@class="lesson"]') is not None)
        task = article.find('.//section[@class="task"]')
        if task is not None:
            key = task.find('h2').get('id')
            pages[key] = f'# {title}\n\n' + markdown(task, base, exercise=True) + f'\n<{base}#{key}>\n'
            index.append(f'  - [PR · {title}]({base}md/{key}.md)')
        for section in article.xpath('./div[@class="lesson"]/section[@class="kernel"]'):
            heading = section.find('h2')
            # Reading the full chapter is opt-in. The default experiment omits solutions.
            kernel_tasks[heading.get('id')] = markdown(section, base, exercise=True).strip()
        pages[slug] = body.rstrip() + '\n\n<' + url + '>\n'
        full.append(pages[slug])
        index.append(f'- [{title}]({base}md/{slug}.md)')
        for path in article.xpath('.//section[@data-path]'):
            key = path.get('id')
            pages[key] = f'# {title}\n\n' + markdown(path, base, exercise=True) + f'\n<{base}#{key}>\n'
            index.append(f'  - [{path.find("h3").text_content()}]({base}md/{key}.md)')
    for key, content in pages.items():
        (dest/f'{key}.md').write_text(content, encoding='utf8', newline='\n')
    (folder/'llms.txt').write_text('\n'.join(index) + '\n', encoding='utf8', newline='\n')
    (folder/'llms-full.txt').write_text('\n\n'.join(full), encoding='utf8', newline='\n')
    # Directly opened index.html must also support copying without a network request.
    rules = html.Element('script', type='application/json', id='agent-guide')
    rules.text = json.dumps(guide, ensure_ascii=False).replace('<', r'\u003c')
    doc.find('body').append(rules)
    data = html.Element('script', type='application/json', id='public-docs')
    data.text = json.dumps(pages, ensure_ascii=False).replace('<', r'\u003c')
    doc.find('body').append(data)
    tasks = html.Element('script', type='application/json', id='kernel-tasks')
    tasks.text = json.dumps(kernel_tasks, ensure_ascii=False).replace('<', r'\u003c')
    doc.find('body').append(tasks)

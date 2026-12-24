# SPDX-License-Identifier: Apache-2.0
"""Run against the same subdirectory and hash URLs used by GitHub Pages."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import re
from threading import Event, Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright, expect


class Site(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/tech_blog/zh-CN/?slow':
            data = (Path(self.directory)/'zh-CN/index.html').read_bytes()
            split = data.index(b'id="public-docs"') + 512
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data[:split])
            self.server.finish_materials.wait(12)
            self.wfile.write(data[split:])
            return
        asset = re.fullmatch(r'/tech_blog/(agent\.md|assets/media/[a-z0-9-]+\.(?:png|mp4)|learn-inferssd\.zip|(?:(?:en|zh-CN|ja|fr|ko)/)?(?:exercises/[\w-]+\.\w+|course-pr-template\.md))', urlsplit(self.path).path)
        if asset:
            self.path = '/' + asset[1]
            return super().do_GET()
        match = re.fullmatch(r'/tech_blog/((?:en|zh-CN|ja|fr|ko)/)?(?:index\.html)?', self.path.split('?')[0])
        if not match:
            return self.send_error(404)
        self.path = '/' + (match[1] or '') + 'index.html'
        super().do_GET()

    def __init__(self, *args, **kw):
        super().__init__(*args, directory=str(Path(__file__).resolve().parents[1]/'dist'), **kw)


def check_paths(page, base):
    for route in ('start', 'source'):
        page.goto(base+'#home')
        page.locator(f'.entrance a[href="#c00-{route}"]').click()
        expect(page.locator('#notebook b')).to_have_text('0 / 8')
        page.reload()
        expect(page.locator('#c00 .route-tabs')).to_be_in_viewport()
        for i, answer in enumerate([1,0,1,0,1,0,1,0]):
            slug = f'#c{i:02}'
            path = page.locator(slug + '-' + route)
            expect(path).to_be_visible()
            expect(page.locator(slug+'-kernel')).to_be_visible()
            expect(page.locator(slug+' .route-tabs [aria-current]')).to_have_attribute('data-route',route)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), (slug,route)
            expect(page.locator(slug+' .lesson [data-coach]')).to_have_count(0)
            opener = page.locator('#open-ai')
            expect(opener).to_be_in_viewport()
            opener.click()
            expect(page.locator('dialog[open]')).to_have_count(1)
            expect(page.locator('#ai-scope')).to_have_value('exercise')
            expect(page.locator('#md-open')).to_have_attribute('href', f'md/c{i:02}-{route}.md')
            page.keyboard.press('Escape')
            expect(opener).to_be_focused()
            if route == 'start':
                quiz = path.locator('.predict')
                choices = quiz.locator('button')
                choices.nth(1-answer).click()
                expect(quiz.locator('output')).to_contain_text('再试一次')
                assert '？' in quiz.locator('output').inner_text()
                if i == 0:
                    expect(quiz.locator('output')).to_contain_text('收起 1')
                if i == 3:
                    assert path.locator('.page-cells .edge').all_text_contents() == ['9','16']
                choices.nth(answer).click()
                expect(quiz).to_have_class(re.compile('correct'))
                expect(path.locator('details').first).to_have_attribute('open','')
            journal = page.locator(slug + '-journal')
            entry = journal.locator('label:has(.field-name) textarea')
            expect(entry).to_have_value('')
            assert entry.get_attribute('placeholder')
            entry.fill(f'{route}-note-{i}')
            expect(page.locator('#notebook b')).to_have_text(f'{i+1} / 8')
            target = f'#c{i+1:02}-{route}' if i < 7 else '#c07-journal'
            expect(page.locator('#resume')).to_have_attribute('href',target)
            if i < 7:
                journal.locator('.next-path').click()
        page.locator('.draft-title').fill('docs: test ' + route)
        repo = page.locator('#draft-repo')
        expect(repo).to_have_value('tutorial')
        target = 'course-pr-template.md'
        page.reload()
        expect(page.locator('#draft-template')).to_have_attribute('href', target)
        expect(page.locator('#reading progress')).to_have_attribute('value','8')
        expect(page.locator('#resume')).to_have_attribute('href','#c07-journal')
        expect(page.locator('.journal-done')).to_be_visible()
        notes = page.locator('.review-notes textarea')
        expect(notes).to_have_count(8)
        for i in range(8):
            expect(notes.nth(i)).to_have_value(f'{route}-note-{i}')
        notes.nth(1).fill('revised')
        with page.expect_download() as download:
            page.locator('.export').click()
        text = download.value.path().read_text(encoding='utf-8')
        assert text.startswith('# docs: test ' + route) and 'revised' in text
        canonical = page.locator('link[rel="canonical"]').get_attribute('href')
        assert text.strip().endswith(canonical + target)
        assert 'Micheal024-WiCi/tech_blog' in page.locator('#draft-guidance').inner_text()
        assert text.count(route + '-note-') == 7 and text.count('-note-') == 7
        assert notes.first.get_attribute('placeholder') not in text
        assert download.value.suggested_filename == f'InferSSD-course-{route}-draft.md'
        repo.select_option('engine')
        expect(page.locator('.draft-title')).to_have_value('')
        expect(page.locator('.review-notes')).to_be_hidden()
        expect(page.locator('.export')).to_be_disabled()
        page.locator('.draft-title').fill('scripts: reproduce ' + route)
        page.locator('[data-key=reproduction]').fill('engine-only-' + route)
        expect(page.locator('.export')).to_be_disabled()
        page.locator('[data-key=duplicates]').fill('checked tickets')
        page.reload()
        expect(repo).to_have_value('engine')
        expect(page.locator('#draft-template')).to_have_attribute('href',
            'https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md')
        with page.expect_download() as download:
            page.locator('.export').click()
        assert download.value.suggested_filename == f'InferSSD-engine-{route}-draft.md'
        upstream = download.value.path().read_text(encoding='utf-8')
        assert upstream.startswith('# scripts: reproduce ' + route) and 'engine-only-' + route in upstream
        assert 'checked tickets' in upstream and 'wici-ai/inferssd' in upstream
        assert all(s not in upstream for s in ('revised', 'test '+route, '-note-', 'tech_blog'))
        repo.select_option('tutorial')
        expect(page.locator('.draft-title')).to_have_value('docs: test ' + route)
        expect(notes.nth(1)).to_have_value('revised')
        expect(page.locator('#notebook b')).to_have_text('8 / 8')
        page.locator('#c07-journal a[href="#contribute-4"]').click()
        expect(page.locator('#contribute-4')).to_be_in_viewport()
    page.goto(base+'#c00-start')
    expect(page.locator('#c00-journal textarea')).to_have_value('start-note-0')
    page.locator('#menu').click()
    page.locator('#notebook').click()
    expect(page.locator('#c07-journal')).to_be_in_viewport()
    expect(page.locator('.review-notes textarea').nth(1)).to_have_value('revised')


def check_comparison(page):
    page.locator('#home .entry-compare').click()
    expect(page.locator('#compare')).to_be_visible()
    expect(page.locator('#community [href="#compare"]')).to_have_class('active')
    base = page.url.split('#')[0]
    for i in range(8):
        target = f'#c{i:02}-kernel'
        page.locator(f'#compare a[href="{target}"]').click()
        expect(page.locator(target)).to_be_in_viewport()
        expect(page.locator(f'#contents a[href="{target}"]')).to_have_class('here')
        page.go_back()
        expect(page.locator('#compare')).to_be_visible()
    page.goto(base+'#c02-kernel')
    for row, count in (('7,3',2),('5,9',4),('7,9',3)):
        page.locator('#second-row').select_option(row)
        expect(page.locator('#route-count')).to_have_text(str(count))
        expect(page.locator('#route-saved')).to_have_text(str(4-count))
    page.goto(base+'#c04-kernel')
    page.locator('#arrival').press('Home')
    for t in range(2,11):
        if t>2:
            page.locator('#arrival').press('ArrowRight')
        expect(page.locator('#wait-ms')).to_have_text(f'{t+5} ms')
        expect(page.locator('#staged-ms')).to_have_text(f'{max(6,t)+1} ms')
        expect(page.locator('#saved-ms')).to_have_text(f'{min(t-2,4)} ms')
    page.locator('#overlap-reset').click()
    expect(page.locator('#down-ms')).to_have_text('7 ms')
    page.goto(base+'#c05-kernel')
    expect(page.locator('#plan-time')).to_have_text('220 μs')
    for value, count, end in ((1,4,44), (15,3,100), (450,0,400), (100,2,220)):
        page.locator('#plan-presets').get_by_role('button',name=str(value),exact=True).click()
        expect(page.locator('#plan-gpu')).to_have_text(str(count))
        expect(page.locator('#plan-time')).to_have_text(f'{end} μs')
        expect(page.locator('#plan-delta')).to_have_text(f'{400-end} μs')
        expect(page.locator('#plan-rows .chosen')).to_contain_text(f'GPU × {count}')
    page.locator('#plan-slots').select_option('1')
    expect(page.locator('#plan-time')).to_have_text('300 μs')
    expect(page.locator('#plan-rows .unavailable')).to_have_count(3)
    page.locator('#plan-slots').select_option('0')
    expect(page.locator('#plan-cpu')).to_have_text('4')
    page.locator('#plan-reset').click()
    expect(page.locator('#plan-time')).to_have_text('220 μs')
    page.locator('#c05 .kernel details').last.locator('summary').click()
    expect(page.locator('#c05 [download="compare_placement.cpp"]')).to_be_visible()
    for i in range(1,7):
        page.goto(base+f'#compare-{i}')
        page.reload()
        expect(page.locator(f'#c{i+1:02}-kernel')).to_be_in_viewport()
    page.goto(page.url.split('#')[0]+'#home')


def check_coach(browser, root):
    base = root + 'zh-CN/'
    # Intercept writes so the test never changes the system clipboard.
    reader = browser.new_page(viewport={'width': 375, 'height': 780})
    errors = []
    reader.on('pageerror', lambda error: errors.append(str(error)))
    reader.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value: {
        writeText: async text => {if (window.deny) throw Error('blocked'); window.copied = text}
    }})""")
    reader.goto(base)
    reader.locator('#home [data-coach]').click()
    expect(reader.locator('#ai-local')).to_have_attribute('aria-pressed','true')
    expect(reader.locator('#first-question')).to_be_visible()
    reader.locator('[data-study-tools="choose"]').click()
    popup = reader.locator('#coach')
    expect(popup).to_be_visible()
    expect(reader.locator('#coach-chapter option')).to_have_count(8)
    reader.locator('#coach-chapter').select_option('c04')
    reader.locator('#coach-visit').click()
    expect(reader.locator('#c04-start')).to_be_visible()
    reader.locator('#c04-journal textarea').fill('private-note')
    reader.reload()
    reader.locator('#open-ai').click()
    expect(reader.locator('#ai-scope')).to_have_value('exercise')
    expect(reader.locator('#md-open')).to_have_attribute('href', 'md/c04-start.md')
    assert 'private-note' not in reader.locator('#ai-preview').input_value()
    reader.locator('[data-study-tools="choose"]').click()
    preview = reader.locator('#coach-preview')
    assert 'private-note' not in preview.input_value()
    assert '#c04-start' in preview.input_value() and '探测 4' in preview.input_value()
    reader.locator('#coach-step').fill('my-step')
    reader.locator('#coach-copy').click()
    assert reader.evaluate('window.copied') == preview.input_value()
    assert 'my-step' in preview.input_value()
    assert preview.input_value().index('/agent.md') < preview.input_value().index('my-step')
    reader.locator('#coach-route').select_option('source')
    assert 'my-step' not in preview.input_value() and '376832' in preview.input_value()
    assert '125611' not in preview.input_value()
    reader.evaluate('window.deny = true')
    reader.locator('#coach-copy').click()
    expect(reader.locator('#coach-status')).to_contain_text('手动复制')
    assert preview.evaluate('el => el.selectionStart === 0 && el.selectionEnd === el.value.length')
    reader.locator('#coach-install summary').click()
    with reader.expect_download() as download:
        reader.locator('#coach-download').click()
    assert download.value.suggested_filename == 'learn-inferssd.zip'
    assert download.value.path().read_bytes() == (Path(__file__).resolve().parents[1]/'dist/learn-inferssd.zip').read_bytes()
    reader.locator('#coach-visit').click()
    expect(reader.locator('#c04-source')).to_be_visible()
    for suffix in ('en/', 'zh-CN/', 'ja/', 'fr/', 'ko/'):
        reader.goto(root + suffix + '#c07-source')
        reader.locator('#open-ai').click()
        reader.locator('[data-study-tools="choose"]').click()
        assert preview.input_value().find('/tech_blog/' + suffix + '#c07-source') >= 0
        assert popup.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
        reader.locator('#coach-chapter').select_option('c02')
        assert '#c02-source' in preview.input_value()
        reader.keyboard.press('Escape')
        expect(popup).to_be_hidden()
        expect(preview).to_have_value('')
    for client in ('deepseek-harness', 'opencode', 'claude-code'):
        reader.goto(base + '#agent-' + client)
        reader.locator('#agent-' + client + ' [data-coach]').click()
        expect(reader.locator('#coach-download')).to_be_in_viewport()
        reader.keyboard.press('Escape')
    reader.close()
    assert not errors, errors
    print('Tutor navigation, private notes, clipboard fallback and package download OK')


def check_local_coaching(browser, root):
    page = browser.new_page(viewport={'width': 375, 'height': 805})
    page.add_init_script("""window.sent = [];
        window.open = url => window.sent.push(url);
        window.fetch = async (url, options) => {
            if (url.endsWith('models')) return Response.json({data: [{id:'local'}]});
            window.promptSent = JSON.parse(options.body).messages[0].content;
            return Response.json({choices: [{message:{content:window.answer},finish_reason:'stop'}]});
        }""")
    preview = page.locator('#ai-preview')
    ask = page.locator('#ask-hint')
    result = page.locator('#hint-result')
    choices = page.locator('#step-choices button')
    valid = {
        'zh-CN': 'C 轮后，两槽缓存和三槽缓存哪一种保留了专家 4？',
        'en': 'Which cache kept expert 4 after round C, the two-slot or the three-slot cache?',
        'fr': 'Quel cache a gardé l’expert 4 après le tour C, celui à deux ou à trois places ?',
        'ja': 'C ラウンド後もエキスパート 4 を保持したのは 2 スロットと 3 スロットのどちらですか？',
        'ko': 'C 라운드 후 전문가 4가 남은 곳은 두 칸 캐시와 세 칸 캐시 중 어디인가요?',
    }
    for lang, question in valid.items():
        base = root + lang + '/?private-query'
        page.goto(base + '#c00-start')
        page.locator('#c00-journal textarea').first.fill('private-note')
        page.locator('#open-ai').click()
        task = preview.input_value()
        assert task.splitlines()[0].endswith(' · ' + lang)
        assert 'agent.md' in task.splitlines()[1] and all(n in task for n in '123')
        assert all(x not in task for x in ('tech_blog', 'wici-ai/', 'private-', 'https://'))
        assert not page.evaluate('window.sent.length || window.promptSent')
        page.locator('#local-send').click()
        assert parse_qs(urlsplit(page.evaluate('window.sent[0]')).query) == {'q': [task]}
        page.locator('#ai-external').click()
        assert '/agent.md' in preview.input_value()
        page.locator('#ai-local').click()
        page.locator('[data-intent=contribute]').click()
        assert 'tech_blog' in preview.input_value() and 'wici-ai/inferssd' in preview.input_value()
        page.locator('[data-intent=practice]').click()
        expect(preview).to_have_value(task)
        page.keyboard.press('Escape')
        page.goto(base + '#c04-start')
        page.locator('#open-ai').click()
        expect(page.locator('#step-count')).to_have_text('1 / 6')
        for index in (1, 2, 0, 1):
            choices.nth(index).click()
        expect(page.locator('#step-count')).to_have_text('5 / 6')
        cue = preview.input_value()
        page.locator('#ai-close').click()
        page.locator('#open-ai').click()
        expect(page.locator('#step-count')).to_have_text('5 / 6')
        expect(preview).to_have_value(cue)
        assert not page.evaluate('window.promptSent')
        assert '4' in cue and 'private-' not in cue
        if lang == 'zh-CN':
            assert '两槽' in cue and '三槽' in cue
        for invented in ('在 C 轮结束时，专家 4 被哪一组（Group A、B 或 C）保留在缓存中？',
                         '两槽和三槽中，专家 4 在 Ａ 组还是 Ｂ 组？',
                         'Which cache kept expert 4, group A (two slots) or group B (three slots)?'):
            page.evaluate('s => window.answer = s', invented)
            ask.click()
            expect(result).to_contain_text('4')
            expect(result).not_to_contain_text(invented)
            expect(page.locator('#hint-origin')).to_have_text('')
            assert page.evaluate('window.promptSent') == cue
        page.evaluate('s => window.answer = s', question)
        ask.click()
        expect(result).to_have_text(question)
        expect(page.locator('#hint-origin')).not_to_have_text('')
        choices.nth(2).click()
        expect(page.locator('#step-count')).to_have_text('6 / 6')
        expect(result).to_be_hidden()
        page.keyboard.press('Escape')
    page.close()
    print('Short first lesson, scoped handoff and probe hint validation in five languages OK', flush=True)


def check_step_resume(browser, root):
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    base = root + 'zh-CN/#'
    opener = page.locator('#open-ai')
    choices = page.locator('#step-choices button')
    count = page.locator('#step-count')
    preview = page.locator('#ai-preview')
    feedback = page.locator('#step-feedback')
    reset = page.locator('#step-reset')

    page.goto(base + 'c04-start')
    opener.click()
    choices.nth(2).click()
    retry = preview.input_value()
    page.keyboard.press('Escape')
    opener.click()
    expect(choices.nth(2)).to_have_attribute('aria-pressed', 'true')
    expect(feedback).to_contain_text('3 在本轮也要用')
    expect(preview).to_have_value(retry)
    choices.nth(1).click()
    expect(count).to_have_text('2 / 6')
    question = page.locator('#first-question').inner_text()
    page.reload()
    opener.click()
    expect(count).to_have_text('2 / 6')
    expect(page.locator('#first-question')).to_have_text(question)
    expect(feedback).to_contain_text('答对了')

    # The PR exercise, preparation choices and beginner exercise are independent.
    page.locator('#ai-scope').select_option('c04-pr')
    expect(count).to_have_text('1 / 3')
    choices.nth(1).click()
    page.keyboard.press('Escape')
    page.goto(base + 'c04-pr')
    opener.click()
    expect(count).to_have_text('2 / 3')
    page.locator('#ai-external').click()
    page.locator('#ai-local').click()
    expect(count).to_have_text('2 / 3')
    reset.click()
    page.keyboard.press('Escape')
    page.reload()
    opener.click()
    expect(count).to_have_text('1 / 3')
    expect(reset).to_be_hidden()
    page.keyboard.press('Escape')

    for chapter in range(8):
        slug = f'c{chapter:02}'
        page.goto(base + slug + '-pr')
        prepare = page.locator(f'#{slug} [data-prepare-pr]')
        prepare.click()
        expect(feedback).to_be_empty()
        choices.last.click()
        page.locator('#ai-close').click()
        prepare.click()
        expect(choices.last).to_have_attribute('aria-pressed', 'true')
        expect(feedback).to_contain_text('避免重复提交')
        expect(preview).to_have_value(re.compile('确认你安装的版本包含修复'))
        page.keyboard.press('Escape')

    page.goto(base + 'c04-source')
    opener.click()
    expect(count).to_be_empty()
    expect(choices).to_have_count(0)
    page.keyboard.press('Escape')
    page.goto(base + 'c04-start')
    opener.click()
    expect(count).to_have_text('2 / 6')
    key = 'infer-coach-v1:zh-CN:c04-start:exercise:practice'
    assert json.loads(page.evaluate('k => localStorage.getItem(k)', key)) == {'index': 1, 'choice': -1}
    for invalid in ('{', '{"index":2,"choice":99}', '{"index":7,"choice":-1}'):
        page.evaluate('([k,v]) => localStorage.setItem(k,v)', [key, invalid])
        page.reload()
        opener.click()
        expect(count).to_have_text('1 / 6')
        expect(reset).to_be_hidden()
    # A failed write must not lose progress when the dialog closes.
    page.evaluate("() => { Storage.prototype.setItem = () => { throw Error('quota') } }")
    choices.nth(1).click()
    page.keyboard.press('Escape')
    opener.click()
    expect(count).to_have_text('2 / 6')
    page.close()
    assert not errors, errors
    print('Coaching resume, retry, reset and chapter isolation OK', flush=True)


def check_local_study(browser, root):
    # Intercept every navigation and clipboard write. No model, clipboard or
    # running loopback service is needed on the test machine.
    page = browser.new_page(viewport={'width': 375, 'height': 805})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script("""window.opened = [];
        window.open = (...args) => window.opened.push(args);
        Object.defineProperty(navigator, 'clipboard', {value: {
            writeText: async text => {if (window.deny) throw Error('blocked'); window.copied = text}
        }})""")
    page.goto(root + 'zh-CN/?private-query#c04-start')
    page.locator('#c04-journal textarea').fill('private-journal')
    page.locator('#open-ai').click()
    preview = page.locator('#ai-preview')
    scope = page.locator('#ai-scope')
    send = page.locator('#local-send')
    port = page.locator('#local-port')
    blank = page.locator('#local-blank')
    expect(page.locator('#ai-local')).to_have_attribute('aria-pressed', 'true')
    expect(page.locator('#providers a[href]')).to_have_count(0)
    expect(scope).to_have_value('exercise')
    expect(port).to_have_value('8080')
    assert '探测 4' in preview.input_value() and 'private-' not in preview.input_value()
    page.locator('[data-intent="practice"]').click()
    prompt = preview.input_value()
    assert '带我实操' in prompt and 'private-' not in prompt and 'https://' not in prompt
    assert 'agent.md' in prompt.splitlines()[1] and prompt.index('agent.md') < prompt.index('探测 4')
    page.locator('#ai-copy').click()
    assert page.evaluate('window.copied') == prompt
    assert page.evaluate('window.opened') == []
    blank.click()
    assert page.evaluate('window.opened') == [['http://127.0.0.1:8080/?new_chat=true#/', '_blank', 'noopener,noreferrer']]
    for invalid in ('0', '65536', '', '80/path', '8080@evil.test', '1e3'):
        port.fill(invalid)
        expect(send).to_be_disabled()
        expect(blank).to_be_disabled()
    port.fill('9090')
    send.click()
    opened = page.evaluate('window.opened')
    assert len(opened) == 2
    url = urlsplit(opened[-1][0])
    assert (url.scheme, url.netloc, url.path) == ('http', '127.0.0.1:9090', '/')
    assert parse_qs(url.query) == {'q': [prompt]}
    assert opened[-1][1:] == ['_blank', 'noopener,noreferrer']
    scope.select_option('all')
    expect(send).to_be_hidden()
    expect(page.locator('#local-warning')).to_be_visible()
    expect(blank).to_be_enabled()
    page.locator('#ai-copy').click()
    complete = page.evaluate('window.copied')
    assert complete == preview.input_value() and 'private-' not in complete
    assert 'test_slot_budget.py' in complete
    scope.select_option('exercise')
    page.evaluate('window.deny = true')
    page.locator('#ai-copy').click()
    assert preview.evaluate('el => el.selectionEnd === el.value.length && el.selectionStart === 0')
    assert len(page.evaluate('window.opened')) == 2
    page.keyboard.press('Escape')
    page.goto(root + 'zh-CN/#api-2')
    page.locator('#open-ai').click()
    expect(scope).to_have_value('api-2')
    assert 'urllib.request' in preview.input_value() and 'get("usage")' in preview.input_value()
    assert preview.input_value().count('```') == 2
    page.keyboard.press('Escape')
    for lang in ('en', 'zh-CN', 'ja', 'fr', 'ko'):
        page.goto(root + lang + '/#c04-source')
        page.reload()
        page.locator('#open-ai').click()
        prompt = preview.input_value()
        assert '376832' in prompt and '125611' not in prompt and 'private-' not in prompt
        assert prompt.splitlines()[0].endswith(' · ' + lang)
        assert page.locator('#handoff').evaluate('el => el.scrollWidth <= el.clientWidth + 1'), lang
        send.click()
        assert parse_qs(urlsplit(page.evaluate('window.opened.at(-1)[0]')).query) == {'q': [prompt]}
        page.keyboard.press('Escape')
    page.close()
    assert not errors, errors
    print('Local study, explicit send, port validation, materials and copy fallback OK')


def check_early_click(browser, root, server):
    server.finish_materials = Event()
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    try:
        page.goto(root+'zh-CN/?slow#c04-start', wait_until='commit')
        page.locator('#open-ai').click(timeout=6000)
        expect(page.locator('#open-ai')).to_have_attribute('aria-busy','true',timeout=2500)
    finally:
        server.finish_materials.set()
    expect(page.locator('#handoff')).to_be_visible()
    expect(page.locator('#ai-preview')).to_have_value(re.compile('先让我比较 C 轮'))
    assert not errors, errors
    page.close()
    print('One click during partial lesson delivery opens the correct prompt OK')


def check_first_visit(browser, root):
    page = browser.new_page()
    # Keep CI off the user's model. Simulate a stalled loopback and shorten only its deadline.
    page.add_init_script("""const schedule = window.setTimeout;
    window.setTimeout = (fn, ms, ...args) => schedule(fn, window.faster && ms === 45000 ? 25 : ms, ...args);
    window.calls = [];
    window.fetch = async (url, options) => {
        window.calls.push([url, options.body, options.credentials, options.referrerPolicy, options.redirect]);
        if (window.stall) return new Promise((resolve, reject) =>
            options.signal.addEventListener('abort', () => { window.aborted = true; reject(Error()) }));
        if (url.endsWith('models')) return Response.json({data: [{id:'local'}]});
        return Response.json({choices: [{message:{content:window.answer || '先看哪一轮？'},finish_reason:window.reason || 'stop'}]});
    }""")
    base = root + 'zh-CN/'
    page.goto(base + '#c04-start')
    page.locator('#c04-start .predict button').nth(1).click()
    page.goto(base + '#home')
    page.reload()
    expect(page.locator('#resume')).to_be_in_viewport()
    expect(page.locator('#resume')).to_have_attribute('href','#c04-start')
    page.locator('#resume').click()
    expect(page.locator('#c04-start .predict')).to_have_class(re.compile('correct'))
    page.locator('#c04-journal textarea').fill('private-note')
    page.goto(base + '#home')
    page.reload()
    expect(page.locator('#resume')).to_have_attribute('href','#c05-start')
    expect(page.locator('#pr-next output')).to_have_text('0 / 24')
    page.goto(base + '#c04-pr')
    page.locator('#open-ai').click()
    expect(page.locator('#ai-scope')).to_have_value('c04-pr')
    expect(page.locator('#first-question')).to_contain_text('B 轮')
    page.locator('#local-port').fill('18086')
    preview = page.locator('#ai-preview').input_value()
    assert 'B 轮' in preview and all(s not in preview for s in ('private-note','expected_slots','参考补丁','assert ','diff --git'))
    assert page.evaluate('window.calls') == []
    ask, result = page.locator('#ask-hint'), page.locator('#hint-result')
    ask.click()
    expect(result).to_have_text('先看哪一轮？')
    calls = page.evaluate('window.calls')
    assert [c[0] for c in calls] == ['http://127.0.0.1:18086/v1/'+s for s in ('models','chat/completions')]
    assert all(c[2:] == ['omit','no-referrer','error'] for c in calls)
    body = json.loads(calls[1][1])
    assert body['messages'] == [{'role':'user','content':preview}] and body['model'] == 'local'
    assert 'agent.md' in preview.splitlines()[1]
    assert body['max_tokens'] == 96 and body['chat_template_kwargs']['enable_thinking'] is False
    assert body['temperature'] == 0
    page.evaluate("window.reason='length'")
    ask.click()
    expect(result).to_contain_text('未取得完整')
    expect(result).to_contain_text('教材提示')
    expect(result).to_contain_text('B 轮需要保留')
    page.evaluate("window.reason='stop'; window.answer='试一试？\\n答案在这里。'")
    ask.click()
    expect(result).to_contain_text('教材提示')
    expect(result).not_to_contain_text('答案在这里')
    for reply in ('两槽缓存留下的是 {1, 3}，三槽缓存留下的是 {1, 2, 3}——这两份成员列表，你能预测出来吗？',
                  '留下 1 和 3，对吗？', 'Did you get [1, 3] and [1, 2, 3]?'):
        page.evaluate('s => { window.answer = s }', reply)
        ask.click()
        expect(result).to_contain_text('为保留练习机会')
        expect(result).not_to_contain_text(reply)
    page.evaluate('window.stall=true')
    ask.click()
    page.locator('#cancel-hint').click()
    expect(result).to_contain_text('已停止')
    assert page.evaluate('window.aborted')
    page.evaluate('window.faster=true; window.aborted=false')
    ask.click()
    expect(result).to_contain_text('等待超时')
    expect(result).to_contain_text('教材提示')
    assert page.evaluate('window.aborted')
    page.keyboard.press('Escape')
    page.goto(base + '#c04-start')
    page.locator('#open-ai').click()
    expect(page.locator('#ai-preview')).to_have_value(re.compile('先让我比较 C 轮'))
    ask.click()
    expect(result).to_contain_text('分别写下 C 轮')
    page.evaluate("window.stall = false; window.faster = false; window.answer = '最后要用的专家能提前换走吗？'")
    choices = page.locator('#step-choices button')
    before = page.evaluate('window.calls.length')
    choices.first.click()
    expect(page.locator('#step-feedback')).to_contain_text('最后一个请求')
    assert page.evaluate('window.calls.length') == before
    ask.click()
    expect(result).to_have_text('最后要用的专家能提前换走吗？')
    prompt = json.loads(page.evaluate('window.calls.at(-1)[1]'))['messages'][0]['content']
    assert '我想用 4 换掉 1' in prompt and 'private-note' not in prompt
    assert 'PR' not in prompt and len(prompt) < 120
    page.evaluate("window.answer = 'KV cache 里存着哪些 token？'")
    ask.click()
    expect(result).to_contain_text('教材提示')
    expect(result).not_to_contain_text('KV cache')
    assert prompt == page.locator('#ai-preview').input_value()
    for index in (1, 2, 0, 1, 2, 0):
        choices.nth(index).click()
    expect(page.locator('#step-next')).to_have_attribute('href','#c04-journal')
    page.keyboard.press('Escape')
    page.locator('#open-ai').click()
    expect(page.locator('#step-next')).to_be_visible()
    expect(choices).to_have_count(0)
    expect(ask).to_be_hidden()
    page.locator('#step-reset').click()
    expect(page.locator('#step-count')).to_have_text('1 / 6')
    page.locator('#ai-scope').select_option('c04-pr')
    choices.first.click()
    page.evaluate("window.answer = '先保护最近访问的专家还是更早访问的专家？'")
    ask.click()
    expect(result).to_contain_text('教材提示')
    expect(result).not_to_contain_text('最近访问')
    page.evaluate("window.answer = '本轮稍后还会用到哪位旧专家？'")
    ask.click()
    expect(result).to_have_text('本轮稍后还会用到哪位旧专家？')
    expect(page.locator('#hint-origin')).to_have_text('本机模型提示')
    for index in (1, 0, 1):
        choices.nth(index).click()
    expect(page.locator('#step-next')).to_have_attribute('href','#c04-pr')
    page.locator('[data-intent=contribute]').click()
    choices.last.click()
    expect(page.locator('#step-feedback')).to_contain_text('避免重复提交')
    expect(page.locator('#ai-preview')).to_have_value(re.compile('确认你安装的版本包含修复'))
    expect(ask).to_be_visible()
    page.locator('#ai-external').click()
    expect(page.locator('#quick-study')).to_be_hidden()
    expect(page.locator('#ai-preview')).not_to_have_value(re.compile('确认你安装的版本包含修复'))
    page.keyboard.press('Escape')
    page.goto(base + '#c07-2')
    for name in ('InferSSD-exercises.zip','cache_walk.py','timing-example.csv'):
        with page.expect_download() as download:
            page.locator(f'#c07 [download="{name}"]').first.click()
        assert download.value.suggested_filename == name
        assert download.value.path().read_bytes() == (Path(__file__).resolve().parents[1]/'dist/zh-CN/exercises'/name).read_bytes()
    page.close()
    print('First visit, bookmarks, independent progress, private hints and exercise downloads OK')


def check_media(browser, root):
    page = browser.new_page(viewport={'width': 360, 'height': 780})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value: {
        writeText: async text => window.copied = text
    }})""")
    for lang in ('en', 'zh-CN', 'ja', 'fr', 'ko'):
        base = root + lang + '/'
        page.goto(base + '#home')
        page.locator('.guide-shortcuts a[href="#media"]').click()
        expect(page.locator('#media')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
        with page.expect_download() as capture:
            page.locator('#media a[download="media.py"]').click()
        assert capture.value.path().read_bytes() == (Path(__file__).parents[1]/'examples/media.py').read_bytes()
        for key, marker in (('image-read', '--mmproj'), ('video-read', '--reverse'),
                            ('image-gen', '--image-gen-url'), ('video-gen', '-M vid_gen')):
            page.goto(base + '#media')
            page.locator(f'#media td:first-child a[href="#{key}"]').click()
            page.reload()
            expect(page.locator(f'#{key}')).to_be_visible()
            if key == 'image-gen':
                page.locator('#image-gen .run-comparison summary').click()
            for image in page.locator(f'#{key} figure img').all():
                image.scroll_into_view_if_needed()
                assert image.evaluate('async img => {await img.decode(); return img.naturalWidth > 0}')
            for video in page.locator(f'#{key} video').all():
                assert video.evaluate("""async video => {
                    const poster = new Image();
                    poster.src = video.poster;
                    await poster.decode();
                    return video.paused && video.controls && poster.naturalWidth > 0;
                }""")
            if key.endswith('-gen'):
                link = page.locator(f'#{key} .run-preview a[download]')
                name = Path(link.get_attribute('href')).name
                with page.expect_download() as capture:
                    link.click()
                assert capture.value.path().read_bytes() == (Path(__file__).parents[1]/'docs/assets/media'/name).read_bytes()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), (lang,key)
            block = page.locator(f'#{key} .code').filter(has_text=marker)
            block.locator('button').click()
            assert page.evaluate('window.copied') == block.locator('code').text_content()
            page.goto(base + '#' + key + ('-3' if key == 'image-gen' else '-2'))
            page.locator('#open-ai').click()
            preview = page.locator('#ai-preview').input_value()
            assert marker in preview and 'data:text/' not in preview, (lang,key)
            page.keyboard.press('Escape')
    page.locator('#find').click()
    page.locator('#keyword').fill('sd_turbo_q4_0')
    page.locator('#keyword').press('Enter')
    expect(page.locator('#image-gen')).to_be_visible()
    page.close()
    assert not errors, errors
    print('Media links, script downloads, command copy, local AI prompts and mobile layout OK')


def check_guides(browser, root):
    base = root + 'zh-CN/'
    reader = browser.new_page(viewport={'width': 360, 'height': 780})
    errors = []
    reader.on('pageerror', lambda error: errors.append(str(error)))
    reader.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value: {
        writeText: async text => {if (window.deny) throw Error('blocked'); window.copied = text}
    }})""")
    reader.goto(base)
    reader.locator('.welcome-actions a[href="#quickstart"]').click()
    expect(reader.locator('#quickstart')).to_be_visible()
    expect(reader.locator('#expert-slots span')).to_have_text(['1', '2'])
    reader.locator('[data-read="1"]').click()
    expect(reader.locator('#expert-slots .hit')).to_have_text('1')
    expect(reader.locator('#expert-slots .read')).to_have_text('3')
    reader.locator('#quickstart p a[href="#install"]').click()
    expect(reader.locator('#install')).to_be_visible()
    chat = reader.locator('#install a[href="http://127.0.0.1:8080/"]').first
    expect(chat).to_have_attribute('target', '_blank')
    expect(chat).to_have_attribute('rel', 'noopener noreferrer')
    reader.locator('#install a[href="#c01-local"]').click()
    expect(reader.locator('#c01-local')).to_be_in_viewport()
    reader.reload()
    expect(reader.locator('#c01-local')).to_be_in_viewport()
    reader.goto(base + '?private-query#c04-source')
    reader.locator('#c04-journal textarea').fill('private-journal')
    reader.locator('#open-ai').click()
    reader.locator('[data-study-tools="choose"]').click()
    reader.locator('#coach-step').fill('private-step')
    reader.locator('#coach-ai').click()
    expect(reader.locator('#handoff')).to_be_visible()
    expect(reader.locator('[data-intent="practice"]')).to_have_attribute('aria-pressed', 'true')
    preview = reader.locator('#ai-preview')
    local_prompt = preview.input_value()
    assert '376832' in local_prompt and '125611' not in local_prompt and 'private-' not in local_prompt
    expect(reader.locator('#external-connect')).to_be_hidden()
    reader.locator('#ai-external').click()
    prompt = preview.input_value()
    assert 'private-' not in prompt and 'md/c04-source.md' in prompt and '125611' not in prompt
    assert prompt.index('/agent.md') < prompt.index('md/c04-source.md')
    reader.locator('#ai-copy').click()
    assert reader.evaluate('window.copied') == prompt
    reader.locator('#md-copy').click()
    copied = reader.evaluate('window.copied')
    assert '376832' in copied and '125611' not in copied and 'private-' not in copied
    reader.locator('#ai-scope').select_option('all')
    assert 'md/c04.md' in preview.input_value()
    reader.locator('[data-intent="debug"]').click()
    assert '失败' in preview.input_value()
    # Inspect outbound URL values locally. Never navigate to an assistant during tests.
    for name, host, key in [('claude', 'claude.ai', 'q'), ('chatgpt', 'chatgpt.com', 'prompt'),
                            ('cursor', 'cursor.com', 'text'), ('scira', 'scira.ai', 'q')]:
        link = reader.locator(f'[data-service="{name}"]')
        url = urlsplit(link.get_attribute('href'))
        assert url.scheme == 'https' and url.hostname == host
        assert parse_qs(url.query) == {key: [preview.input_value()]}
    reader.keyboard.press('Escape')
    reader.goto(base + '#c04-kernel')
    position = reader.evaluate('window.scrollY')
    reader.locator('#open-ai').click()
    expect(reader.locator('#ai-scope')).to_have_value('c04-kernel')
    assert 'SwiGLU' in preview.input_value() and '第 8 毫秒算完' not in preview.input_value()
    reader.locator('#ai-external').click()
    expect(reader.locator('#ai-scope')).to_have_value('c04-kernel')
    assert 'md/c04.md' in preview.input_value() and '缓存没命中' in preview.input_value()
    reader.locator('#ai-scope').select_option('c04-4')
    assert '保护专家' in preview.input_value().splitlines()[0]
    reader.locator('#ai-local').click()
    expect(reader.locator('#ai-scope')).to_have_value('c04-4')
    reader.keyboard.press('Escape')
    assert abs(reader.evaluate('window.scrollY') - position) <= 1
    reader.goto(base+'#c04-manual')
    reader.locator('#open-ai').click()
    expect(reader.locator('#ai-scope')).to_have_value('c04-1')
    reader.keyboard.press('Escape')
    reader.goto(base+'#c04-pr')
    reader.locator('#open-ai').click()
    expect(reader.locator('#ai-scope')).to_have_value('c04-pr')
    reader.keyboard.press('Escape')
    reader.evaluate('window.scrollTo(0, 0)')
    reader.locator('#open-ai').click()
    expect(reader.locator('#ai-scope')).to_have_value('exercise')
    reader.keyboard.press('Escape')
    # Simulate a destination that restores an unrelated draft. No request goes to ChatGPT.
    reader.context.route('https://chatgpt.com/**', lambda route: route.fulfill(
        content_type='text/html', body='<textarea>Old Hermes installation draft</textarea>'))
    for suffix in ('en/', 'zh-CN/', 'ja/', 'fr/', 'ko/'):
        reader.goto(root + suffix + '#agent-hermes')
        reader.reload()
        reader.locator('#open-ai').click()
        reader.locator('#ai-external').click()
        reader.locator('#ai-copy').click()
        assert 'agent-hermes.md' in reader.evaluate('window.copied')
        reader.keyboard.press('Escape')
        reader.goto(root + suffix + '#api')
        expect(reader.locator('#api')).to_be_visible()
        reader.locator('#open-ai').click()
        reader.locator('#ai-external').click()
        assert '/tech_blog/' + suffix + 'md/api.md' in preview.input_value()
        reader.locator('[data-intent="debug"]').click()
        prompt = preview.input_value()
        assert 'hermes' not in prompt.lower()
        assert reader.locator('#api h1').inner_text() in prompt.splitlines()[0]
        assert reader.locator('[data-intent="debug"]').inner_text() in prompt.splitlines()[0]
        if suffix == 'zh-CN/':
            assert prompt.startswith('InferSSD · 调用本地 API · 01 检查服务和模型 ID · 帮我排错')
        with reader.expect_popup() as tab:
            reader.locator('#chatgpt-copy').click()
        dest = tab.value
        dest.wait_for_load_state()
        assert parse_qs(urlsplit(dest.url).query) == {'prompt': [prompt]}
        assert reader.evaluate('window.copied') == prompt
        assert dest.locator('textarea').input_value().startswith('Old Hermes')
        dest.close()
        expect(reader.locator('#ai-scope')).to_be_visible()
        assert reader.locator('#handoff').evaluate('el => el.scrollWidth <= el.clientWidth+1')
        assert reader.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), suffix
        reader.evaluate('window.deny = true')
        reader.locator('[data-intent="practice"]').click()
        expect(reader.locator('[data-service="chatgpt"]')).to_be_hidden()
        reader.locator('#chatgpt-copy').click()
        expect(reader.locator('[data-service="chatgpt"]')).to_be_visible()
        assert len(reader.context.pages) == 1
        assert preview.evaluate('el => el.selectionStart === 0 && el.selectionEnd === el.value.length')
        reader.locator('#md-copy').click()
        manual = reader.locator('#md-manual')
        expect(manual).to_be_visible()
        assert 'urllib.request' in manual.input_value()
        assert manual.evaluate('el => el.selectionStart === 0 && el.selectionEnd === el.value.length')
        reader.keyboard.press('Escape')
        reader.goto(root + suffix + '#agent-hermes')
        reader.locator('#open-ai').click()
        reader.locator('#ai-external').click()
        assert '/tech_blog/' + suffix + 'md/agent-hermes.md' in preview.input_value()
        reader.keyboard.press('Escape')
    reader.close()
    assert not errors, errors
    print('Guide navigation, exercise, public AI links and offline copy OK')


def check_contribution_guide(browser, root):
    guide = (Path(__file__).resolve().parents[1]/'agent.md').read_text('utf8')
    page = browser.new_page(viewport={'width': 350, 'height': 780})
    errors, outgoing = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda req: outgoing.append(req.url) if not req.url.startswith(root) else None)
    page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value: {
        writeText: async text => {if (window.deny) throw Error('blocked'); window.copied = text}
    }})""")
    preview = page.locator('#ai-preview')
    for lang in ('en', 'zh-CN', 'ja', 'fr', 'ko'):
        page.goto(root + lang + '/?private-query#c07-pr')
        engine = 'https://github.com/wici-ai/inferssd'
        expect(page.locator('a.repo')).to_have_attribute('href', engine)
        expect(page.locator('#draft-template')).to_have_attribute('href', 'course-pr-template.md')
        assert page.request.get(root + lang + '/course-pr-template.md').ok
        targets = page.locator('a[href]').evaluate_all('links => links.map(a => a.href)')
        for target in targets:
            if urlsplit(target).hostname == 'github.com':
                assert target == engine or target.startswith(engine + '/') or target.startswith(engine + '#'), target
        page.locator('#c07-journal textarea').first.fill('private-note')
        page.locator('#c07 [data-prepare-pr]').click()
        expect(page.locator('#ai-scope')).to_have_value('c07-pr')
        expect(page.locator('#pr-help')).to_be_visible()
        expect(page.locator('#local-send')).to_be_visible()
        expect(page.locator('#guide-open')).to_have_attribute('href','../agent.md')
        assert page.request.get(page.locator('#guide-open').evaluate('a=>a.href')).text() == guide
        local = preview.input_value()
        assert 'agent.md' in local.splitlines()[1] and 'AGENTS.md' in local
        assert 'https://' not in local and 'private-' not in local
        assert page.locator('#handoff').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
        page.locator('#guide-copy').click()
        assert page.evaluate('window.copied') == guide and preview.input_value() == local
        page.locator('#ai-external').click()
        for mode in ('contribute', 'practice', 'explain', 'debug'):
            page.locator(f'[data-intent="{mode}"]').click()
            prompt = preview.input_value()
            assert prompt.splitlines()[2] == 'https://micheal024-wici.github.io/tech_blog/agent.md'
            assert prompt.index('/agent.md') < prompt.index('/md/c07-pr.md')
            assert 'private-' not in prompt
            for repo in ('Micheal024-WiCi/tech_blog', 'wici-ai/inferssd'):
                assert repo in local and repo in prompt
            for link in page.locator('#providers a').all():
                assert list(parse_qs(urlsplit(link.get_attribute('href')).query).values()) == [[prompt]]
        page.locator('#ai-local').click()
        expect(page.locator('#pr-help')).to_be_hidden()
        page.evaluate('window.deny = true')
        page.locator('#guide-copy').click()
        assert page.locator('#md-manual').input_value() == guide
        page.keyboard.press('Escape')
        page.goto(root + lang + '/#install')
        page.locator('#open-ai').click()
        page.locator('[data-intent="contribute"]').click()
        expect(page.locator('#local-send')).to_be_visible()
        assert 'wici-ai/inferssd' in preview.input_value()
        page.keyboard.press('Escape')
    page.close()
    assert not errors and not outgoing, (errors, outgoing)
    print('Guide priority, assignment and engine handoff, copy, five languages and no external requests OK')


def check_welcome(browser, root):
    for lang in ('zh-CN', 'en', 'fr', 'ja', 'ko'):
        page = browser.new_page(viewport={'width': 360, 'height': 780})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        base = root + lang + '/'
        page.goto(base + '#home')
        expect(page.locator('#resume')).to_be_hidden()
        expect(page.locator('.resume-practice')).to_have_attribute('href', '#quickstart')
        expect(page.locator('.welcome-step').last).to_be_in_viewport()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
        page.locator('.welcome-actions a[href="#quickstart"]').click()
        expect(page.locator('.resume-practice')).to_have_attribute('href', '#install')
        page.locator('#quickstart p a[href="#install"]').click()
        expect(page.locator('#install-3')).to_be_visible()
        page.locator('#install p a[href="#home-1"]').click()
        expect(page.locator('#home-1')).to_be_in_viewport()
        page.reload()
        expect(page.locator('#home-1')).to_be_in_viewport()
        page.locator('.guide-shortcuts a[href="#usage"]').click()
        page.locator('#usage p a[href="#home-1"]').click()
        expect(page.locator('#home-1')).to_be_in_viewport()
        expect(page.locator('#resume')).to_be_hidden()
        page.goto(base + '#home')
        page.locator('.welcome-step[href="#install"]').click()
        page.locator('#install p a[href="#agent-local-assistant"]').click()
        page.locator('#agent-local-assistant p a[href="#home-1"]').click()
        expect(page.locator('#home-1')).to_be_in_viewport()
        page.goto(base + '#home')
        page.locator('.welcome-step[href="#home-1"]').click()
        expect(page.locator('#home-1')).to_be_in_viewport()
        expect(page.locator('.lessons a')).to_have_count(8)
        page.locator('.entrance a[href="#c00-start"]').click()
        page.reload()
        expect(page.locator('#c00 .route-tabs')).to_be_in_viewport()
        page.go_back()
        expect(page.locator('#home-1')).to_be_in_viewport()
        expect(page.locator('#resume')).to_have_attribute('href', '#c00-start')
        page.close()
        assert not errors, (lang, errors)
    print('Guide, first run, desktop and CLI return paths, free choice and refresh in five languages OK')


def check_beginner(browser, root):
    page = browser.new_page(viewport={'width': 375, 'height': 820})
    for lang, question in [('zh-CN','内存不够怎么办'),('en','not enough memory for this model'),
                           ('fr','manque de mémoire'),('ja','メモリが足りない'),('ko','메모리가 부족해요')]:
        page.goto(root+lang+'/#home')
        page.locator('#find').click()
        search = page.locator('#keyword')
        for pasted in ('The system cannot find the path specified.', '系统找不到指定的路径。', '找不到指定路径'):
            search.fill(pasted)
            expect(page.locator('#found a').first).to_have_attribute('href','#troubleshooting-1')
        search.fill(question)
        expect(page.locator('#found a').first).to_have_attribute('href','#c00-2')
        assert not page.locator('#found a').first.inner_text().startswith('02')
        search.press('Enter')
        expect(page.locator('#c00-2')).to_be_in_viewport()
        page.locator('#find').click()
        search.fill('xyzzy012345')
        expect(page.locator('#found .search-chips button')).to_have_count(5)
        page.locator('#found .search-chips button').first.click()
        expect(page.locator('#found a').first).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.locator('#search')).to_be_hidden()
        page.goto(root+lang+'/#c01-start')
        page.locator('#open-ai').click()
        expect(page.locator('#ai-preview')).to_have_value(re.compile('01'))
        expect(page.locator('#first-question')).to_be_visible()
        expect(page.locator('#local-intro')).to_contain_text('llama.cpp')
        page.locator('[data-study-tools="install"]').click()
        expect(page.locator('#coach-download')).to_be_visible()
        prompt = page.locator('#coach-preview').input_value()
        assert '5' in prompt and '#c01-start' in prompt,lang
        page.keyboard.press('Escape')
        page.goto(root+lang+'/#c07-journal')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
    page.close()
    print('Beginner search, hints, lesson tools and narrow screen OK',flush=True)


def check_language_priority(browser, root):
    page = browser.new_page(locale='zh-CN')
    page.goto(root + '#scheduling')
    expect(page.locator('#scheduling')).to_be_visible()
    expect(page.locator('html')).to_have_attribute('lang', 'en')
    menu = page.locator('#language')
    expect(menu).to_have_value('en')
    expect(menu.locator('option')).to_have_text(['English', '简体中文', '日本語', 'Français', '한국어'])
    page.locator('#open-ai').click()
    expect(page.locator('#ai-local')).to_have_attribute('aria-pressed', 'true')
    assert '220' in page.locator('#ai-preview').input_value()
    page.locator('#ai-external').click()
    assert '/tech_blog/en/md/scheduling.md' in page.locator('#ai-preview').input_value()
    page.keyboard.press('Escape')
    menu.select_option('zh-CN')
    expect(page).to_have_url(root + 'zh-CN/#scheduling')
    expect(page.locator('#scheduling h1')).to_have_text('专家缓存与设备调度')
    page.goto(root + '?view=reader#c04-source')
    expect(page).to_have_url(root + 'zh-CN/?view=reader#c04-source')
    expect(page.locator('#c04-source')).to_be_visible()
    page.goto(root + 'en/#api')
    expect(menu).to_have_value('en')
    page.goto(root + 'zh-CN/#api')
    menu.select_option('en')
    expect(page).to_have_url(root + 'en/#api')
    page.goto(root + '#api')
    expect(menu).to_have_value('en')
    page.close()
    print('English default, Chinese second, saved preferences and explicit links OK')


def check(browser, base):
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(base)
    expect(page.locator('#home')).to_be_visible()
    expect(page.locator('.lessons a')).to_have_count(8)
    expect(page.locator('.shortcuts a')).to_have_count(6)
    check_comparison(page)
    page.locator('#fold').click()
    expect(page.locator('#sidebar')).to_be_hidden()
    page.locator('#menu').click()
    expect(page.locator('#sidebar')).to_be_visible()
    page.locator('#start-search input').fill('OpenClaw')
    page.locator('#start-search input').press('Enter')
    expect(page.locator('#keyword')).to_have_value('OpenClaw')
    page.locator('#keyword').press('Enter')
    expect(page.locator('#agent-openclaw')).to_be_visible()
    page.locator('#agent-openclaw .trail').click()
    expect(page.locator('#agents .agent-grid a:visible')).to_have_count(16)
    page.locator('#app-query').fill('claude')
    expect(page.locator('#agents .agent-grid a:visible')).to_have_count(2)
    page.locator('#app-query').fill('no-such-client')
    expect(page.locator('#no-apps')).to_be_visible()
    page.locator('#app-query').fill('')
    expect(page.locator('#app-count')).to_have_text('16 / 16')
    ids = page.locator('article').evaluate_all('items => items.map(el => el.id)')
    assert len(ids)==42
    for key in ids:
        page.goto(base+'#'+key)
        page.reload()
        expect(page.locator('article:visible')).to_have_count(1)
        expect(page.locator('#'+key)).to_be_visible()
        expect(page.locator('aside a.active')).to_have_attribute('href','#'+key)
    page.goto(base+'#agent-claude-code')
    expect(page.locator('#platform')).to_have_count(0)
    page.locator('.model-setup input:visible').fill('local/test.gguf')
    commands = page.locator('#agent-claude-code pre:visible').filter(has_text='local/test.gguf')
    expect(commands).to_have_count(2)
    for marker in ('$env:ANTHROPIC_BASE_URL','ANTHROPIC_BASE_URL=http'):
        expect(commands.filter(has_text=marker)).to_be_visible()
    labels = page.locator('#agent-claude-code .os-tag:visible')
    assert any('macOS / Linux' in text for text in labels.all_text_contents())
    assert any('Windows' in text for text in labels.all_text_contents())
    page.locator('#find').click()
    page.locator('#keyword').fill('OpenClaw')
    page.locator('#keyword').press('Enter')
    expect(page.locator('#agent-openclaw')).to_be_visible()
    page.go_back()
    expect(page.locator('#agent-claude-code')).to_be_visible()
    page.goto(base+'#c04')
    page.locator('#contents .pr-link').click()
    expect(page).to_have_url(base+'#c04-pr')
    expect(page.locator('#c04 .labtop .tag')).to_be_in_viewport()
    page.locator('#c04 .task input').first.check()
    page.reload()
    expect(page.locator('#c04 .task input').first).to_be_checked()
    page.locator('button[data-n="3"]').click()
    expect(page.locator('button[data-n="3"]')).to_have_attribute('aria-pressed','true')
    page.set_viewport_size({'width':375,'height':780})
    page.locator('#outline').click()
    expect(page.locator('#contents')).to_be_visible()
    page.locator('#contents a:not(.jump)').first.click()
    expect(page.locator('#contents')).to_be_hidden()
    expect(page.locator('#c04 h2').first).to_be_in_viewport()
    for key in ('home','compare','c04','agent-claude-code','agents','contribute'):
        page.goto(base+'#'+key)
        expect(page.locator('#'+key)).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), key
    page.locator('#menu').click()
    page.locator('aside a.home-link').click()
    expect(page.locator('#sidebar')).to_be_hidden()
    expect(page.locator('#pr-next')).to_have_attribute('href','#c00-pr')
    expect(page.locator('.lessons a[href="#c04"] small')).to_have_attribute('data-pr','PR 1/3')
    expect(page.locator('#reading')).to_contain_text('1 / 24')
    for lang in ('en', 'ja', 'fr', 'ko', 'zh-CN'):
        page.goto(page.url.split('#')[0]+'#agent-claude-code')
        page.locator('#language').select_option(lang)
        expect(page.locator('html')).to_have_attribute('lang',lang)
        expect(page.locator('#agent-claude-code')).to_be_visible()
        assert page.url.endswith('#agent-claude-code')
        page.reload()
        expect(page.locator('#agent-claude-code')).to_be_visible()
        expect(page.locator('#language')).to_have_value(lang)
        expect(page.locator('#platform')).to_have_count(0)
        page.locator('#find').click()
        page.locator('#keyword').fill('OpenClaw')
        page.locator('#keyword').press('Enter')
        expect(page.locator('#agent-openclaw')).to_be_visible()
        for n in (2,4,5,7):
            target = f'#c{n:02}-kernel'
            page.goto(page.url.split('#')[0]+target)
            expect(page.locator(target)).to_be_in_viewport()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), (lang,n)
        page.goto(page.url.split('#')[0]+'#compare-4')
        expect(page.locator('#compare-4')).to_be_in_viewport()
        page.locator('#plan-reset').click()
        page.locator('#plan-rate').press('End')
        expect(page.locator('#plan-gpu')).to_have_text('0')
        page.locator('#plan-slots').select_option('1')
        expect(page.locator('#plan-rows .unavailable')).to_have_count(3)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
        page.goto(page.url.split('#')[0]+'#c04')
        expect(page.locator('#c04 .task input').first).to_be_checked()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
        page.locator('#c04 [data-route="source"]').click()
        expect(page.locator('#c04-source a[download="test_slot_budget.py"]')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
    check_paths(page, base)
    assert not errors,errors
    print('Refresh, Agent settings, search, navigation, exercise progress and mobile checks passed')


def check_reports(browser, root):
    page = browser.new_page(viewport={'width': 360, 'height': 730})
    report = page.locator('.sheet textarea')
    summary = page.locator('.sheet summary')
    for lang in ('zh-CN', 'en', 'ja', 'fr', 'ko'):
        for route in ('start', 'source'):
            page.goto(root + lang + '/#c07-' + route)
            if not report.is_visible():
                summary.click()
            assert 'report-marker' not in report.input_value()
            value = 'report-marker ' + lang + ' ' + route + '\n# 记录'
            report.fill(value)
            page.reload()
            summary.click()
            expect(report).to_have_value(value)
            with page.expect_download() as download:
                page.locator('#save').click()
            assert download.value.path().read_text(encoding='utf-8') == value
            assert download.value.suggested_filename == f'InferSSD-report-{lang}-{route}.md'
    page.goto(root + 'zh-CN/#c07-start')
    summary.click()
    page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('quota') } }")
    report.fill('new report')
    expect(page.locator('#report-status')).to_contain_text('无法保存')
    page.goto(root + 'zh-CN/#c00')
    page.goto(root + 'zh-CN/#c07')
    expect(report).to_have_value('new report')
    page.close()
    print('Report reload, download, storage failure, language and track isolation OK')


with ThreadingHTTPServer(('127.0.0.1',0),Site) as server, sync_playwright() as driver:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=driver.chromium.launch()
    try:
        base = f'http://127.0.0.1:{server.server_port}/tech_blog/'
        check_language_priority(browser, base)
        check_early_click(browser, base, server)
        check_contribution_guide(browser, base)
        check_first_visit(browser, base)
        check_reports(browser, base)
        check_welcome(browser, base)
        check_beginner(browser, base)
        check_media(browser, base)
        check_local_coaching(browser, base)
        check_step_resume(browser, base)
        check_local_study(browser, base)
        check_guides(browser, base)
        check_coach(browser, base)
        check(browser, base + 'zh-CN/')
    finally:
        browser.close()
        server.shutdown()

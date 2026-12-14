# SPDX-License-Identifier: Apache-2.0
"""Run against the same subdirectory and hash URLs used by GitHub Pages."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from threading import Thread

from playwright.sync_api import sync_playwright, expect


class Site(SimpleHTTPRequestHandler):
    def do_GET(self):
        match = re.fullmatch(r'/tech_blog/((?:en|ja|fr|ko)/)?(?:index\.html)?', self.path.split('?')[0])
        if not match:
            return self.send_error(404)
        self.path = '/' + (match[1] or '') + 'index.html'
        super().do_GET()

    def __init__(self, *args, **kw):
        super().__init__(*args, directory=str(Path(__file__).resolve().parents[1]/'dist'), **kw)


def check(browser, base):
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(base)
    expect(page.locator('#home')).to_be_visible()
    expect(page.locator('.lessons a')).to_have_count(8)
    expect(page.locator('.shortcuts a')).to_have_count(6)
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
    assert len(ids)==28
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
    page.locator('#contents a').first.click()
    expect(page.locator('#contents')).to_be_hidden()
    expect(page.locator('#c04 h2').first).to_be_in_viewport()
    for key in ('home','c04','agent-claude-code','agents','contribute'):
        page.goto(base+'#'+key)
        expect(page.locator('#'+key)).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), key
    page.locator('#menu').click()
    page.locator('aside a.home-link').click()
    expect(page.locator('#sidebar')).to_be_hidden()
    expect(page.locator('.lessons a.started')).to_have_attribute('data-count','1/3')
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
        page.goto(page.url.split('#')[0]+'#c04')
        expect(page.locator('#c04 .task input').first).to_be_checked()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), lang
    assert not errors,errors
    print('Refresh, Agent settings, search, navigation, exercise progress and mobile checks passed')


with ThreadingHTTPServer(('127.0.0.1',0),Site) as server, sync_playwright() as driver:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=driver.chromium.launch()
    try:
        check(browser, f'http://127.0.0.1:{server.server_port}/tech_blog/')
    finally:
        browser.close()
        server.shutdown()

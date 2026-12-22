# SPDX-License-Identifier: Apache-2.0
"""Opt-in full click audit. Build first, then run python tests/interactions.py zh-CN.

A disposable Chromium profile owns all user state. Clipboard, model requests and
off-site navigations stay inside the fixture. Local links and downloads use HTTP.
"""
from collections import Counter
from contextlib import nullcontext
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit, unquote
import argparse
import json

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT/'dist'
LANG = ('zh-CN', 'en', 'ja', 'fr', 'ko')
# Block side effects only at the very end of event propagation. All reader
# listeners still run. A context route is a second guard against network I/O.
FIXTURE = """
window.audit = {links:[], chats:[], copies:[]};
Object.defineProperty(navigator,'clipboard',{value:{
    writeText: async t=>window.audit.copies.push(t)
}});
window.open=(...args)=>window.audit.chats.push(args);
window.addEventListener('click', e=>{
    const a=e.target.closest('a');
    if (!a || a.hasAttribute('download')) return;
    if (a.target==='_blank' || a.origin!==location.origin) {
        window.audit.links.push([a.href,a.target,a.rel]);
        e.preventDefault();
    }
});
"""


class Server(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Audit:
    def __init__(self, browser, root, lang, output):
        self.lang = lang
        self.root = root
        self.base = root + lang + '/'
        self.out = output
        self.page = browser.new_page(viewport={'width': 1360, 'height': 880})
        self.page.set_default_timeout(3000)
        self.page.context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(root) else r.abort())
        self.page.add_init_script(FIXTURE)
        self.page.on('pageerror', lambda error: self.record('exception', str(error)[:160], error='page error'))
        self.log = []
        self.slug = 'home'
        self.page.goto(self.base+'#c00-start')
        self.loc = self.page.locator

    def record(self, kind, label, url='', error=''):
        row = [self.slug, kind, label, url, error]
        self.log.append(row)
        if self.out:
            self.out.write(json.dumps(row, ensure_ascii=False)+'\n')
            self.out.flush()
        if error:
            print('FAIL', row[:3], url[:80], error[:140], flush=True)

    def visit(self, key):
        target = self.base + '#' + key
        if self.page.url != target:
            self.page.goto(target)
        self.loc('#'+key).wait_for(state='visible')

    def link(self, a):
        href, url, blank, downloadable = a.evaluate(
            'a=>[a.getAttribute("href"),a.href,a.target==="_blank",a.hasAttribute("download")]')
        assert href, 'empty link'
        if downloadable:
            with self.page.expect_download() as transfer:
                a.click()
            data = transfer.value.path().read_bytes()
            assert data and data == (DIST/unquote(urlsplit(url).path[1:])).read_bytes()
            return 'download', href
        if blank:
            self.page.evaluate('audit.links.length=0')
            a.click()
            captured = self.page.evaluate('audit.links')
            assert len(captured)==1 and captured[0][0]==url and captured[0][1]=='_blank'
            assert {'noopener','noreferrer'} <= set(captured[0][2].split())
            parsed = urlsplit(url)
            if url.startswith(self.root):
                if href.startswith('#'):
                    assert self.loc(href).count()==1
                else:
                    path = DIST/unquote(parsed.path[1:])
                    assert path.is_file() and self.page.request.get(url).body()==path.read_bytes()
                return 'local-tab', href
            assert parsed.scheme=='https' or parsed.hostname=='127.0.0.1'
            if '/issues/new?' in url:
                query = parse_qs(parsed.query)
                assert query['template']==['tutorial.md']
                assert (ROOT/'.github/ISSUE_TEMPLATE/tutorial.md').is_file()
                assert f'/{self.lang}/#{self.slug}' in query['body'][0]
                assert '.md]' in query['title'][0]
            if '/tech_blog/edit/main/' in url:
                assert (ROOT/unquote(parsed.path.split('/edit/main/')[1])).is_file()
            return 'outbound', url
        assert href.startswith('#'), href
        a.click()
        self.page.wait_for_url(url)
        self.loc(href).wait_for(state='visible')
        self.page.wait_for_function("""id=>{
            const el=document.getElementById(id);
            const rect=el.getBoundingClientRect();
            return rect.top<innerHeight && rect.bottom>document.querySelector('header').getBoundingClientRect().bottom
        }""",arg=href[1:])
        return 'internal', href

    def action(self, el, meta):
        tag, key, parent, label, href = meta
        if tag=='A':
            return self.link(el)
        if tag=='SUMMARY':
            before = el.evaluate('s=>s.parentElement.open')
            el.click()
            assert el.evaluate('s=>s.parentElement.open')!=before
            if before:
                el.click()
            return 'disclosure',''
        if tag=='INPUT':
            old = el.is_checked()
            el.click()
            assert el.is_checked()!=old
            return 'check',''
        if key=='save' or el.evaluate('e=>e.matches(".export")'):
            with self.page.expect_download() as download:
                el.click()
            assert download.value.path().stat().st_size
            return 'export',download.value.suggested_filename
        if parent=='bar' or el.evaluate('b=>b.matches(".share")'):
            expected = el.evaluate("""b=>b.matches('.share') ?
                document.querySelector('link[rel=canonical]').href+'#'+b.closest('article').id :
                b.parentElement.nextElementSibling.querySelector('code').textContent""")
            n = self.page.evaluate('audit.copies.length')
            el.click()
            assert self.page.evaluate('audit.copies.length')==n+1 and self.page.evaluate('audit.copies.at(-1)')==expected
            return 'copy',''
        if key=='overlap-reset':
            self.loc('#arrival').press('End')
        if key=='plan-reset':
            self.loc('#plan-rate').press('End')
        if parent=='suggestions' and el.evaluate("b=>b.type==='submit'"):
            label='GGUF'
            self.loc('#start-search input').fill(label)
        el.click()
        if parent=='suggestions':
            expect(self.loc('#search')).to_be_visible()
            if label:
                assert self.loc('#keyword').input_value()==label
            self.loc('#search button').first.click()
            return 'search',''
        if el.evaluate('e=>e.matches("[data-coach],[data-prepare-pr]")'):
            install = el.get_attribute('data-coach')=='install'
            dialog = '#coach' if install else '#handoff'
            expect(self.loc(dialog)).to_be_visible()
            if self.slug.startswith('c0'):
                assert self.loc('#ai-preview').input_value().splitlines()[0].find(self.slug[1:])!=-1
            if el.get_attribute('data-prepare-pr') is not None:
                assert self.loc('#ai-scope').input_value()==self.slug+'-pr'
            self.loc('#coach-close' if install else '#ai-close').click()
            return 'tutor',dialog
        if key=='overlap-reset':
            assert self.loc('#arrival').input_value()==self.loc('#arrival').get_attribute('value')
        elif key=='plan-reset':
            expect(self.loc('#plan-rate')).to_have_value('100')
        else:
            assert el.get_attribute('aria-pressed')=='true', 'unhandled button: '+label
        return 'interactive',''

    def article(self, slug):
        self.slug=slug
        start=slug+'-start' if slug.startswith('c0') else slug
        self.visit(start)
        # Keep node identities while the two paths, disclosures and notes change.
        body = self.loc('#'+slug)
        nodes=body.locator('a,button,summary,input[type=checkbox]').element_handles()
        read="""e=>[e.tagName,e.id,e.parentElement.className,
              (e.textContent.trim()||e.getAttribute('aria-label')||'').slice(0,72),e.getAttribute('href')]"""
        for el in nodes:
            meta=el.evaluate(read)
            tag,key,_,label,href=meta
            try:
                route=el.evaluate("e=>e.closest('[data-path]')?.id || null") or start
                self.visit(route)
                # A reused #c07-journal may have a bookmark but no draft yet.
                if key=='draft-template':
                    assert el.get_attribute('href')
                if not el.is_visible():
                    for parent in el.query_selector_all('xpath=ancestor::details'):
                        if not parent.evaluate('e=>e.open'):
                            parent.query_selector('summary').click()
                assert el.is_visible() and el.is_enabled(), 'not actionable'
                kind,url=self.action(el,meta)
                self.record(kind,label or key,url)
            except Exception as exc:
                self.record(tag,label or key,href or '',str(exc).split('Call log:')[0][:200] or repr(exc))
                self.page.keyboard.press('Escape')
        self.visit(start)
        for link in self.loc('#contents a').all():
            # Each jump rebuilds the outline. Resolve its live locator again.
            href=link.get_attribute('href')
            try:
                kind,url=self.link(link)
                self.record('outline',link.text_content(),url)
                offset = self.page.evaluate('scrollY')
                self.show_ai()
                scope = self.loc('#ai-scope')
                expected = 'exercise' if href == '#' + slug else href[1:]
                selected = scope.input_value()
                assert selected == expected, (href, selected)
                self.loc('#ai-close').click()
                assert abs(self.page.evaluate('scrollY') - offset) <= 1, href
                self.record('outline-ai', href, selected)
            except Exception as exc:
                self.record('outline','',href,str(exc)[:120] or repr(exc))
                self.page.keyboard.press('Escape')
        print(self.lang,slug,len(nodes),'controls',len(self.log),'total',flush=True)

    def show_ai(self):
        self.loc('#open-ai').click()
        self.loc('#handoff').wait_for()
        assert self.loc('#ai-local').get_attribute('aria-pressed')=='true'
        assert self.loc('#handoff').evaluate('d=>d.scrollWidth<=d.clientWidth+1 && d.scrollTop===0')

    def prompt(self):
        value=self.loc('#ai-preview').input_value()
        title=self.loc('article:not([hidden]) h1').text_content().strip()
        assert value and title in value.splitlines()[0], (title,value[:105])
        assert value.splitlines()[0].endswith(' · '+self.lang) and 'undefined' not in value.splitlines()[0]
        assert 'InferSSD · InferSSD' not in value.splitlines()[0]
        return value

    def panels(self,keys):
        self.page.set_viewport_size({'width':375, 'height':780})
        self.visit('c00-start')
        for key in keys:
            self.slug=key
            self.visit(key)
            self.show_ai()
            scope=self.loc('#ai-scope')
            doc=self.loc('#md-open')
            initial=scope.input_value()
            local=self.prompt()
            file=doc.get_attribute('href')
            expected=key if not key.startswith('c0') else key+'-start'
            assert file=='md/'+expected+'.md', (key,file)
            self.loc('#ai-copy').click()
            assert self.page.evaluate('audit.copies.at(-1)')==local
            if self.loc('#local-send').is_visible():
                self.loc('#local-send').click()
                address=self.page.evaluate('audit.chats.at(-1)[0]')
                assert parse_qs(urlsplit(address).query)=={'q':[local]}
                self.record('local-send',key,initial)
            else:
                assert self.loc('#local-warning').is_visible()
                self.record('copy-fallback',key,initial)
            self.loc('#ai-external').click()
            ext=self.prompt()
            assert local.splitlines()[0]==ext.splitlines()[0], (key,local[:100],ext[:100])
            assert scope.input_value()==initial and doc.get_attribute('href')==file
            assert f'/{self.lang}/{file}' in ext
            self.loc('#md-copy').click()
            assert self.page.evaluate('audit.copies.at(-1)')==(DIST/self.lang/file).read_text('utf8')
            for a in self.loc('#providers a').all():
                url=a.get_attribute('href')
                assert list(parse_qs(urlsplit(url).query).values())==[[ext]]
            for a in self.loc('.md-tools a').all():
                self.record(*self.tab_record(a))
            self.loc('#ai-local').click()
            assert scope.input_value()==initial and self.prompt()==local
            choices=scope.locator('option').evaluate_all('options=>options.map(o=>o.value)')
            for value in choices:
                if value!=scope.input_value():
                    scope.select_option(value)
                task=self.prompt()
                self.loc('#ai-external').click()
                assert scope.input_value()==value and task.splitlines()[0]==self.prompt().splitlines()[0]
                self.loc('#ai-local').click()
                assert self.prompt()==task
                self.record('scope',key,value)
            self.loc('#ai-close').click()
            self.record('panel',key,initial)
            print(self.lang,key,initial,len(choices),'scopes OK',flush=True)

    def tab_record(self,a):
        kind,url=self.link(a)
        return kind,a.inner_text(),url

    def controls(self):
        self.slug='dialogs'
        self.visit('c04-start')
        self.show_ai()
        click=lambda css:self.loc(css).click()
        for selector in ('#local-intro a','#guide-open'):
            self.record(*self.tab_record(self.loc(selector)))
        click('#guide-copy')
        assert self.page.evaluate('audit.copies.at(-1)')==(DIST/'agent.md').read_text('utf8')
        click('#local-help summary')
        for a in self.loc('#local-help a').all():
            self.record(*self.tab_record(a))
        click('#local-blank')
        assert self.page.evaluate('audit.chats.at(-1)[0]')=='http://127.0.0.1:8080/?new_chat=true#/'
        for dest in ('local','external'):
            click('#ai-'+dest)
            for mode in ('explain','practice','debug','contribute'):
                intent=self.loc(f'#ai-intents [data-intent="{mode}"]')
                intent.click()
                assert intent.inner_text() in self.prompt().splitlines()[0]
                self.record('intent',dest,mode)
            if dest=='local':
                for a in self.loc('#pr-help a').all():
                    self.record(*self.tab_record(a))
                for i in range(3):
                    choice=self.loc('#step-choices button').nth(i)
                    choice.click()
                    expect(choice).to_have_attribute('aria-pressed','true')
                    expect(self.loc('#step-feedback')).not_to_be_empty()
                click('#step-reset')
            else:
                click('#ai-copy')
                assert self.page.evaluate('audit.copies.at(-1)')==self.prompt()
                click('#chatgpt-copy')
                assert self.page.evaluate('audit.links.at(-1)[0]')==self.loc('#providers a').first.get_attribute('href')
                for a in self.loc('#providers a').all():
                    _,url=self.link(a)
                    assert list(parse_qs(urlsplit(url).query).values())==[[self.prompt()]]
                    self.record('provider',a.inner_text(),url.split('?')[0])
        click('#ai-local')
        click('[data-intent=practice]')
        # Local test double keeps requests to a real model out of the click audit.
        self.page.evaluate("""()=>{window.fetch=(url,opts)=>new Promise((resolve,reject)=>{
            opts.signal.addEventListener('abort',()=>reject(Error('aborted')))
        })}""")
        click('#ask-hint')
        click('#cancel-hint')
        expect(self.loc('#ask-hint')).to_be_visible()
        for selection,answers,end in [('exercise',[1,2,0,1,2,0],'#c04-journal'),('c04-pr',[1,0,1],'#c04-pr')]:
            self.loc('#ai-scope').select_option(selection)
            for index,answer in enumerate(answers):
                opts=self.loc('#step-choices button')
                for wrong in range(opts.count()):
                    if wrong==answer: continue
                    opts.nth(wrong).click()
                    expect(opts.nth(wrong)).to_have_attribute('aria-pressed','true')
                    self.record('retry',selection,str(index)+'/'+str(wrong))
                opts.nth(answer).click()
                self.record('correct',selection,str(index))
            expect(self.loc('#step-next')).to_have_attribute('href',end)
            self.link(self.loc('#step-next'))
            expect(self.loc('#handoff')).to_be_hidden()
            self.show_ai()
        click('[data-study-tools=install]')
        self.record(*self.tab_record(self.loc('#coach-download')))
        click('#coach-install summary')
        click('#coach-close')
        self.show_ai()
        click('[data-study-tools=choose]')
        self.loc('#coach-chapter').select_option('c04')
        self.loc('#coach-route').select_option('source')
        click('#coach-copy')
        assert self.page.evaluate('audit.copies.at(-1)')==self.loc('#coach-preview').input_value()
        click('#coach-ai')
        assert self.loc('#md-open').get_attribute('href')=='md/c04-source.md'
        click('[data-study-tools=choose]')
        self.link(self.loc('#coach-visit'))
        expect(self.loc('#c04-source')).to_be_visible()
        self.record('dialog-actions','AI, coach, hints, all choices, links and downloads')

    def navigation(self):
        self.page.set_viewport_size({'width':1360, 'height':880})
        self.slug='navigation'
        self.visit('home')
        for s in self.loc('aside summary').all():
            if s.evaluate('s=>s.parentElement.open'): s.click()
            s.click()
            assert s.evaluate('s=>s.parentElement.open')
            self.record('group',s.inner_text())
        for el in self.loc('aside a,header a:visible').all():
            self.record(*self.tab_record(el))
        self.loc('#fold').click()
        expect(self.loc('#sidebar')).to_be_hidden()
        self.loc('#menu').click()
        self.loc('#find').click()
        self.loc('#keyword').fill('unmatched-1289')
        for pos in range(5):
            chip=self.loc('#found .search-chips button').nth(pos)
            text=chip.inner_text()
            chip.click()
            expect(self.loc('#keyword')).to_have_value(text)
            self.loc('#keyword').fill('unmatched-1289')
        self.loc('#search button').first.click()
        self.page.set_viewport_size({'width':375, 'height':780})
        self.record(*self.tab_record(self.loc('header .compact-brand')))
        self.visit('install')
        self.loc('#menu').click()
        self.loc('#fold').click()
        self.loc('#outline').click()
        self.loc('#contents a').first.click()
        expect(self.loc('#contents')).to_be_hidden()
        self.record('toolbar','Menu, search, shortcuts, outline')

    def run(self, suite):
        keys=self.loc('article').evaluate_all('els=>els.map(e=>e.id)')
        assert len(keys)==42
        if suite=='panels':
            self.navigation()
            self.controls()
            self.panels(keys)
        else:
            for key in keys if suite=='pages' else [suite]:
                self.article(key)
        self.page.close()
        fails=sum(bool(row[-1]) for row in self.log)
        print('Summary',self.lang,Counter(row[1] for row in self.log),'failures',fails,flush=True)
        assert not fails


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('language',choices=LANG)
    args.add_argument('--suite',default='pages',help='pages, panels, or an article slug')
    args.add_argument('--report',type=Path)
    opt=args.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Server,directory=str(DIST))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch()
        try:
            with opt.report.open('w',encoding='utf8') if opt.report else nullcontext() as report:
                Audit(browser,f'http://127.0.0.1:{server.server_port}/',opt.language,report).run(opt.suite)
        finally:
            browser.close()
            server.shutdown()

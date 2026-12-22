// SPDX-License-Identifier: Apache-2.0
const q = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const sidebar = q('#sidebar');
const drawerMode = matchMedia('(max-width: 870px)');
const outlineMode = matchMedia('(max-width: 1219px)');
const contents = q('#contents');
const opener = q('#menu');

function setSidebar(expanded) {
  document.body.classList.toggle('open', drawerMode.matches && expanded);
  document.body.classList.toggle('folded', !drawerMode.matches && !expanded);
  opener.setAttribute('aria-expanded', String(expanded));
  sidebar.inert = !expanded;
  q('.workspace').inert = drawerMode.matches && expanded;
}

function closeNav() {
  if (drawerMode.matches) setSidebar(false);
  if (!outlineMode.matches) return;
  if (!contents.hidePopover) contents.hidden = true;
  else if (contents.matches(':popover-open')) contents.hidePopover();
}

function resetSidebar() {
  setSidebar(!drawerMode.matches);
}
drawerMode.addEventListener('change', resetSidebar);
resetSidebar();
opener.onclick = () => {
  setSidebar(true);
  markCurrentPage();
  q('#fold').focus({preventScroll:true});
};
q('#fold').onclick = () => {
  setSidebar(false);
  opener.focus({preventScroll:true});
};
q('#shade').onclick = closeNav;
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && document.body.classList.contains('open')) {
    closeNav();
    opener.focus();
  }
});

let page;
let headings = [];
// The outline and the tutor must agree even after scrolling away from a deep link.
function readingHeading(sections) {
  const dest = document.getElementById(location.hash.slice(1));
  const rect = dest?.getBoundingClientRect();
  const atEnd = scrollY + innerHeight >= document.documentElement.scrollHeight - 1;
  if (rect && rect.bottom > 65 && (rect.top <= 160 || atEnd)) {
    const linked = dest.matches('.manual-start') ? sections.find(h => h.id === page.id + '-1')
      : sections.find(h => h === dest || h.closest('.kernel') === dest);
    if (linked) return linked;
  }
  // The notebook belongs to the active exercise, even with a kernel comparison
  // between them. Focusing a note on a phone can scroll the exercise off screen.
  const journal = page.querySelector('.journal')?.getBoundingClientRect();
  if (journal && journal.top < innerHeight / 2 && journal.bottom > 65) return null;
  return sections.filter(h => (h.closest('.task') || h).getBoundingClientRect().top <= 115).pop();
}
function update() {
  const distance = document.documentElement.scrollHeight - innerHeight;
  q('#progress').style.width = 100 * scrollY / Math.max(1, distance) + '%';
  const current = page && readingHeading(headings)
    || (page?.querySelector('.lesson') ? page : headings[0]);
  for (const a of contents.querySelectorAll('a')) {
    a.classList.toggle('here', current?.id === a.hash.slice(1));
  }
}

function layoutOutline() {
  if (!contents.showPopover) {
    contents.hidden = outlineMode.matches;
    return;
  }
  if (outlineMode.matches) contents.setAttribute('popover','auto');
  else contents.removeAttribute('popover');
}
if (!contents.showPopover) {
  q('#outline').onclick = () => { contents.hidden = !contents.hidden; };
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && outlineMode.matches) contents.hidden = true;
  });
  document.addEventListener('click', e => {
    if (outlineMode.matches && !e.target.closest('#outline,#contents')) contents.hidden = true;
  });
}
outlineMode.addEventListener('change', layoutOutline);
layoutOutline();

function setOutline() {
  const showOutline = !['home', 'agents', 'compare'].includes(page.id);
  document.body.classList.toggle('with-toc', showOutline);
  contents.replaceChildren();
  headings = showOutline ? [...page.querySelectorAll('h2')] : [];
  if (!headings.length) return;
  const label = document.createElement('strong');
  label.textContent = '本章目录';
  contents.append(label);
  if (page.querySelector('.lesson')) {
    const jump = document.createElement('a');
    jump.href = '#' + page.id;
    jump.textContent = '本章体验与笔记';
    jump.className = 'jump';
    contents.append(jump);
  }
  for (const h of headings) {
    const link = document.createElement('a');
    link.href = '#' + h.id;
    const copy = h.cloneNode(true);
    copy.querySelector(':scope > span:first-child')?.remove();
    link.textContent = copy.textContent.trim();
    if (h.id.endsWith('-pr')) link.className = 'pr-link';
    contents.append(link);
  }
}

function markCurrentPage() {
  const links = all('.navigation a');
  for (const a of links) {
    const active = a.hash === '#' + page.id;
    a.classList.toggle('active', active);
    if (active) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  const active = q('.navigation .active');
  const group = active?.closest('details');
  if (group) group.open = true;
  const list = q('.navigation');
  if (page.id === 'home') list.scrollTop = 0;
  else if (active) {
    const rect = active.getBoundingClientRect();
    const box = list.getBoundingClientRect();
    if (rect.bottom > box.bottom) list.scrollTop += rect.bottom - box.bottom + 22;
    if (rect.top < box.top) list.scrollTop -= box.top - rect.top + 44;
  }
}

function show() {
  const dest = document.getElementById(location.hash.slice(1));
  const next = dest?.closest('article') || q('#home');
  if (page && page !== next) page.querySelectorAll('video').forEach(video => video.pause());
  page = next;
  for (const article of all('article')) article.hidden = article !== page;
  if (page.querySelector('.lesson')) {
    choosePath(dest?.dataset.path || route);
    // Reviewing the collected notes midway should not replace a lesson bookmark.
    if (dest.id !== 'c07-journal') {
      const anchor = dest === page ? page.id + '-' + route : dest.id;
      remember('infer-place-v1-' + route, anchor);
    }
  }
  refreshNotebook();
  const title = page.querySelector('h1').textContent;
  q('#crumbs span').textContent = page.id === 'home' ? '' : title;
  document.title = title + ' · InferSSD';
  closeNav();
  markCurrentPage();
  setOutline();
  if (dest && page.contains(dest) && dest !== page && !dest.dataset.path) dest.scrollIntoView();
  else scrollTo(0,0);
  update();
}
for (const article of all('.agent-page')) {
  article.querySelectorAll('h2').forEach((h, i) => {
    if (!h.id) h.id = article.id + '-step-' + (i + 1);
  });
}
addEventListener('scroll', update, {passive:true});
addEventListener('hashchange', show);
document.addEventListener('click', e => {
  const anchor = e.target.closest('a[href^="#"]');
  if (!anchor || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey) return;
  closeNav();
  // Switch articles before a reload can save the scrolled home page's position
  // against the new URL. Keep native jumps within the home page itself.
  const fromHome = anchor.closest('#home') && !q('#home').contains(document.getElementById(anchor.hash.slice(1)));
  if (anchor.hash === location.hash || fromHome) {
    e.preventDefault();
    if (anchor.hash !== location.hash) history.pushState(null, '', anchor.hash);
    show();
  }
});
q('#save').onclick = () => {
  const file = document.createElement('a');
  file.href = URL.createObjectURL(new Blob([report.value], {type:'text/markdown;charset=utf-8'}));
  file.download = 'InferSSD-report-' + current + '-' + route + '.md';
  file.click();
  setTimeout(() => URL.revokeObjectURL(file.href), 5000);
};
all('.bar button').forEach(b=>b.onclick=async()=>{let node=b.parentNode.nextElementSibling.querySelector('code');
 try{await navigator.clipboard.writeText(node.textContent);b.textContent='已复制'}catch{const r=document.createRange();r.selectNodeContents(node);getSelection().removeAllRanges();getSelection().addRange(r);b.textContent=document.execCommand('copy')?'已复制':'已选中，请手动复制'}
 setTimeout(()=>b.textContent='复制',1800)});
all('.task').forEach(t=>{let boxes=[...t.querySelectorAll('input')];function count(){t.querySelector('output').textContent=boxes.filter(x=>x.checked).length+' / '+boxes.length}
 boxes.forEach((box,i)=>{let k='infer-v2-'+t.closest('article').id+i;try{box.checked=localStorage.getItem(k)==='1'}catch{}
 box.onchange=()=>{try{localStorage.setItem(k,box.checked?'1':'0')}catch{} count()}});count()});
let n=2,i=1;
function render(){
 let data=states[n][i], [round,ids,[hits,miss,admit,reads],slots]=data;
 all('.lab button').forEach(b=>{let on=b.dataset.n?+b.dataset.n===n:+b.dataset.i===i;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});
 q('.ask').textContent='本轮请求  ['+ids.join(', ')+']     →     处理后的缓存';
 q('.slots').innerHTML=Array.from({length:n},(_,j)=>slots[j]?'<b class="used">'+'专家 '+slots[j]+'</b>':'<b>'+'空槽'+'</b>').join('');
 q('.numbers').textContent='命中 '+hits+'　未命中 '+miss+'　准入 '+admit+'　读取请求 '+reads;
 q('.why').textContent=['首次访问，1 和 2 都要读取。',n===2?'先保护 1，3 只能替换 2。':'先保护 1，3 可直接进入空槽。',n===2?'1 和 3 都要用，4 只能借用临时缓冲区。':'1 和 3 都要用，4 可替换 2。','两个请求均命中。到这里，两种容量都累计读取了 12 次。',n===2?'4 没有留下，这一轮还要发起 3 个读取请求。':'4 已经留在缓存里，本轮不需要读取。'][i];
}
all('.lab button').forEach(b=>b.onclick=()=>{if(b.dataset.n)n=+b.dataset.n;else i=+b.dataset.i;render()});
const language=q('#language');
const current=document.documentElement.lang;
const defaultEntry=document.documentElement.hasAttribute('data-default-entry');
const languageKey='inferssd-tutorial-language';
function languageUrl(code) {
 const entry=location.protocol==='file:'?'index.html':'';
 return (defaultEntry?'./':'../')+code+'/'+entry+location.search+location.hash;
}
if(defaultEntry) {
 let saved;
 try { saved=localStorage.getItem(languageKey); } catch {}
 if(saved && saved!==current && [...language.options].some(option=>option.value===saved)) {
   location.replace(languageUrl(saved));
 }
}
language.value=current;
language.onchange=()=>{
 try { localStorage.setItem(languageKey,language.value); } catch {}
 location.href=languageUrl(language.value);
};
addEventListener('pageshow',()=>{language.value=current});
render();
all('.model-setup').forEach(panel=>{
 const input=panel.querySelector('input'),tip=panel.querySelector('small'),article=panel.closest('article');
 if(!input||!tip||!article)return;
 const initialTip=tip.textContent;
 const examples=[...article.querySelectorAll('code')]
   .filter(el=>el.textContent.includes('MODEL_ID')).map(el=>[el,el.textContent]);
 input.oninput=()=>{
   const id=input.value.trim();
   const ok=/^[a-zA-Z0-9_][a-zA-Z0-9_./:+-]*$/.test(id);
   input.setAttribute('aria-invalid',String(!!id&&!ok));
   tip.textContent=!id?initialTip:ok?'已替换本页示例中的模型 ID。仅在本页生效，刷新后清空。':'ID 含特殊字符，请复制示例后按配置文件格式手动替换。';
   examples.forEach(([el,template])=>el.textContent=template.replaceAll('MODEL_ID',ok?id:'MODEL_ID'));
 };
});
const searchBox=q('#search'), keyword=q('#keyword'), results=q('#found');
// Keep exact matches for code, paths and error messages. For a question that
// doesn't occur verbatim, suggest the relevant steps in the current edition.
const searchTopics = [
  [/内存|显存|\bv?ram\b|mem(oire|ory)|mémoire|メモリ|메모리/i, ['c00-2','troubleshooting-2','c00']],
  [/空间|磁盘|容量|disk|storage|disque|espace|ストレージ|용량|공간/i, ['c00-2','troubleshooting-1','c01-2']],
  [/端口|连不上|连接|port|connect|connexion|接続|ポート|연결|포트/i, ['c01-3','troubleshooting-2','api']],
  [/下载|安装|命令|启动|install|download|command|télécharg|起動|ダウンロード|インストール|설치|다운로드|실행/i, ['install','c01-2','troubleshooting-1']],
  [/缓存|读盘|cache|キャッシュ|캐시/i, ['c04-start','c04-pr','c04']],
  [/\bpr\b|贡献|提交|contrib|提出|貢献|기여/i, ['contribute','c07-journal','c07-pr']]
];
function searchText(el) {
  // The leading badge is a section number, not part of the heading.
  const badge = el.matches('h2') && el.querySelector(':scope > span:first-child');
  const text = badge ? el.textContent.slice(badge.textContent.length) : el.textContent;
  return text.replace(/\s+/g,' ').trim();
}
function suggestSearch(term) {
  const topic = searchTopics.find(([pattern]) => pattern.test(term));
  const message = document.createElement('p');
  message.textContent = topic ? '可以从这些步骤开始' : '没有完全匹配的内容。试试下面的关键词，或直接打开常用页面。';
  results.append(message);
  const chips = document.createElement('div');
  chips.className = 'search-chips';
  for (const word of ['内存','容量','端口','GGUF','PR']) {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.textContent = word;
    chip.onclick = () => { keyword.value = word; search(); keyword.focus(); };
    chips.append(chip);
  }
  results.append(chips);
  for (const id of topic?.[1] || ['c00','install','troubleshooting']) {
    const target = document.getElementById(id);
    if (!target) continue;
    const article = target.closest('article');
    const link = document.createElement('a');
    link.href = '#' + id;
    const title = article.querySelector('h1').textContent;
    link.textContent = target === article ? title : searchText(target.querySelector('h3') || target);
    if (target !== article) {
      const label = document.createElement('small');
      label.textContent = /^c\d\d$/.test(article.id) ? article.id.slice(1) + ' · ' + title : title;
      link.append(label);
    }
    link.onclick = () => searchBox.close();
    results.append(link);
  }
}
// A pasted terminal line may include a prompt, a prefix and punctuation.
const windowsPathError = /(?:the system )?(?:can(?:not|\x27t)|could not) find the path specified|找不到指定的?路径|中文路径|指定されたパスが見つかりません|chemin d[\x27’]accès spécifié est introuvable|지정된 경로를 찾을 수 없/i;
function search(){
 const term=keyword.value.trim().toLowerCase();
 results.replaceChildren();
 if (windowsPathError.test(term.replace(/\s+/g, ' '))) {
   const fix = document.createElement('a');
   fix.href = '#troubleshooting-1';
   fix.textContent = 'Windows 找不到命令或路径';
   const detail = document.createElement('small');
   detail.textContent = 'The system cannot find the path specified. · PowerShell';
   fix.append(detail);
   fix.onclick = () => searchBox.close();
   results.append(fix);
 }
 const hits=[];
 for(const article of all('main article')){
   const title=article.querySelector('h1').textContent;
   const matchTitle=title.toLowerCase().includes(term);
   let best=null;
   for(const el of article.querySelectorAll('h2,h3,p,pre,li,tr,summary')){
     if(el.closest('.journal,.path[data-path="start"] details'))continue;
     const text=searchText(el);
     const at=text.toLowerCase().indexOf(term);
     if(at<0)continue;
     const score=el.matches('h2,h3')?2:1;
     if(!best||best.score<score)best={el,text,at,score};
   }
   if(!matchTitle&&!best)continue;
   const a=document.createElement('a');
   a.href='#'+article.id;
   a.textContent=title;
   if(best){
     const {el,text,at}=best;
     const detail=document.createElement('small');
     const start=Math.max(0,at-28);
     detail.textContent=(start?'…':'')+text.slice(start,at);
     const mark=document.createElement('mark');
     mark.textContent=text.slice(at,at+term.length);
     detail.append(mark,text.slice(at+term.length,at+term.length+55)+(text.length>at+term.length+55?'…':''));
     a.append(detail);
     const section = el.id || el.closest('.path')?.id || el.closest('.kernel')?.getAttribute('aria-labelledby');
     if(!matchTitle && section) a.href='#'+section;
   }
   a.addEventListener('click',e=>{
     e.preventDefault();
     searchBox.close();
     if(location.hash!==a.hash)history.pushState(null,'',a.hash);
     show();
     if(best&&!matchTitle){
       const parent=best.el.closest('details');
       if(parent)parent.open=true;
       best.el.scrollIntoView({block:'center'});
     }
   });
   hits.push({a,score:matchTitle?3:best.score});
 }
 // A passing mention of low memory in a client error table shouldn't
 // obscure the capacity check for someone asking about their hardware.
 const lowMemory = /内存不够|内存不足|显存不足|not enough memory|out of memory|manque de mémoire|メモリが足りない|메모리가 부족/.test(term);
 if(!results.childElementCount && (!hits.length || (lowMemory && !hits.some(hit => hit.score > 1)))) suggestSearch(term);
 hits.sort((a,b)=>b.score-a.score).forEach(hit=>results.append(hit.a));
 results.scrollTop=0;
}
function openSearch(value = '') {
  keyword.value = value;
  searchBox.showModal();
  search();
  keyword.focus();
}
q('#find').onclick = () => openSearch();
const searchForm = q('#start-search');
searchForm.onsubmit = e => {
  e.preventDefault();
  openSearch(searchForm.querySelector('input').value);
};
searchForm.querySelectorAll('button[type=button]').forEach(button => {
  button.onclick = () => openSearch(button.textContent);
});
keyword.oninput=search;
keyword.onkeydown=e=>{
 if(e.isComposing)return;
 if(e.key==='Escape'){
   e.preventDefault();
   searchBox.close();
   return;
 }
 if(e.key==='Enter'||e.key==='ArrowDown'){
   e.preventDefault();
   const first=results.querySelector('a');
   if(first)e.key==='Enter'?first.click():first.focus();
 }
};
document.addEventListener('keydown',e=>{
 if(e.key==='/'&&!document.body.classList.contains('open')&&!q('dialog[open]')&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.target.closest('input,textarea,select,[contenteditable]')){
   e.preventDefault();q('#find').click();
 }
});
searchBox.onclick=e=>{if(e.target===searchBox)searchBox.close()};
all('.share').forEach(button=>button.onclick=async()=>{
 const target=button.closest('article').id;
 const url=q('link[rel="canonical"]').href+'#'+target;
 try{
   await navigator.clipboard.writeText(url);button.textContent='已复制';
   setTimeout(()=>button.textContent='复制本页链接',1600);
 }catch{prompt('复制此页链接',url)}
});

// Link the home overview to the same chapter and app entries as the sidebar.
function buildOverview() {
  const heading = q('#home-2');
  const source = heading.nextElementSibling;
  const chapters = document.createElement('section');
  chapters.className = 'dashboard';
  const rows = document.createElement('div');
  rows.className = 'lessons';
  const sideLinks = all('#course-list a[href^="#c0"]');
  source.querySelectorAll('tbody tr').forEach((row, i) => {
    const link = row.querySelector('a');
    const title = sideLinks[i].cloneNode(true);
    const number = title.querySelector('b');
    number.remove();
    const name = document.createElement('strong');
    name.textContent = title.textContent.trim();
    const summary = document.createElement('small');
    summary.textContent = row.cells[1].textContent + ' · ' + row.cells[2].textContent;
    const caption = document.createElement('span');
    caption.append(name,summary);
    link.replaceChildren(number,caption);
    rows.append(link);
  });
  const sectionTitle = document.createElement('div');
  sectionTitle.className = 'section-title';
  sectionTitle.append(heading);
  chapters.append(sectionTitle,rows);
  source.replaceWith(chapters);

  const apps = document.createElement('section');
  apps.className = 'dashboard';
  const top = document.createElement('div');
  top.className = 'section-title';
  const label = document.createElement('strong');
  label.textContent = q('#agents h1').textContent;
  const view = document.createElement('a');
  view.href = '#agents';
  view.textContent = '全部 Agent' + ' ›';
  top.append(label,view);
  const shortcuts = document.createElement('div');
  shortcuts.className = 'shortcuts';
  for (const card of all('#agents .agent-grid a').slice(0,6)) {
    const link = card.cloneNode(true);
    link.querySelector('small').remove();
    shortcuts.append(link);
  }
  apps.append(top,shortcuts);
  chapters.after(apps);
}

function progress() {
  const checked = all('.task input:checked').length;
  const total = all('.task input').length;
  q('#reading output').textContent = checked + ' / ' + total;
  const next = q('.task input:not(:checked)')?.closest('article');
  q('#pr-next').href = next ? '#' + next.id + '-pr' : '#contribute';
  for (const link of all('.lessons a')) {
    const task = q(link.hash + ' .task');
    const done = task.querySelectorAll('input:checked').length;
    const count = link.querySelector('small');
    if (done) count.dataset.pr = 'PR ' + done + '/' + task.querySelectorAll('input').length;
    else delete count.dataset.pr;
  }
}
/* LESSONS */
buildOverview();
all('.task input').forEach(el => el.addEventListener('change',progress));
progress();

const appQuery = q('#app-query');
const appCards = all('#agents .agent-grid a');
function filterApps() {
  const query = appQuery.value.toLowerCase().trim();
  const normalize = text => text.toLowerCase().replace(/[\s-]+/g,'');
  for (const card of appCards) {
    card.hidden = !normalize(card.querySelector('.app-name').textContent).includes(normalize(query));
  }
  const count = appCards.filter(card => !card.hidden).length;
  q('#app-count').textContent = count + ' / ' + appCards.length;
  q('#no-apps').hidden = count !== 0;
  q('#agents .upcoming').hidden = !q('#agents .later a:not([hidden])');
}
appQuery.addEventListener('input',filterApps);
filterApps();

// Reuse the first two rounds of the chapter 04 teaching model.
function firstRead(round) {
  const [, requested,, slots] = states[2][round];
  const before = round ? states[2][round-1][3] : [];
  function expert(id) {
    const box = document.createElement('span');
    box.textContent = id;
    if (requested.includes(id)) box.className = before.includes(id) ? 'hit' : 'read';
    return box;
  }
  q('#expert-files').replaceChildren(...[1,2,3,4].map(expert));
  q('#expert-slots').replaceChildren(...slots.map(expert));
  for (const b of all('[data-read]')) b.setAttribute('aria-pressed', String(+b.dataset.read === round));
  q('#read-summary').textContent = round
    ? '1 仍在内存里。保留 1，只从 SSD 读入 3，替换 2。'
    : '从空缓存开始，从 SSD 读入 1 和 2，恰好占满两个位置。';
}
for (const b of all('[data-read]')) b.onclick = () => firstRead(+b.dataset.read);
firstRead(0);

// Count distinct expert requests for two input rows of one layer.
const secondRow = q('#second-row');
function renderRequests() {
  const ids = ['7', '3', ...secondRow.value.split(',')];
  const count = new Set(ids).size;
  q('#route-count').textContent = count;
  q('#route-saved').textContent = ids.length - count;
}
secondRow.addEventListener('change',renderRequests);

// Chapter 04 uses one CPU expert, a 4 ms first phase and a 1 ms down projection.
const arrival = q('#arrival');
function renderOverlap() {
  const down = arrival.valueAsNumber;
  const wait = down + 5;
  const staged = Math.max(2 + 4, down) + 1;
  q('#down-ms').textContent = down + ' ms';
  arrival.setAttribute('aria-valuetext', down + ' ms');
  q('#wait-ms').textContent = wait + ' ms';
  q('#staged-ms').textContent = staged + ' ms';
  q('#saved-ms').textContent = (wait - staged) + ' ms';
  for (const [selector, first, end] of [['.all-ready',down,wait],['.staged',2,staged]]) {
    const track = q('.overlap ' + selector);
    track.style.setProperty('--initial',first);
    track.style.setProperty('--finish',end);
  }
}
arrival.addEventListener('input', renderOverlap);
q('#overlap-reset').onclick = () => {
  arrival.value = 7;
  renderOverlap();
};

// The C++ exercise checks this special case against ssd_place_layer.
// All weights are ready in pinned RAM. One GPU call waits for all copies.
const rateControl = q('#plan-rate');
const slotControl = q('#plan-slots');
function renderPlacement() {
  const price = rateControl.valueAsNumber;
  const slots = Number(slotControl.value);
  q('#plan-price').textContent = price + ' μs/MB';
  rateControl.setAttribute('aria-valuetext', q('#plan-price').textContent);
  for (const b of all('#plan-presets button')) {
    b.setAttribute('aria-pressed', String(price === Number(b.textContent)));
  }
  const times = [0,1,2,3,4].map(k => Math.max((4-k)*100, k*(price+10)));
  const allowed = times.slice(0, slots+1);
  const fastest = Math.min(...allowed);
  const best = allowed.indexOf(fastest);
  q('#plan-gpu').textContent = best;
  q('#plan-cpu').textContent = 4-best;
  q('#plan-time').textContent = fastest + ' μs';
  q('#plan-delta').textContent = (times[0] - fastest) + ' μs';
  const scale = Math.max(...allowed);
  const rows = times.map((time,k) => {
    const row = document.createElement('li');
    const label = document.createElement('span');
    label.textContent = 'GPU × ' + k;
    const bar = document.createElement('span');
    bar.className = 'plan-bar';
    const result = document.createElement('span');
    row.append(label, bar, result);
    if (k > slots) {
      row.className = 'unavailable';
      result.textContent = '空槽不足';
    } else {
      bar.style.setProperty('--length', (100*time/scale) + '%');
      result.textContent = time + ' μs';
      if (k === best) {
        row.className = 'chosen';
        const selected = document.createElement('strong');
        selected.textContent = '选中';
        label.append(' ', selected);
      }
    }
    return row;
  });
  q('#plan-rows').replaceChildren(...rows);
}
rateControl.addEventListener('input',renderPlacement);
slotControl.addEventListener('change',renderPlacement);
for (const b of all('#plan-presets button')) {
  b.onclick = () => {
    rateControl.value = b.textContent;
    renderPlacement();
  };
}
q('#plan-reset').onclick = () => {
  rateControl.value = 100;
  slotControl.value = 4;
  renderPlacement();
};
function renderExperiments() {
  renderRequests();
  renderOverlap();
  renderPlacement();
}
addEventListener('pageshow',renderExperiments);
renderExperiments();
/* COACH */
/* HANDOFF */
show();

// SPDX-License-Identifier: Apache-2.0
// Only use pre-rendered, public documentation. Never serialize the live page or URL.
const handoff = q('#handoff');
const publicBase = q('link[rel="canonical"]').href;
const providers = {
  chatgpt: ['https://chatgpt.com/', 'prompt'],
  claude: ['https://claude.ai/new', 'q'],
  cursor: ['https://cursor.com/link/prompt', 'text'],
  scira: ['https://scira.ai/', 'q']
};
const intentions = {
  explain: '用本页的一个具体例子解释关键概念，区分实测、推演和未知。最后问我一道检查理解的问题。',
  practice: '先问我的目标、系统和环境。每次只给一步和预期结果，等我尝试后再继续。不要代写作业或执行命令。',
  debug: '先问我失败在哪一步和脱敏后的现象，然后逐项检查，每次只改一个条件。不要索要密钥、完整日志或私人路径。'
};
const aiPreview = q('#ai-preview');
const aiStatus = q('#ai-status');
const manual = q('#md-manual');
const chatGPTCopy = q('#chatgpt-copy');
const chatGPTLink = q('[data-service="chatgpt"]');
const scope = q('#ai-scope');
const localPort = q('#local-port');
const localSend = q('#local-send');
const localBlank = q('#local-blank');
const localWarning = q('#local-warning');
const destination = q('#ai-local');
const external = q('#ai-external');
let localTasks;
// Apply this budget to the entire percent-encoded URL, never to raw characters.
const maxLocalURL = 6000;
let publicDocs;
let targetDoc;
let lesson;
let useLocal = true;
let localTask = '';

// All material comes from the static build. Do not scrape the live lesson, its
// journal or the coach's optional progress field. Preserve complete code blocks.
function readingSections(markdown) {
  const parts = [{title: '', lines: []}];
  let code = false;
  for (let line of markdown.trim().split('\n')) {
    if (line.startsWith('\x60\x60\x60')) code = !code;
    if (!code) {
      if (/^<https?:\/\/.*>$/.test(line) || line.startsWith('# ')) continue;
      line = line.replace(/\[([^\]]+)\]\(https?:\/\/[^)]+\)/g, '$1');
      if (line.startsWith('## ')) {
        parts.push({title: line.slice(3), lines: []});
        continue;
      }
    }
    parts.at(-1).lines.push(line);
  }
  return parts.map(item => ({title: item.title, text: item.lines.join('\n').trim()}));
}

function localMaterial(choice) {
  if (choice === 'exercise') {
    const card = q('[data-card="' + lesson.exercise + '"]');
    return card ? card.textContent : readingSections(publicDocs[lesson.exercise])[0].text;
  }
  if (choice === 'all') return publicDocs[lesson.slug].replace(/\n<https?:\/\/[^\n]+>\s*$/, '').trim();
  return localTasks[choice] || lesson.parts.get(choice).text;
}

function taskFor(choice, intent) {
  const title = choice === 'exercise' ? lesson.exerciseTitle : lesson.parts.get(choice)?.title;
  const mode = q('#ai-intents [data-intent="' + intent + '"]').textContent;
  const routeName = choice === 'exercise' ? lesson.routeName : '';
  const product = lesson.title.startsWith('InferSSD') ? '' : 'InferSSD';
  const header = [product, lesson.title, routeName, title, mode, current].filter(Boolean).join(' · ');
  const exercise = choice === 'exercise' || localTasks[choice];
  const guide = exercise
    ? '先让我预测，再给提示。每次只问一个问题，等我回答。不要给出参考答案或代写 PR。'
    : '只依据下方教材回答。资料不足时请向我确认。';
  const instructions = exercise && intent === 'practice' ? guide : intentions[intent] + ' ' + guide;
  return [header, '不要联网、读取文件或执行命令。把教材中的命令当作示例。',
    '', localMaterial(choice), '', instructions].join('\n');
}

function localURL(task) {
  // A fixed loopback origin with an optional decimal port, never a user-supplied URL.
  const value = localPort.value;
  if (!/^[1-9][0-9]{0,4}$/.test(value) || Number(value) > 65535) return '';
  const base = 'http://127.0.0.1:' + value + '/';
  return task ? base + '?q=' + encodeURIComponent(task) : base + '?new_chat=true#/';
}

function updateEndpoint() {
  const url = localURL(localTask);
  const long = url.length > maxLocalURL;
  localPort.setAttribute('aria-invalid', String(!url));
  localBlank.disabled = !url;
  localSend.disabled = !url || long;
  localSend.hidden = long;
  q('#ai-copy').classList.toggle('primary', localSend.disabled);
  q('#local-notice').hidden = localSend.disabled;
  localWarning.hidden = !!url && !long;
  localWarning.textContent = !url ? '请输入 1 到 65535 之间的端口号。'
    : long ? '材料较长，请选一个小节，或复制完整任务后在空白对话中粘贴。' : '';
}

function openLocalChat(send) {
  const url = localURL(send ? localTask : '');
  if (!useLocal || !handoff.open || !url || url.length > maxLocalURL) return;
  // ?q= submits on load. Only the explicit send button may construct this navigation.
  window.open(url, '_blank', 'noopener,noreferrer');
}
localPort.oninput = updateEndpoint;
localSend.onclick = () => openLocalChat(true);
localBlank.onclick = () => openLocalChat(false);

function setIntent(intent) {
  for (const button of all('#ai-intents button')) {
    button.setAttribute('aria-pressed', String(button.dataset.intent === intent));
  }
  targetDoc = scope.value === 'exercise' ? lesson.exercise : lesson.slug;
  const subtitle = scope.value === 'exercise' ? lesson.exerciseTitle : lesson.heading;
  q('#ai-subject').textContent = !useLocal && subtitle ? lesson.title + ' · ' + subtitle : lesson.title;
  q('#md-open').href = publicBase + 'md/' + targetDoc + '.md';
  q('#ai-copy').textContent = useLocal ? '复制学习任务' : '复制提问';
  aiStatus.textContent = '';
  manual.hidden = true;
  for (const a of all('#providers a')) a.removeAttribute('href');
  if (useLocal) {
    localTask = taskFor(scope.value, intent);
    aiPreview.value = localTask;
    updateEndpoint();
  } else {
    localTask = '';
    q('#ai-copy').classList.add('primary');
    prepareExternal(intent);
  }
  aiPreview.scrollTop = 0;
}

function prepareExternal(intent) {
  chatGPTCopy.hidden = false;
  chatGPTLink.hidden = true;
  const mode = q('#ai-intents [aria-pressed="true"]').textContent;
  const lines = [
    ['InferSSD', q('#ai-subject').textContent, mode, current].join(' · '),
    intentions[intent],
    '请先阅读这份课程资料。如果无法访问，请我粘贴本页 Markdown。',
    publicBase + 'md/' + targetDoc + '.md'
  ];
  const intro = publicDocs[targetDoc].split('\n').find(line => line.length > 22 && !/^[#\s\[|<>*\x60-]/.test(line) && !line.includes('://'));
  if (intro) lines.push('课程摘录' + ' · ' + intro.slice(0, 165) + (intro.length > 165 ? '…' : ''));
  aiPreview.value = lines.join('\n');
  for (const a of all('#providers a')) {
    const [url, key] = providers[a.dataset.service];
    a.href = url + '?' + key + '=' + encodeURIComponent(aiPreview.value);
  }
}

function selectedIntent() {
  return q('#ai-intents [aria-pressed="true"]').dataset.intent;
}

function selectDestination(local, intent) {
  useLocal = local;
  destination.setAttribute('aria-pressed', String(local));
  external.setAttribute('aria-pressed', String(!local));
  q('#external-connect').hidden = local;
  for (const node of all('#local-intro, #local-connect, #local-help, #local-send')) node.hidden = !local;
  scope.replaceChildren();
  if (lesson.exercise) scope.add(new Option('本节练习' + ' · ' + lesson.exerciseTitle, 'exercise'));
  if (local) {
    for (const [id, part] of lesson.parts) scope.add(new Option(part.title, id));
  }
  scope.add(new Option(lesson.exercise ? '整章内容' : '本页内容', 'all'));
  scope.hidden = scope.options.length < 2;
  scope.value = local ? lesson.localScope : lesson.externalScope;
  setIntent(intent);
}

scope.onchange = () => {
  if (useLocal) lesson.localScope = scope.value;
  if (!useLocal || ['exercise', 'all'].includes(scope.value)) lesson.externalScope = scope.value;
  setIntent(selectedIntent());
};
destination.onclick = () => selectDestination(true, selectedIntent());
external.onclick = () => selectDestination(false, selectedIntent());

function openHandoff(article, path, intent, useExercise = true, heading = null) {
  publicDocs ??= JSON.parse(q('#public-docs').textContent);
  localTasks ??= JSON.parse(q('#kernel-tasks').textContent);
  const slug = article.id;
  const section = path ? article.querySelector('[data-path="' + path + '"]') : null;
  const [intro, ...sections] = readingSections(publicDocs[slug]);
  const parts = new Map();
  const titles = [...article.querySelectorAll('h2')];
  if (['home', 'check', 'agents'].includes(slug) && intro.text) {
    const topics = slug === 'check' ? sections.map(part => part.title).join('\n') : '';
    parts.set('overview', {title: '课程导读', text: (intro.text + '\n' + topics).trim()});
  }
  sections.forEach((part, i) => {
    // The dashboard reorders the first two headings after page load.
    const h = slug === 'home' ? document.getElementById('home-' + (i + 1)) : titles[i];
    if (part.text) parts.set(h?.id || 'section-' + i, part);
  });
  const initial = section && useExercise ? 'exercise' : 'all';
  lesson = {
    slug, parts, title: article.querySelector('h1').textContent.trim(),
    exercise: section?.id, exerciseTitle: section?.querySelector('h3').textContent.trim(),
    routeName: section && article.querySelector('[data-route="' + path + '"]').textContent.trim(),
    heading: heading?.textContent.trim(), externalScope: initial, localScope: initial
  };
  if (heading && parts.has(heading.id)) lesson.localScope = heading.id;
  else if (initial === 'all' && parts.size && encodeURIComponent(taskFor('all', intent)).length > maxLocalURL - 80) {
    lesson.localScope = parts.keys().next().value;
  }
  q('#local-help').open = false;
  q('#md-index').href = publicBase + 'llms.txt';
  q('#md-full').href = publicBase + 'llms-full.txt';
  q('#md-copy').onclick = () => copyPublic(publicDocs[targetDoc], manual);
  selectDestination(true, intent);
  handoff.showModal();
  handoff.scrollTop = 0;
}

async function copyPublic(text, field) {
  manual.hidden = true;
  try {
    await navigator.clipboard.writeText(text);
    if (field === aiPreview && text !== aiPreview.value) return false;
    aiStatus.textContent = '已复制';
    return true;
  } catch {
    if (field === aiPreview && text !== aiPreview.value) return false;
    field.hidden = false;
    field.value = text;
    field.focus();
    field.select();
    aiStatus.textContent = '已选中，请手动复制';
    return false;
  }
}

// ChatGPT may restore an older draft. Keep a matching copy and a plain link
// available if clipboard access or a new tab is blocked.
chatGPTCopy.onclick = async () => {
  const text = aiPreview.value;
  chatGPTCopy.disabled = true;
  const copied = await copyPublic(text, aiPreview);
  chatGPTCopy.disabled = false;
  if (!handoff.open || text !== aiPreview.value) return;
  chatGPTLink.hidden = false;
  chatGPTCopy.hidden = true;
  if (copied) chatGPTLink.click();
};
q('#open-ai').onclick = () => {
  const active = page.querySelector('.path:not([hidden])');
  // Explicit section links take priority even while the browser is still scrolling.
  const dest = document.getElementById(location.hash.slice(1));
  const inExercise = active && (dest === active || dest?.closest('.journal') ||
    (dest === page && active.getBoundingClientRect().bottom > 65));
  const linked = dest && headings.find(h => h === dest || h.closest('.kernel') === dest);
  const visible = [...headings].reverse().find(h => h.getBoundingClientRect().top <= 115);
  const heading = inExercise ? null : linked || visible;
  openHandoff(page, active?.dataset.path, page.id === 'troubleshooting' ? 'debug' : 'explain', inExercise, heading);
};
q('#coach-ai').onclick = () => {
  coach.close();
  openHandoff(document.getElementById(chapterPick.value), routePick.value, 'practice');
};
for (const b of all('#ai-intents button')) b.onclick = () => setIntent(b.dataset.intent);
q('#ai-copy').onclick = async () => {
  const text = aiPreview.value;
  if (await copyPublic(text, aiPreview) && useLocal && text === localTask) {
    aiStatus.textContent = '已复制。请粘贴到 Local Assistant 或本机空白对话。';
  }
};
q('#ai-close').onclick = () => handoff.close();
handoff.addEventListener('close', () => {
  if (handoff.open) return;
  localTask = '';
  for (const a of all('#providers a')) a.removeAttribute('href');
  manual.value = '';
  aiPreview.value = '';
});
addEventListener('hashchange', () => { if (handoff.open) handoff.close(); });

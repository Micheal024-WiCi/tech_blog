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
let publicDocs;
let targetDoc;

function setIntent(intent) {
  for (const button of all('#ai-intents button')) {
    button.setAttribute('aria-pressed', String(button.dataset.intent === intent));
  }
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
  aiPreview.scrollTop = 0;
  aiStatus.textContent = '';
  manual.hidden = true;
  for (const a of all('#providers a')) {
    const [url, key] = providers[a.dataset.service];
    a.href = url + '?' + key + '=' + encodeURIComponent(aiPreview.value);
  }
}

function openHandoff(article, path, intent, useExercise = true, heading = null) {
  publicDocs ??= JSON.parse(q('#public-docs').textContent);
  const slug = article.id;
  const section = path && article.querySelector('[data-path="' + path + '"]');
  const scope = q('#ai-scope');
  const title = article.querySelector('h1').textContent;
  scope.hidden = !section;
  scope.value = section && useExercise ? 'exercise' : 'all';
  const chooseDoc = mode => {
    const isExercise = section && scope.value === 'exercise';
    targetDoc = isExercise ? section.id : slug;
    const subtitle = isExercise ? section.querySelector('h3') : heading;
    q('#ai-subject').textContent = subtitle ? title + ' · ' + subtitle.textContent.trim() : title;
    q('#md-open').href = publicBase + 'md/' + targetDoc + '.md';
    setIntent(mode);
  };
  scope.onchange = () => chooseDoc(q('#ai-intents [aria-pressed="true"]').dataset.intent);
  q('#md-index').href = publicBase + 'llms.txt';
  q('#md-full').href = publicBase + 'llms-full.txt';
  q('#md-copy').onclick = () => copyPublic(publicDocs[targetDoc], manual);
  chooseDoc(intent);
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
  const inExercise = active && (dest === page || dest === active) && active.getBoundingClientRect().bottom > 65;
  const heading = dest && headings.find(h => h === dest || h.closest('.kernel') === dest);
  openHandoff(page, active?.dataset.path, page.id === 'troubleshooting' ? 'debug' : 'explain', inExercise, heading);
};
q('#coach-ai').onclick = () => {
  coach.close();
  openHandoff(document.getElementById(chapterPick.value), routePick.value, 'practice');
};
for (const b of all('#ai-intents button')) b.onclick = () => setIntent(b.dataset.intent);
q('#ai-copy').onclick = () => copyPublic(aiPreview.value, aiPreview);
q('#ai-close').onclick = () => handoff.close();
handoff.addEventListener('close', () => {
  manual.value = '';
  aiPreview.value = '';
});
addEventListener('hashchange', () => { if (handoff.open) handoff.close(); });

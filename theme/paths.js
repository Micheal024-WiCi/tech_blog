// Track notes are separate from the original 24 self-checks. No data leaves the reader.
const journals = all('.journal');
const draftTitle = q('.draft-title');
const draftRepo = q('#draft-repo');
const draftTemplate = q('#draft-template');
const courseName = 'COURSE_NAME';
const engineRepo = 'ENGINE_REPO';
const repoName = url => url.split('/').slice(-2).join('/');
const engineFields = all('#engine-draft textarea');
const draftStatus = q('#draft-status');
const titleKey = () => keyFor(draftRepo.value === 'engine' ? 'engine-title' : 'title');
const engineKey = input => keyFor('engine-' + input.dataset.key);
function updateDraftTarget() {
  const engine = draftRepo.value === 'engine';
  q('#engine-draft').hidden = !engine;
  q('#course-draft').hidden = engine;
  draftTitle.value = recall(titleKey());
  for (const input of engineFields) input.value = recall(engineKey(input));
  draftStatus.textContent = '';
  checkDraft();
  draftTemplate.href = engine
    ? engineRepo + '/blob/main/.github/pull_request_template.md'
    : 'course-pr-template.md';
  q('#draft-guidance').textContent = (engine ? repoName(engineRepo) : courseName) + ' · ' +
    (engine ? '先在最新上游复现并查重。只保留真实问题的证据，移除课堂模拟和私人信息。'
            : '结课作业请标明章节和希望得到的反馈。请将作业提交到教程仓库。');
}
function checkDraft() {
  q('.export').disabled = draftRepo.value === 'engine' &&
    [draftTitle, ...engineFields.filter(input => input.required)].some(input => !input.value.trim());
}
for (const input of [draftTitle, ...engineFields]) {
  input.oninput = () => {
    remember(input === draftTitle ? titleKey() : engineKey(input), input.value, q('.draft'));
    checkDraft();
  };
}
draftRepo.onchange = () => {
  updateDraftTarget();
  remember(keyFor('repo'), draftRepo.value, q('.draft'));
};
const memory = new Map();
function recall(key) {
  if (memory.has(key)) return memory.get(key);
  try { return localStorage.getItem(key) || ''; } catch { return ''; }
}
function remember(key, value, journal) {
  memory.set(key,value);
  let status = '已保存到本机';
  try { localStorage.setItem(key,value); } catch { status = '浏览器无法保存，请在离开前导出。'; }
  if (journal) journal.querySelector(':scope > output').textContent = status;
}

let route = recall('infer-path') === 'source' ? 'source' : 'start';
const keyFor = index => 'infer-notes-v1-' + route + '-' + index;
const report = q('.sheet textarea');
const reportStatus = q('#report-status');
const reportKey = () => 'infer-report-v1-' + current + '-' + route;
const unsavedReports = new Set();
function restoreReport() {
  const key = reportKey();
  // An intentionally empty report is different from a first visit.
  let value = memory.get(key);
  try { value ??= localStorage.getItem(key); } catch {}
  report.value = value ?? report.defaultValue;
  reportStatus.textContent = unsavedReports.has(key) ? '浏览器无法保存，请在离开前导出。'
    : value == null ? '' : '已恢复此浏览器中的报告草稿。';
}
report.oninput = () => {
  const key = reportKey();
  memory.set(key, report.value);
  try {
    localStorage.setItem(key, report.value);
    unsavedReports.delete(key);
    reportStatus.textContent = '草稿已暂存到此浏览器。';
  } catch {
    unsavedReports.add(key);
    reportStatus.textContent = '浏览器无法保存，请在离开前导出。';
  }
};
addEventListener('beforeunload', event => {
  if (unsavedReports.size) {
    event.preventDefault();
    event.returnValue = true;
  }
});
const headingFor = journal => journal.querySelector('.field-name').textContent;
const fields = [];
function refreshNotebook() {
  const hasNote = journals.map((_,i) => Boolean(recall(keyFor(i)).trim()));
  const done = hasNote.filter(Boolean).length;
  const bookmark = document.getElementById(recall('infer-place-v1-' + route));
  const last = bookmark?.closest('article');
  const i = journals.findIndex(j => j.closest('article') === last);
  const finished = done === journals.length;
  const review = i >= 0 && !bookmark.dataset.path && !bookmark.classList.contains('journal');
  let next = hasNote.findIndex((marked,k) => !marked && k >= i);
  if (next < 0) next = hasNote.indexOf(false);
  if (review) next = i;
  const number = String(next).padStart(2,'0');
  const target = next === i && (review || !hasNote[i]) && i >= 0
    ? bookmark.id : 'c' + number + '-' + route;
  q('#notebook span').textContent = route === 'start' ? '零基础笔记' : '源码笔记';
  q('#notebook b').textContent = done + ' / ' + journals.length;
  q('#reading progress').value = done;
  const newReader = i < 0 && !done;
  q('#resume').hidden = newReader;
  for (const link of all('#reading .resume-practice, #resume')) {
    link.href = finished ? '#c07-journal' : '#' + target;
    link.textContent = finished ? '整理或导出草稿 →'
      : (newReader ? '开始第 00 章 →' : '继续第 {0} 章 →'.replace('{0}',number));
  }
  // Keep the chapter target for the tutor. Only the sidebar follows the first-run guide.
  if (newReader && (page.id === 'home' || page.id === 'quickstart')) {
    const guide = page.id === 'home' ? '#quickstart' : '#install';
    const nextGuide = q('#reading .resume-practice');
    nextGuide.href = guide;
    nextGuide.textContent = q(guide + ' h1').textContent + ' →';
  }
  for (const link of all('#course-list a[href^="#c0"],.lessons a')) {
    const index = Number(link.hash.slice(2,4));
    link.classList.toggle('next', !finished && index === next);
    link.classList.toggle('complete', hasNote[index]);
  }
  q('.journal-done').hidden = !finished;
}
function addField(input, index, journal) {
  fields.push({input,index});
  input.addEventListener('input', () => {
    remember(keyFor(index), input.value, journal);
    refreshNotebook();
    for (const field of fields) {
      if (field.index === index && field.input !== input) field.input.value = input.value;
    }
  });
}

const finalJournal = journals[journals.length - 1];
journals.forEach((journal, index) => {
  const label = journal.querySelector('.field-name').closest('label');
  addField(label.querySelector('textarea'), index, journal);
  if (journal === finalJournal) return;
  const copy = label.cloneNode(true);
  copy.querySelector('span').className = 'review-label';
  addField(copy.querySelector('textarea'), index, finalJournal);
  q('.review-notes').append(copy);
});
// Keep the final review answer next to the other seven fields, in chapter order.
q('.review-notes').append(finalJournal.querySelector('label'));

function choosePath(name) {
  route = name === 'source' ? 'source' : 'start';
  remember('infer-path', route);
  for (const tab of page.querySelectorAll('[data-route]')) {
    if (tab.dataset.route === route) tab.setAttribute('aria-current','true');
    else tab.removeAttribute('aria-current');
  }
  for (const block of page.querySelectorAll('[data-path],[data-prompt]')) {
    block.hidden = (block.dataset.path || block.dataset.prompt) !== route;
  }
  const next = page.querySelector('.next-path');
  if (next) {
    next.href = next.hash.replace(/-(start|source)$/, '-' + route);
    next.textContent = route === 'source' ? '下一章研究 →' : '下一章体验 →';
  }
  for (const {input,index} of fields) {
    input.value = recall(keyFor(index));
    input.placeholder = journals[index].querySelector('[data-prompt="' + route + '"] .example').textContent;
  }
  page.querySelector('.journal output').textContent = '';
  draftRepo.value = recall(keyFor('repo')) === 'engine' ? 'engine' : 'tutorial';
  updateDraftTarget();
  if (page.id === 'c07') restoreReport();
}

const retryQuestions = [
  '收起 1 后，这一轮还要用 1，得从哪里再取一次？',
  '服务就绪能说明加法答对了吗？再找找最后一行回复。',
  '把请求里的模型名和服务列出的名字逐字对照，哪两个字段应该相同？',
  '先找第 9 格和第 16 格。它们在同一行吗？',
  '第一次拿到 4 和下一次用到 4，哪一次有机会直接复用？',
  '这行记录指明了哪一层、哪个阶段？还能推出其他层也一样吗？',
  '复制全文要等第一个字，还是最后一个字？',
  '如果你是评审，只知道链接坏了，能定位并验证修复吗？'
];
for (const quiz of all('.predict')) {
  const choices = [...quiz.querySelectorAll('button')];
  const answer = Number(quiz.dataset.answer) - 1;
  choices.forEach((choice,i) => {
    choice.onclick = () => {
      for (const button of choices) button.setAttribute('aria-pressed', String(button === choice));
      const correct = i === answer;
      remember('infer-quiz-' + quiz.closest('article').id, String(i));
      quiz.classList.toggle('correct', correct);
      quiz.querySelector('output').textContent = correct ? '答对了。看看理由和你的想法是否一样。'
        : retryQuestions[Number(quiz.closest('article').id.slice(1))] + ' ' + '再试一次，或展开下方解释。';
      if (correct) quiz.nextElementSibling.open = true;
    };
  });
  const last = recall('infer-quiz-' + quiz.closest('article').id);
  if (last === '0' || last === '1') choices[Number(last)].click();
}

const simulator = q('#c04 .lab');
const backToLab = document.createElement('a');
backToLab.href = '#c04-start';
backToLab.textContent = '打开两槽与三槽推演 ↑';
simulator.before(backToLab);
q('#c04-start .predict').previousElementSibling.before(simulator);

q('.export').onclick = () => {
  const engine = draftRepo.value === 'engine';
  const label = finalJournal.closest('article').querySelector('[aria-current="true"]').textContent;
  const sections = ['# ' + (draftTitle.value.trim() || '待补充'),
    q('#draft-guidance').textContent, '本地草稿，请先查重和脱敏。'];
  if (engine) {
    for (const input of engineFields) {
      sections.push('## ' + input.closest('label').querySelector('span').textContent, input.value.trim() || '待补充');
    }
  } else {
    sections.push('InferSSD · ' + label);
    journals.forEach((journal,i) => sections.push('## ' + headingFor(journal), recall(keyFor(i)).trim() || '待补充'));
  }
  // Use the public URL even when a draft is exported from a local preview.
  sections.push(new URL(draftTemplate.getAttribute('href'), publicBase).href);
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([sections.join('\n\n') + '\n'],{type:'text/markdown;charset=utf-8'}));
  link.download = 'InferSSD-' + (engine ? 'engine' : 'course') + '-' + route + '-draft.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};

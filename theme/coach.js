// Only explicit user input and public task cards can enter the clipboard.
const coach = q('#coach');
const chapterPick = q('#coach-chapter');
const routePick = q('#coach-route');
const step = q('#coach-step');
const preview = q('#coach-preview');
const statusLine = q('#coach-status');
const lessonLink = q('#coach-visit');
for (const chapter of all('#course-list a')) {
  const id = chapter.hash.slice(1);
  const title = chapter.querySelector('b').textContent + ' · ' + q('#' + id + ' h1').textContent;
  chapterPick.add(new Option(title, id));
}
for (const tab of all('#c00 [data-route]')) {
  routePick.add(new Option(tab.textContent, tab.dataset.route));
}

function prepareTask() {
  const key = chapterPick.value + '-' + routePick.value;
  const card = q('[data-card="' + key + '"]');
  const title = chapterPick.selectedOptions[0].text;
  const label = routePick.selectedOptions[0].text;
  const base = q('link[rel="canonical"]').href;
  const lines = [
    'InferSSD · ' + title + ' · ' + label + ' · ' + current,
    readGuide, guideURL, routing,
    card ? card.textContent : readingSections(publicDocs[key])[0].text,
    '按我的语言逐步引导，每次只问一个问题，等我尝试后再提示。不要代写作业或执行命令。最后请我自己写一条贡献笔记。'
  ];
  if (step.value.trim()) lines.splice(4, 0, '我的进度 · ' + step.value.trim());
  lines.push(base + '#' + key, 'learn-inferssd ' + q('#coach-version').textContent);
  preview.value = lines.join('\n');
  preview.scrollTop = 0;
  lessonLink.href = '#' + key;
  statusLine.textContent = '';
}

function resetTask() {
  step.value = '';
  prepareTask();
}
chapterPick.onchange = routePick.onchange = resetTask;
step.oninput = prepareTask;
async function showStudyTools(install, chapter, path) {
    if (!await loadMaterials()) return;
    chapterPick.value = chapter;
    routePick.value = path;
    resetTask();
    const details = q('#coach-install');
    details.open = install;
    coach.showModal();
    coach.scrollTop = 0;
    if (install) {
      details.querySelector('summary').focus({preventScroll:true});
      details.scrollIntoView({block:'nearest'});
    }
}
for (const trigger of all('[data-coach]')) {
  trigger.onclick = () => {
    if (trigger.dataset.coach === 'install') return showStudyTools(true, 'c00', route);
    if (page.id !== 'home') return aiTrigger.click();
    const chapter = q('#resume').hash.slice(1,4);
    openHandoff(document.getElementById(chapter), route, 'practice');
  };
}
q('#coach-close').onclick = () => coach.close();
lessonLink.onclick = () => coach.close();
coach.onclose = () => {
  if (coach.open) return;
  step.value = preview.value = statusLine.textContent = '';
  q('#coach-install').open = false;
};
addEventListener('hashchange', () => { if (coach.open) coach.close(); });
q('#coach-copy').onclick = async () => {
  const text = preview.value;
  try {
    await navigator.clipboard.writeText(text);
    if (preview.value === text) statusLine.textContent = '已复制，粘贴到助手即可';
  } catch {
    if (preview.value !== text) return;
    preview.focus();
    preview.select();
    statusLine.textContent = '已选中，请手动复制';
  }
};

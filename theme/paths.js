// Track notes are separate from the original 24 self-checks. No data leaves the reader.
const journals = all('.journal');
const draftTitle = q('.draft-title');
const memory = new Map();
function recall(key) {
  if (memory.has(key)) return memory.get(key);
  try { return localStorage.getItem(key) || ''; } catch { return ''; }
}
function remember(key, value, journal) {
  memory.set(key,value);
  let status = '已保存到本机';
  try { localStorage.setItem(key,value); } catch { status = '浏览器无法保存，请在离开前导出。'; }
  if (journal) journal.querySelector('output').textContent = status;
}

let route = recall('infer-path') === 'source' ? 'source' : 'start';
const keyFor = index => 'infer-notes-v1-' + route + '-' + index;
const headingFor = journal => journal.querySelector('.field-name').textContent;
const fields = [];
function refreshNotebook() {
  const done = journals.filter((_,i) => recall(keyFor(i)).trim()).length;
  q('#notebook b').textContent = done + ' / ' + journals.length;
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
addField(draftTitle, 'title', finalJournal);
journals.forEach((journal, index) => {
  const label = journal.querySelector('label');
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
    if (index !== 'title') {
      input.placeholder = journals[index].querySelector('[data-prompt="' + route + '"] .example').textContent;
    }
  }
  page.querySelector('.journal output').textContent = '';
}

for (const quiz of all('.predict')) {
  const choices = [...quiz.querySelectorAll('button')];
  const answer = Number(quiz.dataset.answer) - 1;
  choices.forEach((choice,i) => {
    choice.onclick = () => {
      for (const button of choices) button.setAttribute('aria-pressed', String(button === choice));
      const correct = i === answer;
      quiz.classList.toggle('correct', correct);
      quiz.querySelector('output').textContent = correct ? '答对了。看看理由和你的想法是否一样。' : '再试一次，或展开下方解释。';
      if (correct) quiz.nextElementSibling.open = true;
    };
  });
}

const simulator = q('#c04 .lab');
const backToLab = document.createElement('a');
backToLab.href = '#c04-start';
backToLab.textContent = '打开两槽与三槽推演 ↑';
simulator.before(backToLab);
q('#c04-start .predict').previousElementSibling.before(simulator);

q('.export').onclick = () => {
  const note = i => recall(keyFor(i)).trim() || '待补充';
  const label = finalJournal.closest('article').querySelector('[aria-current="true"]').textContent;
  const sections = ['# ' + note('title'), 'InferSSD · ' + label, '本地草稿，请先查重和脱敏。'];
  journals.forEach((journal,i) => sections.push('## ' + headingFor(journal), note(i)));
  sections.push('https://github.com/wici-ai/inferssd/blob/main/.github/pull_request_template.md');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([sections.join('\n\n') + '\n'],{type:'text/markdown;charset=utf-8'}));
  link.download = 'InferSSD-' + route + '-draft.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};

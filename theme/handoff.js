// SPDX-License-Identifier: Apache-2.0
// Only use pre-rendered, public documentation. Never serialize the live page or URL.
const handoff = q('#handoff');
const publicBase = q('link[rel="canonical"]').href;
const guideURL = new URL('../agent.md', publicBase).href;
// Keep offline prompts self-contained. Only a browsing assistant receives
// instructions to follow the public guide URL before opening a lesson.
const routing = '结课作业和教程改进投当前教程仓库 {course}。真实引擎问题先复现、查重，再引导我向 {engine} 提独立 PR。不要代发。'
  .replace('{course}', courseName).replace('{engine}', repoName(engineRepo));
const readGuide = '请先读课程 agent.md，再读本节。打不开时先用摘要，并请我粘贴缺少的材料。';
const triage = '区分教学示例、环境、第三方客户端和官方引擎。请我在上游最新版做最小复现，核对 Issues 和已有 PR。已有修复就复测，证据不足就说明未知。';
const prOpening = '若我尚未描述问题，首轮只问这一句：“你想请人评审结课作业，还是在使用时遇到了实际问题？”不要开场白、总结或表格。';
const providers = {
  chatgpt: ['https://chatgpt.com/', 'prompt'],
  claude: ['https://claude.ai/new', 'q'],
  cursor: ['https://cursor.com/link/prompt', 'text'],
  scira: ['https://scira.ai/', 'q']
};
const intentions = {
  explain: '用本页的一个具体例子解释关键概念，区分实测、推演和未知。最后问我一道检查理解的问题。',
  practice: '先问我的目标、系统和环境。每次只给一步和预期结果，等我尝试后再继续。不要代写作业或执行命令。',
  debug: '先问我失败在哪一步和脱敏后的现象，然后逐项检查，每次只改一个条件。不要索要密钥、完整日志或私人路径。' + ' ' + triage,
  contribute: triage + ' ' + '若确认是尚未解决的引擎缺陷，请邀请我按上游 AGENTS.md 和 PR 模板准备失败用例、最小修复、复测和未覆盖项。作业只评审我的尝试。一次只问一个问题。若目标不明，先问是结课作业还是实际遇到的问题。不要执行命令或发布内容。'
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
const quickStudy = q('#quick-study');
const hintButton = q('#ask-hint');
const cancelHint = q('#cancel-hint');
const hintResult = q('#hint-result');
let pendingHint;
const firstQuestions = [
  ['下一轮要用 3 和 1，桌上哪张纸还会用到？', '按最大层为每层预留时，哪些位置会空着？'],
  ['服务已经就绪，怎样确认这次对话也成功了？', '怎样确认测试使用的是指定版本的代码？'],
  ['程序找不到模型，先比对哪两个名字？', '去掉一层后，哪些输入仍应保持不变？'],
  ['每页八格，第 9 格和第 16 格在哪两页？', '起点偏移一个字节，读取范围会怎么变？'],
  ['C 轮开始时，两组缓存里都有专家 4 吗？', '每层少分一个字节时，三层还能覆盖总量吗？'],
  ['哪一列能说明这一层有多少工作交给 GPU？', '修改取整方式后，哪个测试应该先失败？'],
  ['想复制全文，需要比较哪个时刻？', '输入长度相同，怎样确认提示内容也相同？'],
  ['怎样让另一位读者复现这条失效链接？', '三层用例能暴露四层用例漏掉的什么问题？']
];

// Feedback is checked in the reader. Model hints use the current public
// question and its teaching rule, never an answer, journal or transcript.
const cacheSteps = [
  {
    question: 'C 轮从 1、3 开始，依次要用 3、3、4、1。两槽最后留下谁？',
    choices: ['3, 4', '1, 3', '1, 4'], correct: 1,
    cue: '两槽原有 1 和 3，本轮需要 3、3、4、1。我想用 4 换掉 1。请追问换走前要检查本轮最后还需要谁。',
    rule: '先保护本轮会用到的所有已有专家，即使它最后才被访问。',
    retry: '再看本轮最后一个请求。它在轮开始时就在缓存里，轮到 4 时能把它换走吗？',
    alternate: '3 在本轮也要用，能把它换走吗？'
  },
  {
    question: '三槽从 1、2、3 开始。C 轮结束后留下谁？',
    cue: '三槽原有 1、2、3，本轮需要 3、3、4、1。请问我哪个原有专家在本轮没有被请求，可以让位。',
    choices: ['1, 2, 3', '2, 3, 4', '1, 3, 4'], correct: 2,
    rule: '本轮用不到的旧成员可以让位给新专家。',
    retry: '对照 C 轮请求，哪个旧成员一次也没用到？'
  },
  {
    question: 'C 轮第一次取 4，两槽和三槽各发几次读取请求？',
    cue: '两种容量都第一次请求专家 4。请只问我在读取前是否已经缓存了它。',
    choices: ['3 / 3', '3 / 0', '0 / 0'], correct: 0,
    rule: '未命中要读三组权重，能否留下是下一件事。',
    retry: '取 4 之前，哪一组已经有它了？'
  },
  {
    question: 'D 轮只用 1、3。两槽和三槽各读几次？',
    cue: 'D 轮只请求专家 1 和专家 3。请用一句话问我它们在两槽缓存和三槽缓存里是否都还在。',
    choices: ['3 / 0', '0 / 0', '3 / 3'], correct: 1,
    rule: '已有的专家可以直接复用。',
    retry: 'D 轮需要的成员，哪一个在 C 轮后不在缓存里？'
  },
  {
    question: '再单独探测 4。两槽和三槽各读几次？',
    cue: '只比较两槽缓存和三槽缓存。请用这两个名称问我，C 轮后哪一种保留了专家 4。',
    accepts: isProbeQuestion,
    choices: ['0 / 3', '3 / 3', '3 / 0'], correct: 2,
    rule: '再次访问时才看得出之前是否留下了 4。',
    retry: 'C 轮结束后，两槽缓存和三槽缓存中，哪一种还保留着专家 4？'
  },
  {
    question: '这次推演能支持哪条结论？',
    cue: '我想根据模拟的读取次数推断解码变快。请追问我有没有实际测过生成相同文本所用的时间。',
    measurement: true,
    choices: ['再次访问 4 时少读三次', '解码一定更快'], correct: 0,
    rule: '模拟读取次数不能代替真机解码计时。',
    retry: '这次记录的是请求数，还是生成同样多文字所用的时间？'
  }
];
const patchSteps = [
  {
    question: 'B 轮从 1、2 开始，请求 3、1。先保护哪位旧成员？',
    cue: 'B 轮的缓存规则是先保护本轮还会用到的旧专家。请只问我本轮稍后还会用到哪位旧专家，不写编号。',
    choices: ['2', '1'], correct: 1,
    rule: '先检查整轮请求，再考虑换出谁。',
    retry: '后一个请求会用到哪位旧成员？'
  },
  {
    question: 'B 轮结束时，两槽和三槽分别留下谁？',
    cue: 'B 轮中请求新专家时还有空槽。请问我是否有必要淘汰旧成员。',
    choices: ['1, 3 / 1, 2, 3', '1, 3 / 1, 3', '2, 3 / 1, 2, 3'], correct: 0,
    rule: '有空位时，加入新成员无须换出旧成员。',
    retry: '先检查受保护的成员还在不在，再数三槽原来有几个空位。'
  },
  {
    question: '计数正确却留下了错误的成员，应该再检查什么？',
    cue: '计数测试已经通过。请问我两组计数相同时还要比较什么。',
    choices: ['再数一次命中', '对比实际成员与预期成员'], correct: 1,
    rule: '计数相同，成员仍可能不同。',
    retry: '两个不同的成员列表能有相同的命中次数吗？'
  }
];
const prCases = [
  ['结课作业', '把改动和验证记录交给教程仓库，说明希望评审哪一点。', '我准备提交结课作业。如何说明本次改动和验证结果？'],
  ['真实故障', '先在最新上游复现，再查重。请勿粘贴密钥或私人路径。', '我遇到了真实故障。怎样用最少的步骤复现？'],
  ['已有修复', '先确认版本包含补丁，再复测原步骤，避免重复提交。', '先确认修复是否已发布。如何确认你安装的版本包含修复？']
];
const stepChoices = q('#step-choices');
const stepFeedback = q('#step-feedback');
const stepNext = q('#step-next');
const stepReset = q('#step-reset');
let steps, stepIndex, stepPrompt, practiceTask, stepKey;

// Save only positions. Rebuild feedback and prompts from the current edition,
// never from stored text, a model response or the reader's notes.
function saveStep(index, choice = -1) {
  if (stepKey) remember(stepKey, JSON.stringify({index, choice}));
  renderStep(index, choice);
}

function readStep() {
  const stored = stepKey && recall(stepKey);
  if (!stored) return;
  let saved;
  try { saved = JSON.parse(stored); } catch { return; }
  const {index, choice} = saved || {};
  // The index just past the last question represents completion.
  if (!Number.isInteger(index) || index < 0 || index > (steps?.length ?? 0)) return;
  if (!Number.isInteger(choice)) return;
  if (steps) {
    const step = steps[index];
    if (choice !== -1 && (!step?.choices[choice] || choice === step.correct)) return;
  } else if (!prCases[choice]) return;
  return {index, choice};
}

function renderStep(index = 0, selection = -1) {
  resetHint();
  stepIndex = index;
  stepPrompt = '';
  const step = steps?.[stepIndex];
  const wrong = step ? selection : -1;
  let feedback = '';
  if (wrong >= 0) feedback = step.alternate && wrong === 2 ? step.alternate : step.retry;
  else if (stepIndex) feedback = '答对了。' + ' ' + steps[stepIndex - 1].rule;
  else if (selectedIntent() === 'contribute' && selection >= 0) {
    [, feedback, stepPrompt] = prCases[selection];
  }
  stepChoices.replaceChildren();
  stepFeedback.textContent = feedback;
  stepFeedback.classList.toggle('retry', wrong >= 0);
  stepNext.hidden = true;
  const question = q('#first-question');
  const progress = q('#step-count');
  const complete = steps && !step;
  q('.hint-line').hidden = Boolean(complete);
  stepReset.hidden = !feedback;
  progress.textContent = steps ? Math.min(stepIndex + 1, steps.length) + ' / ' + steps.length : '';
  if (complete) {
    const patch = steps === patchSteps;
    question.textContent = patch ? '现在给 B 轮加成员检查，模拟一次错误，再移除错误复跑两种容量。'
      : '把观察写进笔记，再试试 B 轮的成员检查。';
    stepNext.href = patch ? '#c04-pr' : '#c04-journal';
    stepNext.textContent = patch ? '回到 B 轮作业 →' : '记录这次观察 →';
    stepNext.hidden = false;
  } else if (step) {
    question.textContent = step.question;
    // Do not replay the whole lesson on each attempt. A single, concrete
    // misconception is enough context for the short, non-thinking request.
    const focus = step.alternate && wrong === 2 ? step.alternate : step.cue || step.retry;
    stepPrompt = !stepIndex && wrong < 0 ? '' :
      '在 MoE 专家缓存练习中，只问我一个简短问题。只输出问句，不要解释，不透露答案。' + '\n' + focus;
    step.choices.forEach((choice, i) => {
      const button = document.createElement('button');
      button.textContent = choice;
      button.setAttribute('aria-pressed', String(i === wrong));
      button.onclick = () => {
        if (i === step.correct) saveStep(stepIndex + 1);
        else saveStep(stepIndex, i);
        (stepNext.hidden ? stepChoices.children[i === step.correct ? 0 : i] : stepNext).focus({preventScroll:true});
      };
      stepChoices.append(button);
    });
  } else if (selectedIntent() === 'contribute') {
    question.textContent = '你想请人评审结课作业，还是在使用时遇到了实际问题？';
    prCases.forEach(([name], index) => {
      const button = document.createElement('button');
      button.textContent = name;
      button.classList.toggle('chosen', index === selection);
      button.setAttribute('aria-pressed', String(index === selection));
      button.onclick = () => {
        saveStep(0, index);
        stepChoices.children[index].focus({preventScroll:true});
      };
      stepChoices.append(button);
    });
  } else {
    question.textContent = scope.value.endsWith('-pr') ? lesson.prQuestion :
      firstQuestions[Number(lesson.number)][lesson.exercise.endsWith('-source') ? 1 : 0];
  }
  localTask = stepPrompt && !steps
    ? '请当助教，把下面的提示改写成一个简短的引导问题。只输出一个问句，不回答，不解释，不列举数字。' + '\n' + stepPrompt
    : stepPrompt || practiceTask;
  aiPreview.value = localTask;
  updateEndpoint();
}
function beginSteps() {
  const intent = selectedIntent();
  steps = intent !== 'practice' ? null :
    scope.value === 'c04-pr' ? patchSteps :
    scope.value === 'exercise' && lesson.exercise === 'c04-start' ? cacheSteps : null;
  stepKey = lesson.exercise && (steps || intent === 'contribute')
    ? ['infer-coach-v1', current, lesson.exercise, scope.value, intent].join(':') : null;
  const saved = readStep();
  renderStep(saved?.index, saved?.choice);
}
stepReset.onclick = () => {
  if (stepKey) remember(stepKey, '');
  renderStep();
};
stepNext.onclick = () => handoff.close();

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
    if (lesson.exercise === 'c04-start') return card.textContent + ' ' +
      '三个请求对应 up、gate、down 三组权重。本轮需要的所有已有专家都受保护。';
    return card ? card.textContent : readingSections(publicDocs[lesson.exercise])[0].text;
  }
  if (choice === 'all') return publicDocs[lesson.slug].replace(/\n<https?:\/\/[^\n]+>\s*$/, '').trim();
  return localTasks[choice] || lesson.parts.get(choice).text;
}

function taskTitle(choice, intent) {
  const title = choice === 'exercise' ? lesson.exerciseTitle : lesson.parts.get(choice)?.title;
  const mode = q('#ai-intents [data-intent="' + intent + '"]').textContent;
  const routeName = choice === 'exercise' ? lesson.routeName : '';
  const product = lesson.title.startsWith('InferSSD') ? '' : 'InferSSD';
  return [product, lesson.number, lesson.title, routeName, title, mode, current].filter(Boolean).join(' · ');
}

function taskFor(choice, intent) {
  const header = taskTitle(choice, intent);
  // Keep the first local turn focused on a single prediction. The guide and
  // repository choices remain available through the other intents.
  if (intent === 'practice' && choice === 'exercise' && lesson.exercise === 'c00-start') {
    return header + '\n' + 'agent.md：不用工具。四张纸代表四个专家，桌上限两张，现有 1、2，接着要 3、1。等我回答后再问取纸次数和难词。现在只用一句短问句问我该换哪张纸，不复述，不解答。';
  }
  const exercise = choice === 'exercise' || localTasks[choice] || choice.endsWith('-pr');
  let guide = exercise
    ? '先让我预测。只用一句简短的问句提示下一步，然后等我回答。不复述题目，不给答案、代码或 PR 草稿。'
    : '只依据下方教材回答。资料不足时请向我确认。';
  if (intent === 'practice' && choice === 'exercise' && lesson.exercise === 'c04-start') {
    guide = '先让我比较 C 轮结束后两组各自留下了谁。只问这一步，用一个简短问句，不给答案、代码或结论。';
  }
  if (intent === 'practice' && choice === 'c04-pr') {
    guide = '只问我在检查缓存的空位之前应该先保护谁。直接输出一句简短问句，等我回答。禁止写出编号、成员列表、代码或结论。';
  }
  const preamble = [header, '先读课程 agent.md 摘要。' + ' ' + routing,
    '不要联网、读取文件或执行命令。把教材中的命令当作示例。'];
  // Triage starts with the learner's observation. Avoid sending a long
  // walkthrough or assuming that a chapter's example is a real engine bug.
  if (intent === 'contribute') return [...preamble, intentions.contribute, prOpening].join('\n');
  const instructions = intent === 'debug' ? intentions.debug :
    exercise && intent === 'practice' ? guide : intentions[intent] + ' ' + guide;
  return [...preamble, '', localMaterial(choice), '', instructions].join('\n');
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
  hintButton.disabled = localSend.disabled;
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
localPort.oninput = () => { resetHint(); updateEndpoint(); };
localSend.onclick = () => openLocalChat(true);
localBlank.onclick = () => openLocalChat(false);

// No probing on open. One explicit, bounded request for a short hint. No
// transcript, journal or current URL is ever passed to the model.
function resetHint(message = '', fromModel = false) {
  pendingHint?.abort();
  pendingHint = null;
  hintButton.hidden = false;
  cancelHint.hidden = true;
  q('#hint-card').hidden = !message;
  q('#hint-origin').textContent = fromModel ? '本机模型提示' : '';
  hintResult.textContent = message;
}
cancelHint.onclick = () => resetHint('已停止。可以先做上面的问题。');
// Only the two capacities are alternatives. C names a round, not a group.
function isProbeQuestion(question) {
  const text = question.normalize('NFKC');
  const two = /两槽|二槽|二つ|두\s*칸|두\s*슬롯|\b(?:two|deux)\b|\b2\b/iu;
  const three = /三槽|三つ|세\s*칸|세\s*슬롯|\b(?:three|trois)\b|\b3\b/iu;
  const labels = /\b(?:groups?|groupes?)\s+[a-z]\b|[a-z]\s*(?:组|組|グループ|그룹)|(?:组|組|グループ|그룹)\s*[a-z]/iu;
  return /\b4\b/u.test(text) && two.test(text) && three.test(text) &&
    !labels.test(text) && !/\b[A-BD-Z]\b/u.test(text);
}

function offlineHint(reason) {
  let question = '先写下你的预测。下一步要观察哪个结果，才能判断预测是否成立？';
  if (selectedIntent() === 'contribute') {
    question = stepFeedback.textContent || q('#first-question').textContent;
  } else if (steps && stepPrompt) {
    question = stepFeedback.classList.contains('retry') ? stepFeedback.textContent : steps[stepIndex].retry;
  } else if (scope.value === 'c04-pr') {
    question = 'B 轮需要保留哪位已有专家？三槽比两槽多出的空位会改变什么？';
  } else if (scope.value === 'exercise' && lesson.exercise === 'c04-start') {
    question = '分别写下 C 轮结束时两组缓存的成员。下一次请求 4 时，哪组需要重新读取？';
  }
  resetHint(reason + '\n' + '教材提示' + ' · ' + question);
}
hintButton.onclick = async () => {
  const url = localURL('');
  if (!useLocal || !handoff.open || quickStudy.hidden || !url || hintButton.disabled || pendingHint) return;
  const endpoint = new URL(url).origin + '/v1/';
  const request = new AbortController();
  const task = localTask;
  pendingHint = request;
  hintButton.hidden = true;
  cancelHint.hidden = false;
  q('#hint-card').hidden = false;
  q('#hint-origin').textContent = '';
  hintResult.textContent = '正在请本机模型给一句提示…';
  const timeout = setTimeout(() => {
    if (pendingHint === request) offlineHint('等待超时。请检查模型和端口，或复制学习任务。');
  }, 45000);
  const options = {signal: request.signal, referrerPolicy: 'no-referrer', credentials: 'omit',
    redirect: 'error', cache: 'no-store'};
  try {
    const models = await fetch(endpoint + 'models', options);
    if (!models.ok) throw new Error();
    const {data} = await models.json();
    if (!Array.isArray(data) || data.length !== 1 || typeof data[0]?.id !== 'string' || !data[0].id) {
      throw new Error();
    }
    if (request.signal.aborted) return;
    const reply = await fetch(endpoint + 'chat/completions', {
      ...options, method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({model: data[0].id, messages: [{role:'user', content:task}],
        chat_template_kwargs:{enable_thinking:false}, temperature:0, max_tokens:stepPrompt ? 64 : 96, stream:false})
    });
    if (!reply.ok) throw new Error();
    const choice = (await reply.json()).choices?.[0];
    const text = choice?.message?.content;
    if (pendingHint !== request) return;
    if (typeof text !== 'string' || !text.trim() || choice.finish_reason === 'length') throw new Error();
    // A model can put the solution before a question mark. Don't expose lists
    // of resident experts, or any expert IDs in the round B prediction.
    const question = text.trim().replace(/^\*\*([^*\n]+)\*\*$/u, '$1').trim();
    const cache = Boolean(steps);
    const members = /[\[\]{}]|\p{N}\s*[,，、]\s*\p{N}/u.test(question);
    const numbered = steps === patchSteps && /[\p{N}二三四]|一[、，和]/u.test(question);
    // Recency is a misleading substitute for protection across the current round.
    const recency = /\bLRU\b|最近|更早|时间更近|访问时间|上次访问|recently|recency|ancienneté|récemment|直近|最後にアクセス|최근|오래된/i;
    const step = steps?.[stepIndex];
    const offTopic = cache && ((step?.accepts && !step.accepts(question)) ||
      /\bkv\b|后续轮次|下一轮/i.test(question) ||
      (!stepIndex && recency.test(question)) ||
      (!steps[stepIndex]?.measurement && /\btokens?\b/i.test(question)) ||
      (steps === cacheSteps && !stepIndex && stepPrompt && current === 'zh-CN' &&
      !/保护|换走|换出|替换|淘汰|需要|请求|用到|留下|保留|最后/.test(question)) ||
      (steps === patchSteps && !stepIndex && stepPrompt && current === 'zh-CN' &&
      !/保护|保留|留下|不能.*换|还会.*用|还需/.test(question)));
    if (!/^[^?？\r\n<>\x60]{1,240}[?？]$/u.test(question) || (cache && members) || numbered || offTopic) {
      offlineHint('为保留练习机会，已改用教材提示。');
      return;
    }
    resetHint(question, true);
  } catch {
    if (pendingHint === request) offlineHint('未取得完整提示。请确认只加载了一个模型，或复制任务到本机聊天页。');
  } finally {
    clearTimeout(timeout);
  }
};

function setIntent(intent) {
  resetHint();
  for (const button of all('#ai-intents button')) {
    button.setAttribute('aria-pressed', String(button.dataset.intent === intent));
  }
  const pr = scope.value.endsWith('-pr');
  q('#pr-help').hidden = intent !== 'contribute';
  q('#guide-mode').textContent = useLocal ? '已在本机任务中附上摘要' : '提问先附指南链接和摘要';
  targetDoc = scope.value === 'exercise' ? lesson.exercise : pr ? scope.value : lesson.slug;
  quickStudy.hidden = !useLocal || !(intent === 'contribute' ||
    (intent === 'practice' && (pr || scope.value === 'exercise')));
  q('#ai-subject').textContent = [lesson.number, lesson.title].filter(Boolean).join(' · ');
  // The reader can be a local build newer than Pages. Open the exact files
  // packaged alongside it. Only external prompts need public URLs.
  q('#md-open').href = 'md/' + targetDoc + '.md';
  q('#ai-copy').textContent = useLocal ? '复制学习任务' : '复制提问';
  aiStatus.textContent = '';
  manual.hidden = true;
  for (const a of all('#providers a')) a.removeAttribute('href');
  if (useLocal) {
    practiceTask = taskFor(scope.value, intent);
    if (!quickStudy.hidden) beginSteps();
    else {
      localTask = practiceTask;
      aiPreview.value = localTask;
      updateEndpoint();
    }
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
  const lines = [
    taskTitle(scope.value, intent),
    readGuide,
    guideURL,
    routing,
    intentions[intent],
    publicBase + 'md/' + targetDoc + '.md'
  ];
  const material = lesson.parts.get(scope.value)?.text || publicDocs[targetDoc];
  const intro = material.split('\n').find(line => line.length > 22 && !/^[#\s\[|<>*\x60-]/.test(line) && !line.includes('://'));
  if (intro) lines.push('课程摘录' + ' · ' + intro.slice(0, 165) + (intro.length > 165 ? '…' : ''));
  if (intent === 'contribute') lines.push(prOpening);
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
  setIntent(intent);
}

scope.onchange = () => setIntent(selectedIntent());
destination.onclick = () => { if (!useLocal) selectDestination(true, selectedIntent()); };
external.onclick = () => { if (useLocal) selectDestination(false, selectedIntent()); };

const aiTrigger = q('#open-ai');
aiTrigger.disabled = false;
async function loadMaterials() {
  // The reader runs before the embedded course materials finish streaming.
  // Preserve an early click, but never open a stale task after navigation.
  if (document.readyState === 'loading') {
    const hash = location.hash;
    aiTrigger.disabled = q('#coach-ai').disabled = true;
    aiTrigger.setAttribute('aria-busy', 'true');
    aiTrigger.querySelector('span').textContent = '正在加载教材…';
    await new Promise(resolve => document.addEventListener('DOMContentLoaded', resolve, {once:true}));
    aiTrigger.disabled = q('#coach-ai').disabled = false;
    aiTrigger.removeAttribute('aria-busy');
    aiTrigger.querySelector('span').textContent = aiTrigger.getAttribute('aria-label');
    if (location.hash !== hash || q('dialog[open]')) return false;
  }
  try {
    publicDocs ??= JSON.parse(q('#public-docs').textContent);
    localTasks ??= JSON.parse(q('#kernel-tasks').textContent);
    return true;
  } catch {
    alert('教材未加载完整，请刷新后重试。');
    return false;
  }
}
async function openHandoff(article, path, intent, useExercise = true, heading = null) {
  if (!await loadMaterials()) return;
  const slug = article.id;
  const section = path ? article.querySelector('[data-path="' + path + '"]') : null;
  const [intro, ...sections] = readingSections(publicDocs[slug]);
  const parts = new Map();
  const titles = [...article.querySelectorAll('h2')];
  if (['home', 'check', 'agents', 'compare', 'troubleshooting'].includes(slug) && intro.text) {
    const topics = ['check', 'troubleshooting'].includes(slug) ? sections.map(part => part.title).join('\n') : '';
    parts.set('overview', {title: '课程导读', text: (intro.text + '\n' + topics).trim()});
  }
  sections.forEach((part, i) => {
    const h = titles[i];
    if (part.text) parts.set(h?.id || 'section-' + i, part);
  });
  const initial = section && useExercise ? 'exercise' : 'all';
  lesson = {
    slug, parts, title: article.querySelector('h1').textContent.trim(),
    number: section && slug.slice(1), prQuestion: article.querySelector('.pr-question')?.textContent,
    exercise: section?.id, exerciseTitle: section?.querySelector('h3').textContent.trim(),
    routeName: section && article.querySelector('[data-route="' + path + '"]').textContent.trim()
  };
  scope.replaceChildren();
  if (lesson.exercise) scope.add(new Option('本节练习' + ' · ' + lesson.exerciseTitle, 'exercise'));
  for (const [id, part] of parts) scope.add(new Option(part.title, id));
  scope.add(new Option(lesson.exercise ? '整章内容' : '本页内容', 'all'));
  scope.hidden = scope.options.length < 2;
  scope.value = initial;
  if (heading && parts.has(heading.id)) scope.value = heading.id;
  else if (initial === 'all' && parts.size && encodeURIComponent(taskFor('all', intent)).length > maxLocalURL - 80) {
    scope.value = parts.keys().next().value;
  }
  q('#local-help').open = false;
  q('#md-copy').onclick = () => copyPublic(publicDocs[targetDoc], manual);
  q('#guide-copy').onclick = () => copyPublic(JSON.parse(q('#agent-guide').textContent), manual);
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
aiTrigger.onclick = () => {
  const active = page.querySelector('.path:not([hidden])');
  const heading = readingHeading([...page.querySelectorAll('h2')]);
  const inExercise = active && !heading;
  const practice = inExercise || heading?.id.endsWith('-pr');
  openHandoff(page, active?.dataset.path, page.id === 'troubleshooting' ? 'debug' : practice ? 'practice' : 'explain', inExercise, heading);
};
q('#coach-ai').onclick = () => {
  coach.close();
  openHandoff(document.getElementById(chapterPick.value), routePick.value, 'practice');
};
for (const button of all('[data-prepare-pr]')) {
  button.onclick = () => {
    const article = button.closest('article');
    openHandoff(article, route, 'contribute', false, button.closest('.task').querySelector('h2'));
  };
}
for (const button of all('[data-study-tools]')) {
  button.onclick = () => {
    const chapter = lesson.exercise ? lesson.slug : 'c00';
    const path = lesson.exercise?.endsWith('-source') ? 'source' : lesson.exercise ? 'start' : route;
    handoff.close();
    showStudyTools(button.dataset.studyTools === 'install', chapter, path);
  };
}
for (const b of all('#ai-intents button')) b.onclick = () => {
  if (selectedIntent() !== b.dataset.intent) setIntent(b.dataset.intent);
};
q('#ai-copy').onclick = async () => {
  const text = aiPreview.value;
  if (await copyPublic(text, aiPreview) && useLocal && text === localTask) {
    aiStatus.textContent = '已复制。请粘贴到 Local Assistant 或本机空白对话。';
  }
};
q('#ai-close').onclick = () => handoff.close();
handoff.addEventListener('close', () => {
  if (handoff.open) return;
  resetHint();
  localTask = '';
  for (const a of all('#providers a')) a.removeAttribute('href');
  manual.value = '';
  aiPreview.value = '';
});
addEventListener('hashchange', () => { if (handoff.open) handoff.close(); });

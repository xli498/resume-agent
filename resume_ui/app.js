'use strict';
const $ = id => document.getElementById(id);
const all = selector => Array.from(document.querySelectorAll(selector));
const icons = {
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17v.2',
  moon:'M21 14A9.5 9.5 0 0 1 10 3a9.5 9.5 0 1 0 11 11Z',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
  spark:'M10 3Q10 11 2 12Q10 13 10 21Q11 13 18 12Q11 11 10 3ZM19 2v6M16 5h6M19 17v4M17 19h4',
  file:'M6 2h8l5 5v13q0 2-2 2H6q-2 0-2-2V4q0-2 2-2Zm7 1v5h5M8 12h7M8 16h5',
  up:'M12 16V3M7 8l5-5 5 5M3 15v4q0 2 2 2h14q2 0 2-2v-4',
  down:'M12 3v13M7 11l5 5 5-5M3 15v4q0 2 2 2h14q2 0 2-2v-4',
  job:'M4 7h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V9q0-2 2-2ZM8 7V5q0-2 2-2h4q2 0 2 2v2M2 11q10 5 20 0M12 13v3',
  target:'M21 12a9 9 0 1 1-9-9M17 12a5 5 0 1 1-5-5M12 12l9-9m-4 1v3h3',
  arrow:'M3 12h17m-7-7 7 7-7 7',
  check:'M21 12a9 9 0 1 1-5-8M8 11l4 4 9-10',
  edit:'M14 5L4 15l-1 5 5-1L21 6l-4-4-3 3 4 4M12 21h9',
  lock:'M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2ZM7 10V7a5 5 0 1 1 10 0v3M12 14v3',
  copy:'M10 8h10v13H10zM6 16H4V3h10v2',
  close:'M5 5l14 14M5 19L19 5'
};
function paint(icon, name) {
  // Paths are constants; resume and job fields are only rendered via textContent.
  icon.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[name]+'"/></svg>';
}
all('[data-icon]').forEach(i => paint(i, i.dataset.icon));
$('theme').onclick = () => {
  const dark = document.documentElement.classList.toggle('dark');
  paint($('theme').firstElementChild, dark ? 'sun' : 'moon');
  $('theme').setAttribute('aria-label', dark ? '切换浅色模式' : '切换深色模式');
};
$('help').onclick = () => $('guide').showModal();

const screens = ['inputCard','analysisCard','resultCard'];
let report = null;
let finalText = '';
let busy = false;
let timer;
function notice(text, duration = 4500) {
  clearTimeout(timer);
  $('status').textContent = text;
  $('status').hidden = !text;
  if (duration) timer = setTimeout(() => $('status').hidden = true, duration);
}
function controls() {
  all('[data-step]').forEach((b,i) => b.disabled = busy || (i === 1 && !report) || (i === 2 && !finalText));
  all('main button, #materials input, #materials textarea, #dig textarea').forEach(b => b.disabled = busy);
  $('submitDig').hidden = !!finalText || !report?.dig_questions.length;
  $('generate').textContent = finalText ? '查看已生成的简历' : '确认事实并生成';
  all('#dig textarea').forEach(t => t.readOnly = !!finalText);
}
function showStep(step) {
  if (busy) return;
  screens.forEach((id,i) => $(id).hidden = step !== i);
  all('[data-step]').forEach((b,i) => {
    if (i === step) b.setAttribute('aria-current','step');
    else b.removeAttribute('aria-current');
  });
  controls();
  $(screens[step]).querySelector('h1').focus({preventScroll:true});
  window.scrollTo(0,0);
}
all('[data-step]').forEach(b => b.onclick = () => showStep(+b.dataset.step));
all('[data-back]').forEach(b => b.onclick = () => showStep(+b.dataset.back));

function changed() {
  report = null;
  finalText = '';
  for (const id of ['resume','jd']) {
    const count = Array.from($(id).value).length;
    $(id+'Count').textContent = count.toLocaleString('zh-CN')+' 字';
    document.querySelector('[data-clear="'+id+'"]').hidden = !count;
  }
  for (const id of ['matches','facts','ats','defense','questions','dig','result','metrics','summary']) $(id).replaceChildren();
  controls();
}
$('materials').oninput = changed;
$('sample').onclick = () => {
  if (['resume','jd','title'].some(id => $(id).value) && !confirm('用虚构示例替换现有材料？')) return;
  $('resume').value = [
    '林晓禾','联系方式','xiaohe@example.com','求职意向','数据分析实习生',
    '教育背景','南城大学｜统计学｜本科｜2023.09—2027.06',
    '项目经历','电商复购数据分析｜课程项目',
    '使用 SQL 清洗 3200 条订单记录，用 Python 分析不同渠道的复购率。',
    '负责用 Excel 制作周报，向团队汇报分析结果。','技能证书','SQL、Python、Excel'
  ].join('\n');
  $('jd').value = '数据分析实习生\n岗位职责：分析订单数据，制作周报。\n任职要求：熟悉 SQL、Python 和 Excel，具备数据分析能力。\n加分项：有 Tableau 使用经验。';
  $('title').value = '数据分析实习生';
  $('finance').checked = false;
  changed();
};
$('restart').onclick = () => {
  if (!confirm('清空页面上的材料与结果？请先下载需要保留的简历。')) return;
  $('materials').reset();
  changed();
  showStep(0);
};
all('[data-clear]').forEach(b => b.onclick = () => {
  const field = $(b.dataset.clear);
  if (confirm('清空这份材料？')) {
    field.value = '';
    changed();
    field.focus();
  }
});
async function run(message, work) {
  if (busy) return;
  busy = true;
  controls();
  notice(message, 0);
  let next;
  try {
    next = await work();
    notice('');
  } catch (error) {
    notice(error.message || '处理失败，请重试。', 7000);
  } finally {
    busy = false;
    controls();
  }
  if (typeof next === 'number') showStep(next);
  if (typeof next === 'string') notice(next);
}
function importText(id, file) {
  if (!file || busy) return;
  if (!/\.(txt|md|markdown)$/i.test(file.name) || file.size > 800000) {
    return notice('请使用 800 KB 以内的 UTF-8 文本或 Markdown 文件。');
  }
  if ($(id).value && !confirm('用文件内容替换已输入的文字？')) return;
  run('读取文件…', async () => {
    let text;
    try { text = new TextDecoder('utf-8', {fatal:true}).decode(await file.arrayBuffer()); }
    catch { throw Error('无法读取文件，请另存为 UTF-8 文本后重试。'); }
    if (!text.trim() || text.includes('\0')) throw Error('未读到有效文本，请检查文件内容。');
    $(id).value = text;
    changed();
    return '已导入 '+file.name;
  });
}
all('[data-import]').forEach(b => {
  const id = b.dataset.import;
  b.onclick = () => {
    $('upload').value = '';
    $('upload').onchange = () => importText(id,$('upload').files[0]);
    $('upload').click();
  };
  const card = b.closest('.editor');
  card.ondragover = e => {
    if (e.dataTransfer.types.includes('Files')) {
      e.preventDefault();
      card.classList.add('over');
    }
  };
  card.ondragleave = () => card.classList.remove('over');
  card.ondrop = e => {
    card.classList.remove('over');
    if (!e.dataTransfer.files.length) return;
    e.preventDefault();
    importText(id,e.dataTransfer.files[0]);
  };
});
async function post(endpoint, payload) {
  const response = await fetch('/api/'+endpoint, {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)
  });
  if (response.status === 404) throw Error('任务已过期，请返回填写材料重新分析。');
  if (!response.ok) throw Error((await response.json()).error || '操作失败，请重试。');
  return endpoint === 'pdf' ? response.blob() : response.json();
}
function add(parent, tag, text, className = '') {
  const el = document.createElement(tag);
  el.className = className;
  el.textContent = text;
  parent.append(el);
  return el;
}
function rows(id, items, empty, render) {
  const root = $(id);
  root.replaceChildren();
  if (!items.length) add(root,'p',empty);
  for (const item of items) render(root,item);
}
function panel(id) {
  all('[data-panel]').forEach(b => {
    const chosen = b.dataset.panel === id;
    b.setAttribute('aria-pressed',String(chosen));
    $(b.dataset.panel).hidden = !chosen;
  });
}
all('[data-panel]').forEach(b => b.onclick = () => panel(b.dataset.panel));
function defense(items) {
  rows('defense',items,'暂时没有需要追问的强表述。',(root,item) => {
    const box = add(root,'details','');
    add(box,'summary',item.claim_text);
    item.questions.forEach(q => {
      add(box,'strong',q.question);
      add(box,'p','追问：'+q.followups.join(' / '));
      add(box,'p','回答边界：'+q.boundary);
    });
  });
}
function review(data) {
  const a = data.analysis;
  const ledger = new Map(data.fact_ledger.map(f => [f.fact_id,f.text]));
  $('summary').textContent = ($('title').value.trim() || '定向简历') + (a.finance_mode ? ' · 金融岗位模式' : '');
  $('metrics').replaceChildren();
  const coverage = data.match_coverage;
  for (const [name,value] of [
    ['加权覆盖率',coverage.total ? coverage.weighted_coverage+'%' : '—'],
    ['ATS 评分',data.ats_score+'/100'],['原文事实',ledger.size],['待确认',a.confirmation_questions.length]
  ]) add(add($('metrics'),'div',name),'strong',value);
  rows('matches',a.requirements,'没有识别出具体要求。请补充岗位职责、技能或学历要求。',(root,r) => {
    const box = add(root,'details','');
    box.open = root.children.length === 1;
    const summary = add(box,'summary','');
    const hit = ['较强匹配','OR组已满足'].includes(r.match_level);
    add(summary,'span',r.match_level,'tag'+(hit ? '' : ' caution'));
    summary.append(r.requirement);
    add(box,'p',r.requirement_context);
    for (const id of [...r.evidence_ids,...r.semantic_evidence_ids]) {
      if (ledger.has(id)) add(box,'blockquote',id+' · '+ledger.get(id));
    }
    if (r.action) add(box,'p',r.action);
  });
  rows('facts',data.fact_ledger,'没有识别到事实。',(root,f) => {
    const row = add(root,'div','','row');
    add(row,'span',f.fact_id+' · '+f.section,'tag');
    row.append(f.text);
  });
  rows('questions',a.confirmation_questions,'当前没有待确认问题。',(root,q) => {
    const row = add(root,'div',q.question,'row');
    add(row,'p',q.reason);
  });
  rows('ats',data.ats_checks,'暂无检查项。',(root,c) => {
    const row = add(root,'div','','row');
    add(row,'span',({pass:'通过',warn:'建议',fail:'需处理'})[c.status] || c.status,'tag'+(c.status==='pass'?'':' caution'));
    row.append(c.detail);
  });
  rows('dig',data.dig_questions,'没有需要补充的经历。',(root,q) => {
    const row = add(root,'label',q.question,'row');
    const field = add(row,'textarea','');
    field.id = 'dig_'+q.question_id;
    field.placeholder = '写下真实经历，5 至 200 字';
    field.maxLength = 200;
  });
  defense(data.interview_defense);
  panel('matches');
}
$('materials').onsubmit = e => {
  e.preventDefault();
  const resume = $('resume').value.trim(), jd = $('jd').value.trim();
  if (!resume || !jd) {
    $(!resume ? 'resume' : 'jd').focus();
    return notice(!resume ? '请先填写基础简历。' : '请先填写岗位描述。');
  }
  run('正在对照岗位要求…',async () => {
    const data = await post('analyze',{resume,jd,job_title:$('title').value.trim(),finance_mode:$('finance').checked || null});
    review(data);
    report = data;
    finalText = '';
    $('result').replaceChildren();
    return 1;
  });
};
$('submitDig').onclick = () => {
  const answers = report.dig_questions.map(q => ({
    question_id:q.question_id, claim_id:q.claim_id, answer:$('dig_'+q.question_id).value.trim()
  })).filter(a => a.answer);
  if (!answers.length || answers.some(a => Array.from(a.answer).length < 5)) return notice('请至少回答一题，每条不少于 5 字。');
  run('正在更新追问…',async () => {
    const data = await post('dig',{task_id:report.task_id,answers});
    defense(data.interview_defense);
    return data.added ? '已补充 '+data.added+' 条面试材料。' : '没有新增内容，请检查回答是否重复。';
  });
};
$('generate').onclick = () => {
  if (finalText) return showStep(2);
  run('正在生成…',async () => {
    const data = await post('generate',{task_id:report.task_id});
    finalText = data.final_resume;
    $('result').replaceChildren();
    for (const line of finalText.split('\n')) {
      if (!line.trim()) continue;
      const tag = line.startsWith('# ') ? 'h2' : /^#{2,3} /.test(line) ? 'h3' : 'p';
      add($('result'),tag,line.replace(/^#{1,3} /,'').replace(/\*\*(.*?)\*\*/g,'$1').replace(/^[-*] /,'• '));
    }
    return 2;
  });
};
function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url),30000);
}
$('download').onclick = () => download(new Blob([finalText],{type:'text/markdown;charset=utf-8'}),'resume.md');
$('downloadPdf').onclick = () => run('正在排版 PDF…',async () => {
  const blob = await post('pdf',{task_id:report.task_id});
  if (blob.type !== 'application/pdf') throw Error('无法生成 PDF，请下载 Markdown。');
  download(blob,'resume.pdf');
});
$('copy').onclick = async () => {
  try { await navigator.clipboard.writeText($('result').innerText); notice('已复制正文。'); }
  catch { notice('无法访问剪贴板，请选择正文手动复制。'); }
};

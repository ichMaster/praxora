/* The run monitor's page. It shows the state its server sends over /ws and holds no logic of the run: the
   reducer on the server made every figure. Everything from the log reaches the page as text (an element's
   text, an SVG <text> or <title>, an attribute of a fixed name), never as HTML: the log is written by skills,
   hooks and a shell, so a title may hold anything. No request leaves this server. */
'use strict';

const SVG_NS = 'http://www.w3.org/2000/svg';

function build(ns, tag, attrs, kids) {
  const node = ns ? document.createElementNS(ns, tag) : document.createElement(tag);
  for (const [name, value] of Object.entries(attrs || {})) {
    if (value !== null && value !== undefined && value !== false) node.setAttribute(name, String(value));
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    node.append(kid instanceof Node ? kid : String(kid));
  }
  return node;
}
const h = (tag, attrs, ...kids) => build(null, tag, attrs, kids);
const s = (tag, attrs, ...kids) => build(SVG_NS, tag, attrs, kids);
const $ = (id) => document.getElementById(id);
/* Put `kids` in the element `id`, in place of what it held; a missing part (null) is left out. */
const fill = (id, ...kids) => $(id).replaceChildren(...kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false));

/* ── formats ────────────────────────────────────────────────────────────── */

function dur(seconds) {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return '—';
  const t = Math.max(0, Math.round(seconds));
  const hours = Math.floor(t / 3600), minutes = Math.floor((t % 3600) / 60), rest = t % 60;
  if (hours) return `${hours}h ${String(minutes).padStart(2, '0')}m`;
  if (minutes) return `${minutes}m ${String(rest).padStart(2, '0')}s`;
  return `${rest}s`;
}
function clockText(seconds) {
  const t = Math.max(0, Math.round(seconds || 0));
  const hours = Math.floor(t / 3600), minutes = Math.floor((t % 3600) / 60), rest = t % 60;
  const mmss = `${String(minutes).padStart(hours ? 2 : 1, '0')}:${String(rest).padStart(2, '0')}`;
  return hours ? `${hours}:${mmss}` : mmss;
}
function at(iso) {
  if (!iso) return '—';
  const moment = new Date(iso);
  return Number.isNaN(moment.getTime()) ? '—' : moment.toLocaleString([], {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  });
}
const minutes = (seconds) => Math.round((seconds || 0) / 60);
/* A count of tokens, short: 950, 12.3k, 4.1M, 1.2B. */
function tok(count) {
  const n = count || 0;
  for (const [size, unit] of [[1e9, 'B'], [1e6, 'M'], [1e3, 'k']]) {
    if (n >= size) return `${(n / size).toFixed(1)}${unit}`;
  }
  return String(n);
}
const whole = (count) => (count || 0).toLocaleString('en-US');
/* US dollars at the API's list price; null when the model has no price. */
function usd(value) {
  if (value === null || value === undefined) return '—';
  return value > 0 && value < 0.01 ? '<$0.01' : `$${value.toFixed(2)}`;
}
const percent = (rate) => (rate === null || rate === undefined ? '—' : `${Math.round(rate * 100)}%`);

const WORDS = {pending: 'pending', running: 'running', ok: 'done', fail: 'failed', skip: 'skipped', held: 'waiting'};
function chip(status, word) {
  const known = Object.hasOwn(WORDS, status) ? status : 'pending';
  return h('span', {class: `status s-${known}`}, h('span', {class: 'dot'}), word ?? WORDS[known]);
}

/* ── the connection ─────────────────────────────────────────────────────── */

let STATE = null;
let CHOSEN = '';
let SOCKET = null;
let BACKOFF = 500;
let PENDING = null;
let LISTED_AT = 0;
let LISTED_FOR = '';

function connect() {
  const query = CHOSEN ? `?run_id=${encodeURIComponent(CHOSEN)}` : '';
  const scheme = location.protocol === 'https:' ? 'wss' : 'ws';
  const socket = new WebSocket(`${scheme}://${location.host}/ws${query}`);
  SOCKET = socket;
  socket.onopen = () => { BACKOFF = 500; connection('running', 'live'); };
  socket.onmessage = (event) => {
    let message = null;
    try { message = JSON.parse(event.data); } catch (_) { return; }
    if (message && message.state) { STATE = message.state; schedule(); }
  };
  socket.onclose = () => {
    if (SOCKET !== socket) return;  // replaced by another choice of run
    connection('held', 'reconnecting');
    setTimeout(connect, BACKOFF);
    BACKOFF = Math.min(BACKOFF * 2, 10000);
  };
}

function connection(status, word) { $('conn').replaceWith(Object.assign(chip(status, word), {id: 'conn'})); }

/* The log arrives in bursts: render at most a few times a second. */
function schedule() {
  if (PENDING) return;
  PENDING = setTimeout(() => { PENDING = null; renderAll(); }, 150);
}

function renderAll() {
  if (!STATE) return;
  const failed = [];
  for (const render of [renderHeader, renderKpis, renderTree, renderBurndown, renderVelocity, renderTime,
                        renderFailures, renderTests, renderFindings, renderTokens]) {
    try { render(); } catch (error) {
      failed.push(`${render.name}: ${error.message}`);
      console.error(render.name, error);
    }
  }
  $('panel-errors').textContent = failed.length ? `Panels that failed to render: ${failed.join(' | ')}` : '';
  const key = `${STATE.id}|${STATE.status}`;
  if (Date.now() - LISTED_AT > 5000 || key !== LISTED_FOR) { LISTED_FOR = key; refreshRuns(); }
}

/* ── the runs: the picker and the history ───────────────────────────────── */

async function getJSON(path) {
  const response = await fetch(path, {cache: 'no-store'});
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
  return response.json();
}

async function refreshRuns() {
  LISTED_AT = Date.now();
  try {
    const [runs, history] = await Promise.all([getJSON('/api/runs'), getJSON('/api/history')]);
    renderPicker(runs);
    renderHistory(history);
  } catch (error) {
    $('history').replaceChildren(h('p', {class: 'empty'}, `The runs could not be read: ${error.message}`));
  }
}

function renderPicker(listing) {
  const pick = $('run-pick');
  const options = [h('option', {value: ''}, listing.current ? `Follow the active run (${listing.current})`
                                                            : 'Follow the active run')];
  for (const run of listing.runs) {
    options.push(h('option', {value: run.id}, `${run.id} · ${WORDS[run.status] ?? run.status}`));
  }
  pick.replaceChildren(...options);
  pick.value = listing.runs.some((run) => run.id === CHOSEN) ? CHOSEN : '';
}

function choose(runId) {
  if (runId === CHOSEN) return;
  CHOSEN = runId;
  $('run-pick').value = runId;
  const old = SOCKET;
  SOCKET = null;
  if (old) old.close();
  connect();
}

function renderHistory(history) {
  if (!history.runs.length) {
    $('history').replaceChildren(h('p', {class: 'empty'}, 'No run in the runs folder yet.'));
    return;
  }
  const head = ['Run', 'Command', 'Status', 'Started', 'Elapsed', 'Issues done', 'First pass', 'Sent back',
                'Tests passed', 'Findings open', ''];
  const rows = history.runs.map((run) => h('tr', {},
    h('td', {class: 'text'}, run.id), h('td', {class: 'text'}, run.command ?? '—'),
    h('td', {class: 'text'}, chip(run.status)), h('td', {class: 'text'}, at(run.started)),
    h('td', {}, dur(run.elapsed_s)), h('td', {}, `${run.issues_done} of ${run.issues_planned}`),
    h('td', {}, percent(run.first_pass_rate)), h('td', {}, run.sent_back), h('td', {}, run.tests_passed),
    h('td', {}, `${run.findings_open} of ${run.findings}`),
    h('td', {}, button(run.id))));
  const table = h('table', {}, h('thead', {}, h('tr', {}, head.map((name, i) => h('th', {class: i < 4 ? 'text' : null}, name)))),
                  h('tbody', {}, rows));
  const note = history.single_run ? h('p', {class: 'note'}, 'One run so far: the comparison starts with the second.') : null;
  fill('history', table, note);
}

function button(runId) {
  const show = h('button', {class: 'btn tv', type: 'button'}, 'Show');
  show.addEventListener('click', () => choose(runId));
  return show;
}

/* ── the run now ────────────────────────────────────────────────────────── */

function runStatus() {
  if (STATE.status === 'running' && STATE.header.held) return 'held';
  return STATE.status || 'pending';
}

function renderHeader() {
  const state = STATE;
  $('run-sub').textContent = state.id
    ? [state.command, state.id, state.git && state.git.branch].filter(Boolean).join(' · ')
    : 'no run in the runs folder yet';
  $('elapsed').textContent = clockText(state.elapsed_s);
  /* The clock counts only the agent's working time: the time waiting for the owner and the time between
     sessions are shown apart, not counted. */
  const waited = ((state.panels || {}).time || {}).held_s || 0;
  const apart = [waited ? `${dur(waited)} waiting for you` : null,
                 state.idle_s ? `${dur(state.idle_s)} between sessions` : null].filter(Boolean);
  $('idle').textContent = apart.length ? `${apart.join(', ')}, not counted` : '';

  const held = state.header.held, running = state.header.running || [];
  let now;
  if (!state.id) now = ['nothing to show'];
  else if (held) now = [held.path.join(' › '), ' ', chip('held'), held.reason ? h('div', {class: 'small'}, held.reason) : null];
  else if (running.length) now = [running.join(' › '), ' ', chip('running')];
  else if (state.status === 'running') now = ['between steps ', chip('running')];
  else now = ['the run has ended ', chip(state.status), state.reason ? h('div', {class: 'small'}, state.reason) : null];
  fill('now', now);

  const eta = state.header.eta;
  if (state.id && state.status !== 'running') {
    $('eta').textContent = 'ended';
    $('eta-note').textContent = state.ended ? `at ${at(state.ended)}` : '';
  } else if (!eta) {
    $('eta').textContent = '—';
    $('eta-note').textContent = state.id ? 'no estimate yet: the run has not sent one' : '';
  } else {
    $('eta').textContent = `~${minutes(eta.low_s)}–${minutes(eta.high_s)} min`;
    $('eta-note').textContent = `a range, from ${state.kpi.issues_done} issues done of ${state.kpi.issues_planned} known`
      + (eta.reviews_s ? `; the reviews still to come ~${minutes(eta.reviews_s)} min of it` : '');
  }

  const health = [];
  if (state.resumes) health.push(h('div', {}, `Resumes ${state.resumes}.`));
  if (state.torn) health.push(h('div', {class: 'warn'}, 'The last line is still being written.'));
  if (state.set_aside) {
    health.push(h('details', {},
      h('summary', {class: 'warn'}, `${state.set_aside} line${state.set_aside === 1 ? '' : 's'} set aside`),
      h('ol', {}, state.quarantine.map((entry) => h('li', {}, `line ${entry.line}: ${entry.reason}`)))));
  }
  if (state.id && !health.length) health.push(h('div', {}, `${state.seq} lines read, none set aside.`));
  fill('health', health);
}

function renderKpis() {
  const kpi = STATE.kpi, velocity = STATE.panels.velocity, findings = STATE.panels.findings;
  const open = findings.filter((finding) => ['open', 'deferred', 'held'].includes(finding.outcome)).length;
  const tiles = [
    ['Phases done', kpi.phases_done, `of ${kpi.phases_planned} planned`],
    ['Issues done', kpi.issues_done, `of ${kpi.issues_planned} known`],
    ['Sent back', kpi.sent_back, 'issues run again after a conflict or a red gate'],
    ['Tests passed', kpi.tests_passed, `${kpi.tests_failed} failed at the last gate run; ${kpi.red_runs} red gate runs, `
     + `${kpi.red_test_commands} red test commands`],
    ['Time per issue', dur(velocity.mean_issue_s),
     velocity.issues_per_hour ? `${velocity.issues_per_hour} issues an hour` : 'no issue done yet'],
    ['Findings open', open, `of ${findings.length} raised in review`],
    ['Tokens', tok(kpi.tokens), `${usd(kpi.tokens_cost_usd)} at API prices`],
  ];
  $('kpis').replaceChildren(...tiles.map(([label, value, note]) => h('div', {class: 'kpi'},
    h('div', {class: 'lbl'}, label), h('div', {class: 'val'}, value), h('div', {class: 'delta'}, note))));
}

const KINDS = {version: 'version', phase: 'phase', step: 'step', wave: 'wave', issue: 'issue', harden: 'harden',
               finding: 'finding'};
const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;

/* A review's progress in the tree: a bar of its findings fixed, deferred and held, and its figures. */
function reviewBits(review) {
  const total = review.findings, width = 72;
  const bar = s('svg', {class: 'tprog', viewBox: `0 0 ${width} 8`, width, height: 8, role: 'img'},
    s('rect', {class: 'f0', x: 0, y: 0, width, height: 8, rx: 2}));
  let x = 0;
  for (const [key, cls] of [['fixed', 'f3'], ['deferred', 'f4'], ['held', 'f2']]) {
    const part = total ? (review[key] / total) * width : 0;
    if (part) bar.append(s('rect', {class: cls, x, y: 0, width: part, height: 8, rx: 2}));
    x += part;
  }
  bar.append(s('title', {}, `${review.fixed} fixed, ${review.deferred} deferred, ${review.held} held, `
                             + `${review.open} open, of ${plural(total, 'finding')}`));
  const bits = [bar, h('span', {class: 'tag'}, total ? `${review.fixed + review.deferred}/${total} settled` : 'no findings')];
  if (total) {
    bits.push(h('span', {class: 'tag'}, `${review.fixed} fixed · ${review.deferred} deferred`
                                       + (review.held ? ` · ${review.held} held` : '') + (review.open ? ` · ${review.open} open` : '')));
    bits.push(h('span', {class: 'tag'}, ['high', 'medium', 'low'].filter((k) => review[k])
      .map((k) => `${review[k]} ${k.toUpperCase()}`).join(' · ')));
  }
  if (review.runs) bits.push(h('span', {class: review.red_runs ? 'tag red' : 'tag'}, `${plural(review.runs, 'gate run')}, ${review.red_runs} red`));
  if (review.test_commands) {
    bits.push(h('span', {class: review.red_test_commands ? 'tag red' : 'tag'},
                `${plural(review.test_commands, 'test command')}, ${review.red_test_commands} red`));
  }
  return bits;
}

function renderTree() {
  if (!STATE.tree.length) {
    $('tree').replaceChildren(h('p', {class: 'empty'}, STATE.id ? 'Nothing has started yet.' : 'No run yet.'));
    return;
  }
  const here = (STATE.header.held ? STATE.header.held.path : STATE.header.running || []).join('\u0000');
  const rows = [];
  const visit = (node, depth, trail) => {
    const label = node.kind === 'wave' ? `wave ${node.id}` : node.id;
    const path = [...trail, label];
    const level = `d${Math.min(depth, 5)}`;
    const bits = [chip(node.status), h('span', {class: 'kind'}, KINDS[node.kind] ?? node.kind),
                  h('span', {class: 'tname'}, label)];
    const issue = node.kind === 'issue' ? node.issue : null;
    const finding = node.kind === 'finding' ? node.finding : null;
    const title = (issue && issue.title) || (finding && finding.title) || '';
    if (node.review) bits.push(...reviewBits(node.review));
    bits.push(h('span', {class: title ? 'ttitle' : 'fill'}, title));
    if (issue) {
      const facts = [issue.size, issue.area, issue.fork ? `fork ${issue.fork}` : null,
                     issue.attempts > 1 ? `${issue.attempts} attempts` : null, issue.sha ? `merged ${issue.sha}` : null];
      for (const fact of facts.filter(Boolean)) bits.push(h('span', {class: 'tag'}, fact));
    }
    if (finding) {
      if (finding.severity) bits.push(h('span', {class: 'tag'}, finding.severity));
      if (finding.sha) bits.push(h('span', {class: 'tag'}, `fixed ${finding.sha}`));
      if (finding.runs) {
        bits.push(h('span', {class: finding.red_runs ? 'tag red' : 'tag'}, `${plural(finding.runs, 'gate run')}, ${finding.red_runs} red`));
      }
    }
    bits.push(h('span', {class: 'tdur'}, node.status === 'pending' ? '—' : dur(node.elapsed_s)));
    rows.push(h('div', {class: `tnode ${level}${path.join('\u0000') === here ? ' now' : ''}`}, bits));
    if (node.reason) rows.push(h('div', {class: `treason ${level}`}, node.reason));
    for (const child of node.children) visit(child, depth + 1, path);
  };
  for (const root of STATE.tree) visit(root, 0, []);
  $('tree').replaceChildren(...rows);
}

/* ── the charts: each an SVG of fixed-name elements, and a Table view ────── */

const W = 560, H = 210, L = 46, R = 14, T = 12, B = 40;

function nice(value, floor) {
  const top = Math.max(value || 0, floor || 1);
  const power = 10 ** Math.floor(Math.log10(top)), ratio = top / power;
  return (ratio <= 1 ? 1 : ratio <= 2 ? 2 : ratio <= 2.5 ? 2.5 : ratio <= 5 ? 5 : 10) * power;
}
/* The steps of an axis up to a `nice` maximum, so that each tick is a round value. */
function steps(max) {
  const ratio = max / 10 ** Math.floor(Math.log10(max));
  return Math.abs(ratio - 2) < 1e-9 ? 4 : 5;
}
/* A count axis steps by whole numbers. */
const countSteps = (max) => (max <= 5 ? max : steps(max));
/* A duration axis: its maximum, round in seconds, minutes or hours, and the label of a tick on it. */
function durationAxis(seconds) {
  const top = Math.max(seconds || 0, 60);
  const unit = top < 120 ? 1 : top < 7200 ? 60 : 3600;
  const max = nice(top / unit) * unit;
  const label = (value) => (unit === 1 ? `${Math.round(value)}s` : unit === 60 ? `${Math.round(value / 60)}m`
                                                                             : `${+(value / 3600).toFixed(1)}h`);
  return {max, label, steps: steps(max / unit)};
}

function frame(height, max, format, steps = 3) {
  const svg = s('svg', {viewBox: `0 0 ${W} ${height}`, role: 'img'});
  const y = (value) => T + (1 - value / max) * (height - T - B);
  for (let i = 0; i <= steps; i += 1) {
    const value = (max * i) / steps;
    svg.append(s('line', {class: 'gridline', x1: L, x2: W - R, y1: y(value), y2: y(value)}),
               s('text', {class: 'ax', x: L - 6, y: y(value) + 3.5, 'text-anchor': 'end'}, format(value)));
  }
  svg.append(s('line', {class: 'axisline', x1: L, x2: W - R, y1: y(0), y2: y(0)}));
  return {svg, y};
}

function xLabel(text, cx, slot) {
  const fits = String(text).length * 6.2 + 6 <= slot;
  return fits ? s('text', {class: 'ax', x: cx, y: H - B + 14, 'text-anchor': 'middle'}, text)
    : s('text', {class: 'ax', x: cx, y: H - B + 12, 'text-anchor': 'end', transform: `rotate(-35 ${cx} ${H - B + 12})`}, text);
}

function legend(id, entries) {
  $(id).replaceChildren(...entries.map(([cls, label]) => h('span', {}, h('i', {class: `key ${cls}`}), label)));
}

/* `text`: the columns of words, aligned left; the others hold figures. */
function table(id, head, rows, text = [0]) {
  const cls = (i) => (text.includes(i) ? 'text' : null);
  $(id).replaceChildren(h('table', {},
    h('thead', {}, h('tr', {}, head.map((name, i) => h('th', {class: cls(i)}, name)))),
    h('tbody', {}, rows.map((row) => h('tr', {}, row.map((cell, i) => h('td', {class: cls(i)}, cell)))))));
}

function empty(id, text) { $(`c-${id}`).replaceChildren(h('p', {class: 'empty'}, text)); }

function renderBurndown() {
  const points = STATE.panels.burndown;
  legend('l-burndown', [['f1', 'Issues left (the middle of the range)'], ['band', 'Range while a phase is not decomposed'],
                        ['f3', 'Issues done']]);
  table('t-burndown', ['Elapsed', 'Done', 'Left', 'Phases not decomposed'],
        points.map((p) => [dur(p.t_s), p.done, p.remaining_low === p.remaining_high ? `${p.remaining_low}`
                                                                     : `${p.remaining_low}–${p.remaining_high}`,
                           p.undecomposed]));
  if (!points.length) { empty('burndown', 'No work counted yet.'); return; }
  const timeAxis = durationAxis(Math.max(...points.map((p) => p.t_s)));
  const maxX = timeAxis.max;
  const maxY = nice(Math.max(...points.map((p) => Math.max(p.remaining_high, p.done))) * 1.1, 4);
  const {svg, y} = frame(H, maxY, (v) => String(Math.round(v)), countSteps(maxY));
  const x = (t) => L + (t / maxX) * (W - L - R);
  const upper = points.map((p) => `${x(p.t_s).toFixed(1)},${y(p.remaining_high).toFixed(1)}`);
  const lower = points.slice().reverse().map((p) => `${x(p.t_s).toFixed(1)},${y(p.remaining_low).toFixed(1)}`);
  svg.append(s('path', {class: 'band', d: `M${upper.join(' L')} L${lower.join(' L')} Z`}));
  const line = (value, cls) => s('path', {class: `line ${cls}`, d: `M${points.map((p) => `${x(p.t_s).toFixed(1)},${y(value(p)).toFixed(1)}`).join(' L')}`});
  svg.append(line((p) => (p.remaining_low + p.remaining_high) / 2, 'k1'), line((p) => p.done, 'k3'));
  for (let i = 0; i <= timeAxis.steps; i += 1) {
    const t = (maxX * i) / timeAxis.steps;
    svg.append(s('text', {class: 'ax', x: x(t), y: H - B + 16, 'text-anchor': 'middle'}, timeAxis.label(t)));
  }
  const last = points[points.length - 1];
  svg.append(s('circle', {class: 'f1', cx: x(last.t_s), cy: y((last.remaining_low + last.remaining_high) / 2), r: 4}),
             s('text', {class: 'dlabel', x: Math.min(x(last.t_s) + 8, W - R - 30), y: y((last.remaining_low + last.remaining_high) / 2) - 8},
               last.remaining_low === last.remaining_high ? `${last.remaining_low} left` : `${last.remaining_low}–${last.remaining_high} left`));
  $('c-burndown').replaceChildren(svg);
}

function renderVelocity() {
  const velocity = STATE.panels.velocity, issues = velocity.issues;
  table('t-velocity', ['Issue', 'Phase', 'Wave', 'Time', 'Attempts', 'Done at'],
        issues.map((i) => [i.issue, i.phase ?? '—', i.wave ?? '—', dur(i.duration_s), i.attempts, at(i.ended)]),
        [0, 1, 5]);
  if (!issues.length) { empty('velocity', 'No issue done yet.'); return; }
  const axis = durationAxis(Math.max(...issues.map((i) => i.duration_s)) * 1.1);
  const maxY = axis.max;
  const {svg, y} = frame(H, maxY, axis.label, axis.steps);
  const slot = (W - L - R) / issues.length, width = Math.max(3, Math.min(26, slot - 8));
  issues.forEach((issue, index) => {
    const cx = L + (index + 0.5) * slot;
    svg.append(s('rect', {class: `mark ${issue.attempts > 1 ? 'f2' : 'f1'}`, x: cx - width / 2, y: y(issue.duration_s),
                          width, height: Math.max(0, y(0) - y(issue.duration_s)), rx: 3},
                 s('title', {}, `${issue.issue}: ${dur(issue.duration_s)}, ${issue.attempts} attempt${issue.attempts === 1 ? '' : 's'}`)),
               xLabel(issue.issue, cx, slot));
  });
  if (velocity.mean_issue_s) {
    svg.append(s('line', {class: 'mean', x1: L, x2: W - R, y1: y(velocity.mean_issue_s), y2: y(velocity.mean_issue_s)}),
               s('text', {class: 'dlabel', x: W - R, y: y(velocity.mean_issue_s) - 5, 'text-anchor': 'end'}, `mean ${dur(velocity.mean_issue_s)}`));
  }
  legend('l-velocity', [['f1', 'First attempt'], ['f2', 'More than one attempt']]);
  $('c-velocity').replaceChildren(svg);
}

const reviewName = (review) => [review.phase, review.step === 'review-version' ? 'version review'
  : review.step === 'review-and-fix-issues' ? 'review' : review.step].filter(Boolean).join(' ');

function renderTime() {
  const time = STATE.panels.time, rows = time.steps, reviews = time.reviews || [];
  legend('l-time', [['f1', 'Working'], ['f4', 'Waiting for the owner'],
                    ...(reviews.length ? [['f5', 'Reviewing'], ['f3', 'Fixing a finding'], ['f0', 'The rest of a review']] : [])]);
  const reviewRows = [];
  for (const review of reviews) {
    const name = reviewName(review);
    reviewRows.push([`${name}: reviewing`, dur(review.reviewing_s), '—', dur(review.reviewing_s)]);
    for (const fix of review.fixes) {
      const runs = fix.runs ? `, ${plural(fix.runs, 'gate run')}, ${fix.red_runs} red` : '';
      reviewRows.push([`${name}: fixing ${fix.finding} (${fix.severity ?? '—'})${runs}`, dur(fix.fix_s), '—', dur(fix.fix_s)]);
    }
    reviewRows.push([`${name}: the rest (records, the document)`, dur(review.other_s), '—', dur(review.other_s)]);
  }
  table('t-time', ['Step', 'Working', 'Waiting', 'Total'],
        [...rows.map((step) => [step.step, dur(step.active_s), dur(step.held_s), dur(step.active_s + step.held_s)]),
         ...reviewRows,
         ['the run', dur(time.active_s), dur(time.held_s), `${dur(time.active_s + time.held_s)} (idle ${dur(time.idle_s)})`]]);
  if (!rows.length) { empty('time', 'No step has started yet.'); return; }
  const pitch = 24, bar = 15, left = 150, stepsHeight = T + 24 + rows.length * pitch;
  const reviewsTop = stepsHeight + 14, reviewsHeight = reviews.length ? 38 + reviews.length * pitch : 0;
  const svg = s('svg', {viewBox: `0 0 ${W} ${stepsHeight + reviewsHeight}`, role: 'img'});
  const axis = durationAxis(Math.max(...rows.map((step) => step.active_s + step.held_s)));
  const max = axis.max;
  const sx = (value) => (value / max) * (W - left - R - 50);
  for (let i = 0; i <= axis.steps; i += 1) {
    const value = (max * i) / axis.steps;
    svg.append(s('line', {class: 'gridline', x1: left + sx(value), x2: left + sx(value), y1: T, y2: stepsHeight - 22}),
               s('text', {class: 'ax', x: left + sx(value), y: stepsHeight - 8, 'text-anchor': 'middle'}, axis.label(value)));
  }
  rows.forEach((step, index) => {
    const top = T + index * pitch + (pitch - bar) / 2;
    svg.append(s('text', {class: 'axl', x: left - 8, y: top + bar / 2 + 4, 'text-anchor': 'end'}, step.step));
    let cx = left;
    for (const [value, cls, word] of [[step.active_s, 'f1', 'working'], [step.held_s, 'f4', 'waiting']]) {
      if (!value) continue;
      svg.append(s('rect', {class: `mark ${cls}`, x: cx, y: top, width: Math.max(1, sx(value) - 1), height: bar, rx: 3},
                   s('title', {}, `${step.step}: ${dur(value)} ${word}`)));
      cx += sx(value);
    }
    svg.append(s('text', {class: 'dlabel', x: cx + 6, y: top + bar / 2 + 4}, dur(step.active_s + step.held_s)));
  });
  if (reviews.length) reviewChart(svg, reviews, reviewsTop);
  $('c-time').replaceChildren(svg);
}

/* Each review's working time, under the steps in the same chart: reviewing, then each fix in its order, then
   the rest. */
function reviewChart(svg, reviews, y0) {
  const pitch = 24, bar = 15, left = 150, top0 = y0 + 14, bottom = top0 + reviews.length * pitch + 24;
  const axis = durationAxis(Math.max(...reviews.map((review) => review.active_s)));
  const sx = (value) => (value / axis.max) * (W - left - R - 120);
  svg.append(s('text', {class: 'axl', x: 0, y: y0 + 2}, 'Each review'));
  for (let i = 0; i <= axis.steps; i += 1) {
    const value = (axis.max * i) / axis.steps;
    svg.append(s('line', {class: 'gridline', x1: left + sx(value), x2: left + sx(value), y1: top0, y2: bottom - 22}),
               s('text', {class: 'ax', x: left + sx(value), y: bottom - 8, 'text-anchor': 'middle'}, axis.label(value)));
  }
  reviews.forEach((review, index) => {
    const top = top0 + index * pitch + (pitch - bar) / 2, name = reviewName(review);
    svg.append(s('text', {class: 'axl', x: left - 8, y: top + bar / 2 + 4, 'text-anchor': 'end'}, name));
    const parts = [[review.reviewing_s, 'f5', 'reviewing'],
                   ...review.fixes.map((fix) => [fix.fix_s, 'f3', `fixing ${fix.finding} (${fix.severity ?? '—'})`
                     + (fix.runs ? `, ${plural(fix.runs, 'gate run')}, ${fix.red_runs} red` : '')]),
                   [review.other_s, 'f0', 'the rest: the records and the document']];
    let cx = left;
    for (const [value, cls, word] of parts) {
      if (!value) continue;
      svg.append(s('rect', {class: `mark ${cls}`, x: cx, y: top, width: Math.max(1, sx(value) - 1), height: bar, rx: 3},
                   s('title', {}, `${name}: ${dur(value)} ${word}`)));
      cx += sx(value);
    }
    svg.append(s('text', {class: 'dlabel', x: cx + 6, y: top + bar / 2 + 4},
                 `${dur(review.active_s)} · ${review.fixes.length}/${plural(review.findings, 'finding')} fixed`));
  });
}

const FAILURES = [['sent_back', 'Sent back', 'f2'], ['red_gates', 'Red gates', 'f5'], ['failed', 'Failed', 'f2'],
                  ['blocked', 'Blocked', 'f4'], ['questions', 'Questions', 'f1']];

function renderFailures() {
  const failures = STATE.panels.failures;
  legend('l-failures', FAILURES.filter(([, , cls], i, all) => all.findIndex((f) => f[2] === cls) === i)
    .map(([, , cls]) => [cls, {f2: 'Sent back or failed', f5: 'A red gate', f4: 'Blocked', f1: 'A question for the owner'}[cls]]));
  const rows = [];
  for (const [key, label] of FAILURES) {
    for (const entry of failures[key]) {
      const what = entry.issue ?? [entry.phase, entry.step].filter(Boolean).join(' · ');
      const why = entry.reason ?? entry.question ?? (entry.blocked_by ? `blocked by ${entry.blocked_by}` : '');
      rows.push([label, what || '—', entry.gate ?? (entry.attempt ? `attempt ${entry.attempt}` : '—'), at(entry.ts), why || '—']);
    }
  }
  table('t-failures', ['Kind', 'Where', 'Gate or attempt', 'At', 'Why'], rows, [0, 1, 2, 3, 4]);
  if (!rows.length) { empty('failures', 'Nothing failed: every issue went through on its first try.'); return; }
  const counts = FAILURES.map(([key, label, cls]) => ({label, cls, count: failures[key].length}));
  const max = nice(Math.max(...counts.map((c) => c.count)), 2);
  const {svg, y} = frame(H, max, (v) => String(Math.round(v)), countSteps(max));
  const slot = (W - L - R) / counts.length, width = Math.min(48, slot - 18);
  counts.forEach((c, index) => {
    const cx = L + (index + 0.5) * slot;
    if (c.count) {
      svg.append(s('rect', {class: `mark ${c.cls}`, x: cx - width / 2, y: y(c.count), width, height: y(0) - y(c.count), rx: 3},
                   s('title', {}, `${c.label}: ${c.count}`)),
                 s('text', {class: 'dlabel', x: cx, y: y(c.count) - 5, 'text-anchor': 'middle'}, c.count));
    }
    svg.append(xLabel(c.label, cx, slot));
  });
  $('c-failures').replaceChildren(svg);
}

const RUNS = [['ok_runs', 'Green gate runs', 'f3'], ['red_runs', 'Red gate runs', 'f2'],
              ['ok_commands', 'Green test commands', 'f1'], ['red_test_commands', 'Red test commands', 'f5']];

function renderTests() {
  const phases = STATE.panels.tests.map((p) => ({...p, ok_runs: p.runs - p.red_runs, ok_commands: p.test_commands - p.red_test_commands}));
  legend('l-tests', RUNS.map(([, label, cls]) => [cls, label]));
  table('t-tests', ['Phase', 'Gate runs', 'Red', 'In review', 'Red in review', 'Passed', 'Failed', 'Suite time',
                    'Lint errors', 'Test commands', 'Red commands'],
        phases.map((p) => [p.phase, p.runs, p.red_runs, p.review_runs, p.review_red_runs, p.passed, p.failed,
                           dur(p.duration_s), p.ruff_errors ?? '—', p.test_commands, p.red_test_commands]));
  if (!phases.length) { empty('tests', 'No gate has run yet.'); return; }
  const max = nice(Math.max(...phases.flatMap((p) => RUNS.map(([key]) => p[key]))) * 1.1, 5);
  const {svg, y} = frame(H, max, (v) => String(Math.round(v)), countSteps(max));
  const slot = (W - L - R) / phases.length, width = Math.max(4, Math.min(22, slot / 4 - 6));
  phases.forEach((phase, index) => {
    const cx = L + (index + 0.5) * slot;
    RUNS.forEach(([key, label, cls], i) => {
      const x = cx + (i - 2) * (width + 2), value = phase[key];
      svg.append(s('rect', {class: `mark ${cls}`, x, y: y(value), width, height: Math.max(0, y(0) - y(value)), rx: 3},
                   s('title', {}, `${phase.phase}: ${value} ${label.toLowerCase()}`)),
                 s('text', {class: 'dlabel', x: x + width / 2, y: y(value) - 5, 'text-anchor': 'middle'}, value));
    });
    svg.append(xLabel(phase.phase, cx, slot));
  });
  $('c-tests').replaceChildren(svg);
}

const SEVERITIES = ['HIGH', 'MEDIUM', 'LOW'];
const OUTCOMES = [['fixed', 'Fixed now', 'f3'], ['hardened', 'Hardened later', 'f1'], ['deferred', 'Deferred', 'f4'],
                  ['held', 'Held', 'f2'], ['open', 'Not classified yet', 'f0']];

function renderFindings() {
  const findings = STATE.panels.findings;
  legend('l-findings', OUTCOMES.map(([, label, cls]) => [cls, label]));
  table('t-findings', ['Finding', 'Phase', 'Review', 'Severity', 'Disposition', 'Outcome', 'Where', 'Gate runs',
                       'Fix time', 'Title'],
        findings.map((f) => [f.id, f.phase ?? '—', f.step ?? '—', f.severity ?? '—', f.disposition ?? '—', f.outcome ?? '—',
                             f.sha ? `commit ${f.sha}` : f.home ? `→ ${f.home}` : f.reason ?? '—',
                             f.runs ? `${f.runs}, ${f.red_runs} red` : '—', f.fix_s === null || f.fix_s === undefined ? '—' : dur(f.fix_s),
                             f.title ?? '—']),
        [0, 1, 2, 3, 4, 5, 6, 9]);
  if (!findings.length) { empty('findings', 'No review has raised a finding yet.'); return; }
  const rows = SEVERITIES.filter((sev) => findings.some((f) => f.severity === sev));
  const other = findings.filter((f) => !SEVERITIES.includes(f.severity));
  if (other.length) rows.push('other');
  const pitch = 26, bar = 16, left = 80, height = T + 24 + rows.length * pitch;
  const count = (sev, outcome) => findings.filter((f) => (sev === 'other' ? !SEVERITIES.includes(f.severity) : f.severity === sev)
                                                    && (f.outcome ?? 'open') === outcome).length;
  const max = nice(Math.max(...rows.map((sev) => OUTCOMES.reduce((sum, [o]) => sum + count(sev, o), 0))), 2);
  const sx = (value) => (value / max) * (W - left - R - 40);
  const svg = s('svg', {viewBox: `0 0 ${W} ${height}`, role: 'img'});
  for (let i = 0; i <= countSteps(max); i += 1) {
    const value = (max * i) / countSteps(max);
    svg.append(s('line', {class: 'gridline', x1: left + sx(value), x2: left + sx(value), y1: T, y2: height - 22}),
               s('text', {class: 'ax', x: left + sx(value), y: height - 8, 'text-anchor': 'middle'}, Math.round(value)));
  }
  rows.forEach((sev, index) => {
    const top = T + index * pitch + (pitch - bar) / 2;
    svg.append(s('text', {class: 'axl', x: left - 8, y: top + bar / 2 + 4, 'text-anchor': 'end'}, sev));
    let cx = left, total = 0;
    for (const [outcome, label, cls] of OUTCOMES) {
      const value = count(sev, outcome);
      if (!value) continue;
      svg.append(s('rect', {class: `mark ${cls}`, x: cx, y: top, width: Math.max(1, sx(value) - 2), height: bar, rx: 3},
                   s('title', {}, `${sev}: ${value} ${label.toLowerCase()}`)));
      cx += sx(value);
      total += value;
    }
    svg.append(s('text', {class: 'dlabel', x: cx + 6, y: top + bar / 2 + 4}, total));
  });
  $('c-findings').replaceChildren(svg);
}

/* ── wiring ─────────────────────────────────────────────────────────────── */

for (const toggle of document.querySelectorAll('.tv[aria-controls]')) {
  toggle.addEventListener('click', () => {
    const view = $(toggle.getAttribute('aria-controls'));
    const on = toggle.getAttribute('aria-pressed') === 'true';
    toggle.setAttribute('aria-pressed', String(!on));
    view.hidden = on;  // the chart stays: the table is its twin, not its replacement
  });
}
$('run-pick').addEventListener('change', (event) => choose(event.target.value));
connect();
refreshRuns();

/* ── where the tokens went, and the calculator ──────────────────────────── */

const TOKEN_PARTS = [['output', 'f1', 'output'], ['input', 'f3', 'input'], ['cache_write', 'f5', 'cache write'],
                     ['cache_read', 'f0', 'cache read']];
const TOKEN_KINDS = {input: 'Input', output: 'Output', cache_read: 'Cache read',
                     cache_write_5m: 'Cache write, kept 5 min', cache_write_1h: 'Cache write, kept 1 h'};

function renderTokens() {
  const spent = STATE.panels.tokens;
  const counts = (count) => [whole(count.input), whole(count.output), whole(count.cache_read),
                             whole(count.cache_write), whole(count.total), count.messages, usd(count.cost_usd)];
  const parts = spent.reviews.flatMap((review) => {
    const name = reviewName(review);
    return [{label: `${name}: reviewing`, count: review.reviewing},
            ...review.fixes.map((fix) => ({label: `${name}: fixing ${fix.finding} (${fix.severity ?? '—'})`,
                                           count: fix})),
            {label: `${name}: the rest (records, the document)`, count: review.other}];
  });
  const steps = [...spent.steps.map((step) => ({label: step.step, count: step})),
                 {label: 'outside a step', count: spent.outside}, {label: 'other sessions', count: spent.other_sessions}];
  const issues = spent.issues.map((issue) => ({label: `${issue.issue} (fork ${issue.fork})`, count: issue}));
  table('t-tokens', ['Where', 'Input', 'Output', 'Cache read', 'Cache write', 'Total', 'Messages', 'Cost at API prices'],
        [...[...steps, ...parts, ...issues].map((row) => [row.label, ...counts(row.count)]),
         ...spent.models.map((model) => [`model ${model.model}`, ...counts(model)]),
         ['the run', ...counts(spent.total)]]);
  renderCalculator(spent);
  legend('l-tokens', TOKEN_PARTS.map(([, cls, word]) => [cls, word]));
  if (!spent.total.messages) {
    empty('tokens', 'No tokens read: no Claude Code transcript of the run\'s sessions was found.');
    return;
  }
  const shown = (rows) => rows.filter((row) => row.count.messages);
  const sections = [
    ['By step', shown(steps)],
    ...spent.reviews.map((review) => [`${reviewName(review)}: reviewing, each fix, the rest`, shown([
      {label: 'reviewing', count: review.reviewing},
      ...review.fixes.map((fix) => ({label: `fix ${fix.finding} (${fix.severity ?? '—'})`, count: fix})),
      {label: 'the rest', title: 'the records and the document', count: review.other}])]),
    ['Each issue, its fork', shown(spent.issues.map((issue) => ({label: issue.issue, title: `fork ${issue.fork}`,
                                                                  count: issue})))],
  ].filter(([, rows]) => rows.length);
  const pitch = 22, heights = sections.map(([, rows]) => 38 + rows.length * pitch);
  const svg = s('svg', {viewBox: `0 0 ${W} ${heights.reduce((a, b) => a + b, 0) + T}`, role: 'img'});
  let y0 = T;
  sections.forEach(([title, rows], index) => {
    tokenSection(svg, title, rows, y0);
    y0 += heights[index];
  });
  $('c-tokens').replaceChildren(svg);
}

/* One section of the tokens chart: its title, its axis of tokens, and a bar per row, split by kind. */
function tokenSection(svg, title, rows, y0) {
  const pitch = 22, bar = 14, left = 130, top0 = y0 + 12, bottom = top0 + rows.length * pitch + 24;
  const max = nice(Math.max(...rows.map((row) => row.count.total), 1));
  const count = steps(max);
  const sx = (value) => (value / max) * (W - left - R - 96);
  svg.append(s('text', {class: 'axl', x: 0, y: y0 + 2}, title));
  for (let i = 0; i <= count; i += 1) {
    const value = (max * i) / count;
    svg.append(s('line', {class: 'gridline', x1: left + sx(value), x2: left + sx(value), y1: top0, y2: bottom - 22}),
               s('text', {class: 'ax', x: left + sx(value), y: bottom - 8, 'text-anchor': 'middle'}, tok(value)));
  }
  rows.forEach((row, index) => {
    const top = top0 + index * pitch + (pitch - bar) / 2;
    svg.append(s('text', {class: 'axl', x: left - 8, y: top + bar / 2 + 4, 'text-anchor': 'end'}, row.label));
    let cx = left;
    for (const [key, cls, word] of TOKEN_PARTS) {
      const value = row.count[key];
      if (!value) continue;
      svg.append(s('rect', {class: `mark ${cls}`, x: cx, y: top, width: Math.max(1, sx(value) - 1), height: bar, rx: 3},
                   s('title', {}, `${row.label}${row.title ? ` (${row.title})` : ''}: ${whole(value)} ${word} tokens`)));
      cx += sx(value);
    }
    svg.append(s('text', {class: 'dlabel', x: cx + 6, y: top + bar / 2 + 4},
                 `${tok(row.count.total)} · ${usd(row.count.cost_usd)}`));
  });
}

/* Each model's tokens of each kind, its price per million and their cost, and the sum: what the server
   counted, set out so the cost can be checked by hand. */
function renderCalculator(spent) {
  const total = spent.total;
  $('s-tokens').textContent = `${whole(total.total)} tokens in ${plural(total.messages, 'message')} of `
    + `${plural(spent.sessions, 'session')}: ${usd(total.cost_usd)} at API prices.`;
  if (!spent.calculator.length) {
    $('k-tokens').replaceChildren(h('p', {class: 'empty'}, 'Nothing to count yet.'));
    return;
  }
  const rate = (price) => (price === null ? 'no price' : `$${price < 1 ? price.toFixed(3) : price.toFixed(2)}`);
  table('k-tokens', ['Model', 'Kind', 'Tokens', 'Price per million', 'Cost'],
        [...spent.calculator.map((row) => [row.fast ? `${row.model} (fast)` : row.model, TOKEN_KINDS[row.kind] ?? row.kind,
                                           whole(row.tokens), rate(row.price_per_mtok), usd(row.cost_usd)]),
         ['Total', '', whole(total.total), '', usd(total.cost_usd)]], [0, 1]);
  $('k-tokens').querySelector('tbody tr:last-child').classList.add('sum');
}

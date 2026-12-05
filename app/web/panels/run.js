/* Praxora — the Run panel (handoff §10 Run; PraxoraRun.dc.html): the runs list, the run header with its
 * ETA, the KPI row, the run tree (a node with children collapses on click) with held / sent back / failed
 * reasons, the malformed-lines note, and the empty state. Sample data only (v0.1); the shell draws Loading
 * and Error.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  // status → [icon, fill?, extra class, colour, label]
  const S = {
    planned: ['circle', false, '', 'var(--px-text-faint)', 'planned'],
    running: ['circle-notch', false, 'px-spin', 'var(--px-accent-text)', 'running'],
    held: ['pause-circle', false, '', 'var(--px-warning)', 'held'],
    done: ['check-circle', false, '', 'var(--px-success)', 'done'],
    sent: ['arrow-u-up-left', false, '', 'var(--px-warning)', 'sent back'],
    failed: ['x-circle', false, '', 'var(--px-danger)', 'failed'],
    active: ['circle', true, 'px-pulse', 'var(--px-accent-text)', 'active']
  };
  // [depth, kind (v version, p phase, s step, w wave, i issue, a attempt), name, status, time, detail, open, reason]
  const ACTIVE = [
    [0, 'v', 'v0 — The page', 'running', '4:58', 'phases v0.7, v0.8', true],
    [1, 'p', 'v0.7 — Files', 'running', '4:58', '', true],
    [2, 's', 'plan-issues', 'done', '0:21', '5 issues in 2 waves'],
    [2, 's', 'execute-issues', 'running', '4:37', '', true],
    [3, 'w', 'wave 1', 'done', '1:52', '2 issues', true],
    [4, 'i', 'PRAX-010', 'done', '0:48', 'fork trial/v0.7-PRAX-010 · 1 attempt'],
    [4, 'i', 'PRAX-011', 'done', '1:04', 'fork trial/v0.7-PRAX-011 · 1 attempt'],
    [3, 'w', 'wave 2', 'running', '2:45', '3 issues', true],
    [4, 'i', 'PRAX-012', 'running', '0:38', 'fork trial/v0.7-PRAX-012 · attempt 2 of 3', true],
    [5, 'a', 'attempt 1', 'sent', '1:12', '', false, ['Sent back:', 'test_update_applies_pending_changes failed — the tree changed before Update.']],
    [5, 'a', 'attempt 2', 'running', '0:38', 'tests running'],
    [4, 'i', 'PRAX-013', 'failed', '1:51', 'fork trial/v0.7-PRAX-013 · 3 attempts', false, ['Failed:', 'the fork no longer merges: conflict in app/server/files.py after PRAX-012.']],
    [4, 'i', 'PRAX-014', 'held', '0:06', 'fork trial/v0.7-PRAX-014 · attempt 1', false, ['Waits for you:', 'decision D-022, whether the notice lists ignored files.', 'Open D-022']],
    [2, 's', 'review', 'planned', '', ''],
    [2, 's', 'release', 'planned', '', ''],
    [1, 'p', 'v0.8 — Documents', 'planned', '', '4 issues', false]
  ];
  const DONE = [
    [0, 'v', 'v0 — The page', 'done', '2:41', 'phase v0.6', true],
    [1, 'p', 'v0.6 — Commits', 'done', '2:41', '', true],
    [2, 's', 'plan-issues', 'done', '0:18', '5 issues in 2 waves'],
    [2, 's', 'execute-issues', 'done', '1:58', '', true],
    [3, 'w', 'wave 1', 'done', '0:52', '3 issues', false],
    [3, 'w', 'wave 2', 'done', '1:06', '2 issues', true],
    [4, 'i', 'PRAX-008', 'done', '0:41', 'fork trial/v0.6-PRAX-008 · 1 attempt'],
    [4, 'i', 'PRAX-009', 'done', '1:06', 'fork trial/v0.6-PRAX-009 · 2 attempts', true],
    [5, 'a', 'attempt 1', 'sent', '0:29', '', false, ['Sent back:', 'more history loaded twice when scrolling fast.']],
    [5, 'a', 'attempt 2', 'done', '0:37', ''],
    [2, 's', 'review', 'done', '0:19', 'reviews/v0.6-commits-review.md'],
    [2, 's', 'release', 'done', '0:06', 'tag v0.6.2']
  ];
  const RUNS = [
    ['2026-12-05-0912', 'v0.7 → v0.8', 'running', '4h 58m'],
    ['2026-12-04-1530', 'v0.6', 'done', '2h 41m'],
    ['2026-12-03-0905', 'v0.6', 'failed', '0h 47m'],
    ['2026-12-01-1010', 'v0.5', 'done', '3h 12m'],
    ['2026-11-28-0930', 'v0.4', 'done', '2h 05m'],
    ['2026-11-26-1400', 'v0.3', 'done', '4h 20m']
  ];
  const HEAD = {
    active: {
      path: ['v0.7', 'execute-issues', 'wave 2', 'PRAX-012'], st: 'running',
      eta: 'ETA 14:40 – 15:25', etaNote: 'in 25 – 70 min', started: 'started 09:12 · run 2026-12-05-0912'
    },
    done: { path: ['v0.6', 'release'], st: 'done', eta: 'Finished 18:11', etaNote: '2h 41m', started: 'started Dec 4, 15:30' }
  };
  const KPIS = {
    active: [
      { label: 'Phases', value: '0', of: 'of 2 done', note: 'v0.7 under way' },
      { label: 'Issues', value: '2', of: 'of 9 done', note: '1 running · 1 held · 1 failed' },
      { label: 'Sent back', value: '2', of: 'issues', note: 'PRAX-012, PRAX-013', warn: true },
      { label: 'Tests', value: '412', of: 'passed', note: '1 failed · 3 skipped' }
    ],
    done: [
      { label: 'Phases', value: '1', of: 'of 1 done', note: '' },
      { label: 'Issues', value: '5', of: 'of 5 done', note: '' },
      { label: 'Sent back', value: '1', of: 'issue', note: 'PRAX-009, once' },
      { label: 'Tests', value: '398', of: 'passed', note: '0 failed · 2 skipped' }
    ]
  };

  // The run-tree nodes collapsed by the owner (kept while the page lives): "active:3".
  const collapsed = new Set();

  // An in-page link: an <a> without href (no underline, as in the mocks), reachable with the keyboard.
  const link = (props, ...kids) => h('a', Object.assign({
    role: 'link', tabindex: '0', onKeydown: (e) => { if (e.key === 'Enter') e.currentTarget.click(); }
  }, props), ...kids);

  const statusIcon = (st, size, extra) => {
    const s = S[st];
    return icon(s[0], { fill: s[1], cls: [s[2], extra].filter(Boolean).join(' ') || null, size, color: s[3] });
  };

  /* ── the runs list ──────────────────────────────────────────────────────────────────────────────── */

  function runsList(view, ctx) {
    const sel = view === 'done' ? 1 : 0;
    return h('div', { class: 'px-side px-run-list' },
      h('div', { class: 'px-side-head px-run-list-head' }, 'Runs', h('span', { style: 'flex:1' }), h('span', { class: 'px-run-list-dir' }, 'tracking/runs/')),
      h('div', { class: 'px-run-list-rows px-scroll' }, RUNS.map(([id, scope, st, dur], i) => {
        const s = S[st === 'running' ? 'active' : st];
        return h('div', { class: ['px-run-row', i === sel && 'is-selected'], onClick: () => ctx.go('run', i === 0 ? 'active' : 'done') },
          statusIcon(st === 'running' ? 'active' : st, 14, 'px-run-row-icon'),
          h('span', { class: 'px-run-row-id' }, h('span', { class: 'px-run-row-run' }, id), h('span', { class: 'px-run-row-scope' }, scope)),
          h('span', { class: 'px-run-row-st' }, h('span', { style: { color: s[3] } }, s[4]), h('span', { class: 'px-faint' }, dur)));
      })));
  }

  /* ── the run ────────────────────────────────────────────────────────────────────────────────────── */

  function header(view) {
    const hd = HEAD[view];
    const s = S[hd.st];
    return h('div', { class: 'px-run-head' },
      h('div', { class: 'px-run-path' },
        hd.path.map((t, i, a) => h('span', { class: 'px-run-seg' },
          h('span', { class: i === a.length - 1 ? 'px-text' : 'px-muted' }, t),
          i < a.length - 1 ? h('span', { class: 'px-faint' }, '›') : null)),
        h('span', { class: 'px-run-state', style: { color: s[3] } }, statusIcon(hd.st), s[4])),
      h('div', { class: 'px-run-eta' },
        h('span', { class: 'px-text' }, hd.eta), h('span', null, hd.etaNote), h('span', { class: 'px-faint' }, hd.started)));
  }

  function kpis(view) {
    return h('div', { class: 'px-run-kpis' }, KPIS[view].map((k) => h('div', { class: 'px-run-kpi' },
      h('span', { class: 'px-run-kpi-label' }, k.label),
      h('span', { class: 'px-run-kpi-row' },
        h('span', { class: ['px-run-kpi-value', k.warn && 'is-warn'] }, k.value),
        h('span', { class: 'px-run-kpi-of' }, k.of)),
      h('span', { class: 'px-run-kpi-note' }, k.note))));
  }

  const fmtTime = (t) => (t ? t.replace(':', 'h ') + 'm' : '');

  function tree(view, ctx) {
    const rows = view === 'done' ? DONE : ACTIVE;
    const out = [];
    let hideBelow = Infinity;
    rows.forEach(([depth, kind, name, st, time, detail, open, reason], i) => {
      if (depth > hideBelow) return;
      hideBelow = Infinity;
      const key = view + ':' + i;
      const isCollapsed = open === true && collapsed.has(key);
      if (isCollapsed) hideBelow = depth;
      // A node shows a caret when it has children: open ones (caret down) collapse on click; a closed
      // version / phase / wave that ran has children the sample does not list (caret right, inert).
      const hasKids = ['v', 'p', 'w'].includes(kind) && st !== 'planned' ? true : !!open;
      const caret = open ? (isCollapsed ? 'caret-right' : 'caret-down') : (hasKids && kind !== 'a' ? 'caret-right' : null);
      const s = S[st];
      const toggle = open ? () => { if (collapsed.has(key)) collapsed.delete(key); else collapsed.add(key); ctx.rerender(); } : null;
      const mono = kind === 'i' || kind === 'a';
      out.push(h('div', { class: ['px-run-node', st === 'held' && 'is-held'] },
        h('div', { class: ['px-run-node-row', toggle && 'is-toggle'], onClick: toggle, title: toggle ? (isCollapsed ? 'Expand' : 'Collapse') : null },
          h('span', { class: 'px-run-node-name', style: { paddingLeft: depth * 20 + 'px' } },
            caret ? icon(caret, { cls: 'px-run-caret' }) : h('i', { class: 'px-run-caret' }),
            statusIcon(st, 15),
            h('span', { class: ['px-run-node-label', mono && 'is-mono', (kind === 'v' || kind === 'p') && 'is-strong'] }, name),
            h('span', { class: 'px-run-node-detail' }, detail || '')),
          h('span', { class: 'px-run-node-st', style: { color: s[3] } }, s[4]),
          h('span', { class: 'px-run-node-time' }, fmtTime(time))),
        reason ? h('div', { class: 'px-run-reason', style: { paddingLeft: depth * 20 + 8 + 10 + 7 + 15 + 7 + 'px' } },
          h('span', { style: { color: s[3] } }, reason[0]), ' ', reason[1],
          reason[2] ? [' ', link({ class: 'px-run-reason-link', onClick: (e) => { e.stopPropagation(); ctx.go('decisions', 'queue'); } }, reason[2] + ' →')] : null) : null));
    });
    return h('div', { class: 'px-run-tree' },
      h('div', { class: 'px-run-tree-head' }, h('span', null, 'Run tree'), h('span', null, 'Status'), h('span', { style: 'text-align:right' }, 'Time')),
      out);
  }

  function malformed() {
    return h('div', { class: 'px-run-malformed' },
      icon('info', { size: 15 }),
      h('span', null, '3 malformed log lines were set aside:'),
      h('span', { class: 'px-run-malformed-path' }, 'tracking/runs/2026-12-05-0912/events.jsonl'),
      h('span', { class: 'px-nowrap' }, 'lines 118, 240, 241'));
  }

  function runView(view, ctx) {
    const v = view === 'done' ? 'done' : 'active';
    return h('div', { class: 'px-run-main px-scroll' },
      h('div', { class: 'px-run-content' },
        header(v),
        kpis(v),
        tree(v, ctx),
        v === 'active' ? malformed() : null));
  }

  function emptyView() {
    return PX.empty({
      icon: 'pulse', maxWidth: 560,
      title: 'No runs folder',
      body: ['The delivery pipeline writes its runs to ', h('span', { class: 'px-run-mono px-text' }, 'tracking/runs/'),
        ", and this project doesn't have that folder yet. Runs appear here, live, once the pipeline starts one."]
    });
  }

  function render(view, ctx) {
    const isEmpty = view === 'empty';
    return h('div', { class: ['px-run', ctx.compact && 'is-compact'] },
      isEmpty ? emptyView() : [ctx.compact ? null : runsList(view, ctx), runView(view, ctx)]);
  }

  PX.registerPanel({
    id: 'run', label: 'Run', icon: 'pulse', noun: 'runs',
    error: "PermissionError: [Errno 13] Permission denied: 'tracking/runs/2026-12-05-0912'",
    states: [['active', 'Active run'], ['done', 'Finished run'], ['empty', 'No runs folder'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

/* Praxora — the Pipeline panel (UC-36; second handoff, PraxoraPipeline.dc.html): the pipeline's status in
 * the open project, Install or Update, the plan in a dialog with Keep, Take and Diff for each file the owner
 * changed, the plan outgrown, the result of the install, and the onboarding of v1.1. Sample data only, in
 * the specification's names (design/README.md §The second handoff); the shell draws Loading and Error.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  const SHIP = '.claude/skills/ship-phase/SKILL.md';
  const REVIEW = '.claude/skills/review-and-fix-issues/SKILL.md';
  const SHIP_DIFF = [
    '@@ -12,9 +12,11 @@ Ship one roadmap phase: plan its issues, execute them, review, release.',
    ' ## Steps',
    ' ',
    ' 1. Plan the phase\'s issues with `generate-issues`.',
    '-2. Execute them with `execute-issues`, one wave at a time; stop on the first failure.',
    '+2. Execute them with `execute-issues`, one wave at a time.',
    '+   A failed issue is sent back up to twice before the wave stops.',
    ' 3. Review the phase with `review-and-fix-issues`.',
    '-4. Tag the release and write the notes.',
    '+4. Ask the owner before tagging; then tag the release and write the notes.',
    '+5. Record each decision taken on the way in the decision log.'
  ];
  // Each status: [icon, icon background, icon colour, title, line (|mono| parts), action, action icon]
  const STATUS = {
    'not-installed': ['package', 'var(--px-surface)', 'var(--px-text-muted)', 'Not installed',
      "The delivery pipeline isn't in stoa. The newest release is |0.18.0|.", 'Install 0.18.0', 'download-simple'],
    installed: ['check-circle', 'var(--px-success-tint)', 'var(--px-success)', 'Installed 0.18.0',
      'Up to date with the newest release. Installed today at 14:44.'],
    update: ['package', 'var(--px-accent-tint)', 'var(--px-accent-text)', 'Update available',
      'Installed |0.17.0| · newest release |0.18.0|', 'Update to 0.18.0', 'arrow-circle-up'],
    done: ['check-circle', 'var(--px-success-tint)', 'var(--px-success)', 'Installed 0.18.0',
      'Updated from |0.17.0| today at 14:44: 8 files written, 1 conflict not written.']
  };
  const DONE_ROWS = [
    ['A', '.claude/skills/test-audit/SKILL.md', 'added'],
    ['A', '.claude/skills/owner-trial/SKILL.md', 'added'],
    ['A', '.claude/skills/decision/SKILL.md', 'added'],
    ['M', '.claude/skills/generate-issues/SKILL.md', 'replaced'],
    ['M', '.claude/skills/upload-issues/SKILL.md', 'replaced'],
    ['M', '.claude/skills/execute-issues/SKILL.md', 'replaced'],
    ['M', REVIEW, 'replaced'],
    ['M', SHIP, 'taken from the release'],
    ['!', '.claude/skills/test-plan/SKILL.md', 'conflict, not written']
  ];
  const ST_COLOR = { A: 'var(--px-success)', M: 'var(--px-warning)', '!': 'var(--px-danger)' };
  const READINESS = [
    ['Git repository', 'present', 'git rev-parse --is-inside-work-tree → true'],
    ['Specification', 'present', 'specification/VISION.md, UX.md, ARCHITECTURE.md'],
    ['Roadmap', 'partial', 'specification/ROADMAP.md: v1 and v2 have no Status line'],
    ['Tests', 'present', 'uv run pytest -q → 412 passed in 9.8s'],
    ['Configuration', 'partial', 'no key spec.deployment'],
    ['Project guide', 'partial', '.claude/pipeline/guide.md has no section Design'],
    ['Trial', 'missing', 'no trial section in .claude/pipeline/config.yaml']
  ];
  const READY = {
    present: ['check-circle', 'var(--px-success)'], partial: ['circle-half', 'var(--px-warning)'], missing: ['x-circle', 'var(--px-danger)']
  };
  const ONBOARD_STEPS = [
    { name: 'Assess', status: 'done', detail: '7 items: 4 present, 2 partial, 1 missing', start: '15:02', dur: '0:41' },
    { name: 'Add the configuration keys', status: 'done', detail: 'spec.deployment', start: '15:03', dur: '0:12', commit: '3d9a0f1' },
    { name: 'Add the guide section', status: 'running', detail: 'Design in .claude/pipeline/guide.md', start: '15:03', dur: '0:38' },
    { name: 'Add Status lines to the roadmap', status: 'planned', detail: 'v1, v2' },
    { name: 'Add the trial section', status: 'planned', detail: '.claude/pipeline/config.yaml' }
  ];

  // The owner's choices in the plan (kept until another state is shown): {path: 'keep' | 'take'}, {path: true}.
  let shown = null;
  let choice = {};
  let diffOpen = {};

  const label = (text, count) => h('div', { class: 'px-pipeline-label' }, text, count ? h('span', { class: 'px-pipeline-count' }, count) : null);
  const parts = (line) => line.split('|').map((t, i) => (i % 2 ? h('span', { class: 'px-mono12 px-text' }, t) : t));

  /* ── the status ─────────────────────────────────────────────────────────────────────────────────── */

  function statusBlock(v, stKey, ctx) {
    const [ic, bg, color, title, line, action, actionIcon] = STATUS[stKey];
    return h('div', { class: 'px-pipeline-status' },
      h('span', { class: 'px-pipeline-tile', style: { background: bg, color } }, icon(ic, { size: 20 })),
      h('div', { class: 'px-pipeline-status-main' },
        h('div', { class: 'px-pipeline-status-text' },
          h('span', { class: 'px-pipeline-title' }, title),
          h('span', { class: 'px-muted' }, parts(line))),
        action ? h('div', { class: 'px-pipeline-action' },
          h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: v === 'blocked',
            onClick: () => ctx.go('pipeline', 'plan') }, icon(actionIcon), action),
          h('span', { class: 'px-pipeline-action-note' }, 'Shows the plan first. Nothing is written until you confirm, and nothing is committed.')) : null,
        v === 'blocked' ? h('div', { class: 'px-pipeline-warn' },
          icon('lock-simple', { size: 15, color: 'var(--px-warning)', style: 'position:relative;top:2px' }),
          h('span', null, 'Update is unavailable: this Praxora is the development copy, which installs the pipeline only on a trial branch, and stoa is on ',
            h('span', { class: 'px-mono12' }, 'main'), '. Switch to a trial branch from a terminal or through the chat.')) : null,
        v === 'done' ? h('div', { class: 'px-pipeline-done' },
          h('span', null, 'Nothing is committed. The changes wait in the working tree; commit them through the chat or a terminal.'),
          h('div', null, h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('commits', 'worktree') },
            icon('git-diff'), 'Review the uncommitted changes', icon('arrow-right')))) : null));
  }

  function changedSection() {
    return h('div', { class: 'px-pipeline-sec' },
      label('Changed in the project since the install', '1'),
      h('div', { class: 'px-pipeline-changed px-rule-fade' },
        h('span', { class: 'px-pipeline-st', style: { color: ST_COLOR.M } }, 'M'),
        h('span', { class: 'px-pipeline-changed-text' },
          h('span', { class: 'px-pipeline-path px-nowrap' }, SHIP),
          h('span', { class: 'px-pipeline-note' }, 'changed by you on Dec 3 · you choose Keep or Take in the plan'))));
  }

  function missingSection() {
    const row = (kind, what, name) => h('div', { class: 'px-pipeline-missing px-rule-fade' },
      h('span', { class: 'px-muted' }, kind), h('span', null, what + ' ', h('span', { class: 'px-pipeline-path' }, name)));
    return h('div', { class: 'px-pipeline-sec' },
      label('Missing from the project', '2'),
      row('Configuration', 'key', 'spec.deployment'),
      row('Guide', 'section', 'Design'));
  }

  function doneSection() {
    return h('div', { class: 'px-pipeline-sec' },
      label('What the update did', DONE_ROWS.length + ' files'),
      DONE_ROWS.map(([st, path, note]) => h('div', { class: 'px-pipeline-done-row px-rule-fade' },
        h('span', { class: 'px-pipeline-st', style: { color: ST_COLOR[st] } }, st),
        h('span', { class: 'px-pipeline-path px-pipeline-wrap' }, path),
        h('span', { class: 'px-pipeline-note px-nowrap' }, note))));
  }

  /* ── onboarding (v1.1) ──────────────────────────────────────────────────────────────────────────── */

  function onboarding(ctx, busy) {
    const busyTitle = busy ? 'Available when the chat turn ends' : null;
    return h('div', { class: 'px-pipeline-onboard' },
      h('div', { class: 'px-pipeline-status-text' },
        h('div', { class: 'px-pipeline-onboard-title' }, h('span', { class: 'px-pipeline-title' }, 'Onboarding'),
          h('span', { class: 'tag tag-outline', style: 'padding:1px 8px' }, 'v1.1')),
        h('span', { class: 'px-muted px-pipeline-measure' },
          'Assesses stoa against what the pipeline expects and adapts it, one step and one commit at a time. Assess only checks and changes nothing.')),
      h('div', { class: 'px-pipeline-buttons' },
        h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: busy, title: busyTitle }, icon('play'), 'Onboard'),
        h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', disabled: busy, title: busyTitle }, icon('magnifying-glass'), 'Assess only'),
        busy ? h('span', { class: 'px-pipeline-note px-nowrap', style: 'align-self:center' }, 'Available when the chat turn ends.') : null),
      h('div', { class: 'px-pipeline-sec', style: 'gap:6px' },
        label('Readiness', 'assessed 15:02 · 4 present, 2 partial, 1 missing'),
        h('div', { class: 'px-scroll', style: 'overflow-x:auto;overflow-y:hidden' },
          h('table', { class: 'table', style: 'font-size:13px;min-width:' + (ctx.compact ? '420px' : '0') },
            h('thead', null, h('tr', null, h('th', { style: 'width:150px' }, 'Item'), h('th', { style: 'width:96px' }, 'State'), h('th', null, 'Evidence'))),
            h('tbody', null, READINESS.map(([item, state, evidence]) => h('tr', null,
              h('td', { class: 'px-nowrap' }, item),
              h('td', null, h('span', { class: 'px-pipeline-ready', style: { color: READY[state][1] } }, icon(READY[state][0], { size: 14 }), state)),
              h('td', { class: 'px-pipeline-evidence' }, evidence))))))),
      h('div', { class: 'px-pipeline-sec', style: 'gap:8px' },
        h('div', { class: 'px-pipeline-run' },
          h('span', { class: 'px-section-label' }, 'Run'),
          h('span', { class: 'px-mono12 px-nowrap' }, 'onboard · 2026-12-06-1502'),
          h('span', { class: 'px-pipeline-running' }, icon('circle-notch', { cls: 'px-spin' }), 'running')),
        PX.steps(ONBOARD_STEPS, { compact: ctx.compact, busy, go: ctx.go })));
  }

  /* ── the plan ───────────────────────────────────────────────────────────────────────────────────── */

  function diffView() {
    let o = 0, n = 0;
    const lines = SHIP_DIFF.map((raw) => {
      const hunk = raw.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      if (hunk) { o = +hunk[1]; n = +hunk[2]; return ['', '', '', raw, 'is-hunk']; }
      const s = raw[0], t = raw.slice(1);
      if (s === '+') return ['', String(n++), '+', t, 'is-add'];
      if (s === '-') return [String(o++), '', '−', t, 'is-del'];
      return [String(o++), String(n++), '', t, ''];
    });
    return h('div', { class: 'px-pipeline-diff' },
      h('div', { class: 'px-pipeline-diff-head' },
        h('span', null, h('span', { class: 'px-mono', style: 'color:var(--px-danger)' }, '−'), ' ', h('span', { class: 'px-muted' }, "the project's file")),
        h('span', null, h('span', { class: 'px-mono', style: 'color:var(--px-success)' }, '+'), ' ', h('span', { class: 'px-muted' }, "the release's file, 0.18.0")),
        h('span', { style: 'flex:1' }),
        h('span', { class: 'px-mono', style: 'font-size:11.5px' }, h('span', { style: 'color:var(--px-success)' }, '+4'), ' ', h('span', { style: 'color:var(--px-danger)' }, '−2'))),
      h('div', { class: 'px-pipeline-diff-body px-scroll' }, lines.map(([lo, ln, sign, text, cls]) => h('div', { class: ['px-pipeline-diff-line', cls] },
        h('span', { class: 'px-pipeline-diff-no' }, lo), h('span', { class: 'px-pipeline-diff-no' }, ln),
        h('span', { class: 'px-pipeline-diff-sign' }, sign), h('span', { class: 'px-pipeline-diff-text' }, text)))));
  }

  function planDialog(v, ctx) {
    const outgrown = v === 'outgrown';
    const changed = outgrown ? [SHIP, REVIEW] : [SHIP];
    const unresolved = changed.filter((p) => !choice[p]).length;
    const rerender = () => ctx.rerender();
    const row = (path, note, isNew) => h('div', { class: 'px-pipeline-plan-row px-rule-fade' },
      h('div', { class: 'px-pipeline-plan-line' },
        h('span', { class: 'px-pipeline-path px-pipeline-plan-path' }, path),
        isNew ? h('span', { class: 'tag tag-outline px-pipeline-new' }, 'new in this plan') : null,
        note ? h('span', { class: 'px-pipeline-note px-nowrap' }, note) : null));
    const chooseRow = (path, isNew) => h('div', { class: 'px-pipeline-plan-row px-rule-fade' },
      h('div', { class: 'px-pipeline-plan-line' },
        h('span', { class: 'px-pipeline-path px-pipeline-plan-path' }, path),
        isNew ? h('span', { class: 'tag tag-outline px-pipeline-new' }, 'new in this plan') : null,
        h('span', { class: 'px-pipeline-choose' },
          h('span', { class: 'seg' }, ['keep', 'take'].map((c) => h('label', { class: 'seg-opt px-pipeline-seg' },
            h('input', { type: 'radio', name: 'px-kt-' + path, checked: choice[path] === c,
              onChange: () => { choice[path] = c; rerender(); } }), c === 'keep' ? 'Keep' : 'Take'))),
          h('button', { class: ['btn btn-ghost px-pipeline-diff-btn', diffOpen[path] && 'is-open'],
            onClick: () => { diffOpen[path] = !diffOpen[path]; rerender(); } },
            icon('git-diff'), 'Diff', icon(diffOpen[path] ? 'caret-up' : 'caret-down', { size: 10 })))),
      diffOpen[path] ? diffView() : null);
    const replace = ['.claude/skills/generate-issues/SKILL.md', '.claude/skills/upload-issues/SKILL.md', '.claude/skills/execute-issues/SKILL.md'];
    if (!outgrown) replace.push(REVIEW);
    const groups = [
      ['Add', 'plus-circle', 'var(--px-success)', ['.claude/skills/test-audit/SKILL.md', '.claude/skills/owner-trial/SKILL.md', '.claude/skills/decision/SKILL.md'].map((p) => row(p))],
      ['Replace', 'arrows-clockwise', 'var(--px-accent-text)', replace.map((p) => row(p))],
      ['Changed by you — choose', 'user', 'var(--px-warning)', changed.map((p) => chooseRow(p, outgrown && p === REVIEW))],
      ['Keep', 'check', 'var(--px-text-muted)', [row('.claude/skills/stoa-deploy/SKILL.md', "stoa's own skill"), row('.claude/settings.local.json', 'not part of the release')]],
      ['Conflict', 'warning', 'var(--px-danger)', [row('.claude/skills/test-plan/SKILL.md', "stoa's own skill has the name of a pipeline skill: listed, never written")]]
    ];
    const foot = unresolved
      ? (unresolved === 1 ? '1 file waits for Keep or Take.' : unresolved + ' files wait for Keep or Take.')
      : 'Nothing is committed: the changes stay in the working tree.';
    return h('div', { class: 'px-pipeline-scrim' },
      h('div', { class: 'dialog px-pipeline-dialog' },
        h('div', { class: 'px-pipeline-dialog-head' },
          h('span', { class: 'px-pipeline-dialog-title' }, 'Update to 0.18.0 — the plan'),
          h('span', { class: 'px-muted', style: 'font-size:12.5px' }, 'From 0.17.0. Nothing is written until you confirm, and nothing is committed.')),
        h('div', { class: 'px-pipeline-dialog-body px-scroll' },
          outgrown ? h('div', { class: 'px-pipeline-warn' },
            icon('arrows-clockwise', { size: 15, color: 'var(--px-warning)', style: 'position:relative;top:2px' }),
            h('span', { style: 'font-size:12.5px' },
              h('span', { style: 'font-weight:500' }, 'Confirm was refused: the project changed after this plan was made.'), ' ',
              h('span', { class: 'px-mono12' }, REVIEW), ' was edited at 14:41. This is the plan as it is now; check it and confirm again.')) : null,
          groups.map(([name, ic, color, rows]) => h('div', { class: 'px-pipeline-group' },
            h('div', { class: 'px-pipeline-group-label' }, icon(ic, { size: 13, color }), name, h('span', { class: 'px-pipeline-count' }, String(rows.length))),
            rows))),
        h('div', { class: 'px-pipeline-dialog-foot' },
          h('span', { class: 'px-pipeline-foot-note', style: { color: unresolved ? 'var(--px-warning)' : 'var(--px-text-muted)' } }, foot),
          h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('pipeline', 'update') }, 'Cancel'),
          h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: unresolved > 0,
            onClick: () => ctx.go('pipeline', 'done') }, 'Confirm'))));
  }

  /* ── the panel ──────────────────────────────────────────────────────────────────────────────────── */

  function render(v, ctx) {
    if (shown !== v) {
      shown = v;
      choice = v === 'plan-diff' || v === 'outgrown' ? { [SHIP]: 'take' } : {};
      diffOpen = v === 'plan-diff' ? { [SHIP]: true } : {};
    }
    const busy = !!ctx.chatBusy || v === 'onboard';
    const planView = ['plan', 'plan-diff', 'outgrown'].includes(v);
    const stKey = v === 'blocked' || planView ? 'update' : v === 'onboard' ? 'installed' : (STATUS[v] ? v : 'update');
    const chip = stKey === 'update' ? '0.17.0 → 0.18.0' : stKey === 'not-installed' ? 'not installed' : '0.18.0';
    return h('div', { class: ['px-pipeline', ctx.compact && 'is-compact'] },
      h('div', { class: 'px-toolbar px-pipeline-bar' },
        h('span', { style: 'font-weight:500' }, 'Pipeline'),
        ctx.compact ? null : h('span', { class: 'px-mono12 px-muted px-nowrap' }, 'the delivery pipeline in .claude/skills/'),
        h('span', { style: 'flex:1' }),
        h('span', { class: 'px-mono12 px-muted px-nowrap' }, chip)),
      h('div', { class: 'px-pipeline-scroll px-scroll' },
        h('div', { class: 'px-pipeline-content' },
          statusBlock(v, stKey, ctx),
          stKey === 'update' ? [changedSection(), missingSection()] : null,
          v === 'done' ? doneSection() : null,
          v === 'onboard' ? onboarding(ctx, busy) : null)),
      planView ? planDialog(v, ctx) : null);
  }

  PX.registerPanel({
    id: 'pipeline', label: 'Pipeline', icon: 'package', noun: 'the pipeline',
    error: ".claude/pipeline/installed.json could not be read: it is missing its \"files\" list.",
    states: [['not-installed', 'Not installed'], ['installed', 'Installed'], ['update', 'Update available'],
      ['blocked', 'Not on a trial branch'], ['plan', 'Plan'], ['plan-diff', 'Plan — Diff open'], ['outgrown', 'Plan outgrown'],
      ['done', 'After the install'], ['onboard', 'Onboarding (v1.1)'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

/* Praxora — the Spec panel (UC-37, UC-38, UC-39; second handoff, PraxoraSpec.dc.html): the start of a
 * design-options or spec-from-concept run, the project's runs, a run's steps, a held step (open points, the
 * comparison, a decision table), an ended run, and the empty states. A start button sends the skill's
 * command to the chat. Sample data only, in the specification's names (design/README.md §The second
 * handoff); the shell draws Loading and Error.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  // spec-from-concept's six steps (features/spec-from-concept.md): [name, detail], and [start, time, commit].
  const SFC = [['Vision and transfer', 'stoa-concept.md → VISION.md'], ['Architecture', 'three rounds: shape, technology, interfaces'],
    ['Use cases', 'UX.md'], ['Check', 'the documents of steps 1–3'], ['Roadmap', 'ROADMAP.md, v0 in full'], ['Design', 'the brief for Claude Design']];
  const SFC_T = [['14:20', '3m 05s', '2b7e4c1'], ['14:24', '12m 40s', '5a90d3e'], ['14:37', '4m 10s', '91c0f2a'],
    ['14:41', '2m 22s', 'c3d7e18'], ['14:44', '9m 40s', '6f1a2b9'], ['15:43', '5m 02s', 'e4b81c0']];
  // design-options' steps (features/design-options.md, Steps 0–6).
  const DO = [['Read', 'v1.1 — Features in the spec'], ['Explore', '9 sources'], ['Questions', '2 open points, answered'],
    ['Options', '3 options'], ['Compare', '7 criteria'], ['Write', 'specification/implementation/v1.1-design.md'], ['Report', 'D-036']];
  const DO_T = [['13:58', '1m 12s', ''], ['13:59', '2m 40s', ''], ['14:02', '1m 30s', ''], ['14:03', '1m 55s', 'a81d4c7'],
    ['14:05', '4m 02s', ''], ['14:09', '2m 18s', '7c2e1a9'], ['14:11', '24s', '0b3f6d4']];
  const CRIT = ['Reversibility', 'Contracts and access', 'Verification', 'Unknowns', 'Later versions', 'Size', "The owner's time"];
  const DECIDES = 1;
  // [name, recommended, cells: [level, fact (`mono` parts), evidence, unverified]]
  const OPTS = [
    ['A — the smallest change', false, [
      ['High', 'One section in SPEC.md; deleting it undoes it', 'specification/SPEC.md'],
      ['Low', 'No contract changes', 'CONTRACTS.md'],
      ['Low', "Nothing checks the section's shape", 'tests/spec/', true],
      ['Low', 'Uses only what exists', 'phase v1.1'],
      ['Low', 'v2 Validation reads features by key; redone then', 'ROADMAP.md §v2'],
      ['Low', 'About 40 lines in one file', 'specification/SPEC.md'],
      ['Low', 'One review', 'phase v1.1']]],
    ['B — the clean design', true, [
      ['Medium', 'A key and a folder to remove; no migration', 'CONTRACTS.md'],
      ['Medium', 'A new key `spec.features`', 'CONTRACTS.md §The pipeline configuration'],
      ['High', 'The configuration schema checks every feature', 'tests/pipeline/test_config.py'],
      ['Medium', 'How older skills read the new key', 'skills 0.17.0', true],
      ['High', 'v2 Validation and v3 Deploy read features by key', 'ROADMAP.md §v2, §v3'],
      ['Medium', 'About 6 files and 1 key', 'phase v1.1'],
      ['Medium', 'Two reviews: the key, then the skills', 'phase v1.1']]],
    ['C — the balance', false, [
      ['High', 'A section now; the key can follow', 'specification/SPEC.md'],
      ['Low', 'No contract change now; a key in v2', 'CONTRACTS.md'],
      ['Medium', "A lint checks the section's headings", 'tests/spec/test_sections.py', true],
      ['Medium', 'Whether v2 can migrate the section', 'ROADMAP.md §v2', true],
      ['Medium', 'v2 migrates the section to the key', 'ROADMAP.md §v2'],
      ['Low', 'About 2 files', 'phase v1.1'],
      ['Low', 'One review now, one in v2', 'phase v1.1']]]
  ];
  // [id, question, options, recommended index (-1: none), reason]
  const TABLE = [
    ['D-031', 'The language and its version', ['Python 3.12, uv', 'Python 3.13, uv', 'Node 22, pnpm'], 0, 'stoa-concept.md names a Python CLI; 3.12 is the newest with every library it lists.'],
    ['D-032', 'The framework', ['FastAPI', 'Starlette', 'Flask'], 0, 'The concept asks for a typed HTTP API and a WebSocket; FastAPI has both.'],
    ['D-033', 'The network and the port', ['127.0.0.1, a free port', '127.0.0.1:8417', '0.0.0.0, a free port'], 0, 'Local only, and a free port never collides with another app.'],
    ['D-034', 'Logins and tokens', ['A launch token', 'No login', 'A password'], 0, 'One user on one machine; the token stops other local apps from calling stoa.'],
    ['D-035', 'The storage engine', ['SQLite', 'JSON files', 'PostgreSQL'], -1, "No recommendation yet: the concept doesn't say how much data a project keeps."]
  ];
  const POINTS = [
    ['Who uses stoa: one person on one machine, or a team sharing a project?', 'One person, one machine. No sharing in v1.'],
    ['Does stoa have to work offline?', 'Yes — everything but the agent works offline.'],
    ['Which platform comes first?', ''],
    ['Is there data from an earlier tool to import?', '']
  ];
  // A run's status: [icon, fill, extra class, colour, label]
  const RST = {
    running: ['circle', true, 'px-pulse', 'var(--px-accent-text)', 'running'],
    held: ['pause-circle', false, '', 'var(--px-warning)', 'held'],
    done: ['check-circle', false, '', 'var(--px-success)', 'done'],
    stopped: ['stop-circle', false, '', 'var(--px-warning)', 'stopped'],
    failed: ['x-circle', false, '', 'var(--px-danger)', 'failed']
  };
  const OUTLINES = [['v1.1', 'Features in the spec'], ['v1.2', 'Session export'], ['v2.1', 'Deploy targets']];
  const RECORDS = [['D-021', 'Which watcher backend should the file tree use?'], ['D-022', 'Should the update notice list ignored files?']];
  const FILES = ['stoa-concept.md', 'notes/interviews.md', 'notes/competitors.md', 'README.md'];

  // The start form (kept while the page lives) and the answers of a held step (reset when the state changes).
  const form = { target: 'outline', outline: 'v1.1', rec: 'D-021', files: { 'stoa-concept.md': true } };
  let shown = null;
  let answer = null;
  function resetAnswer() {
    answer = { chosen: null, table: { 'D-033': 1 }, calls: { 2: true }, answers: POINTS.map((p) => p[1]) };
  }

  const link = (props, ...kids) => h('a', Object.assign({
    role: 'link', tabindex: '0', onKeydown: (e) => { if (e.key === 'Enter') e.currentTarget.click(); }
  }, props), ...kids);
  const runIcon = (st, size) => { const s = RST[st]; return icon(s[0], { fill: s[1], cls: s[2] || null, size, color: s[3] }); };
  const segs = (text) => text.split('`').map((t, i) => (i % 2 ? h('code', { class: 'px-spec-code' }, t) : t));
  const dots = (level) => {
    const n = { Low: 1, Medium: 2, High: 3 }[level];
    return h('span', { class: 'px-spec-dots' }, [0, 1, 2].map((i) => h('span', { class: ['px-spec-dot', i >= n && 'is-off'] })));
  };
  const levelTag = (level) => h('span', { class: 'tag tag-neutral px-spec-level' }, dots(level), level);
  const unverified = () => h('span', { class: 'px-spec-unverified' }, icon('seal-question'), 'unverified');
  const waits = (n, title, intro) => h('div', { class: 'px-spec-held-head' },
    h('span', { class: 'px-spec-waits' }, 'Step ' + n + ' waits for you'),
    h('span', { class: 'px-spec-title' }, title),
    h('span', { class: 'px-muted px-spec-pretty' }, intro));

  /* ── the runs ───────────────────────────────────────────────────────────────────────────────────── */

  function sfcSteps(v) {
    const upto = { running: 2, 'held-points': 0, 'held-table': 1, 'ended-concept': 6 }[v];
    return SFC.map(([name, detail], i) => {
      const t = SFC_T[i];
      let status = i < upto ? 'done' : 'planned';
      if (v === 'running' && i === 2) status = 'running';
      if (v === 'held-points' && i === 0) status = 'held';
      if (v === 'held-table' && i === 1) status = 'held';
      const s = { name, detail, status, canRun: true };
      if (status === 'done') Object.assign(s, { start: t[0], dur: t[1], commit: t[2] });
      if (status === 'running') Object.assign(s, { start: t[0], dur: '2m 12s' });
      if (status === 'held') Object.assign(s, { start: t[0], dur: v === 'held-points' ? '1m 40s' : '8m 10s', reasonLabel: 'Waits for you:',
        reason: v === 'held-points' ? 'four open points, below.' : 'five decisions in a table, below.' });
      return s;
    });
  }

  function doSteps(v) {
    return DO.map(([name, detail], i) => {
      const t = DO_T[i];
      let status = v === 'ended-options' || i < 4 ? 'done' : 'planned';
      if (v === 'held-comparison' && i === 4) status = 'held';
      const s = { name, detail, status };
      if (status === 'done') Object.assign(s, { start: t[0], dur: t[1], commit: t[2] });
      if (status === 'held') Object.assign(s, { start: t[0], dur: '3m 30s', reasonLabel: 'Waits for you:', reason: 'choose one of three options, below.' });
      return s;
    });
  }

  function runsFor(v) {
    const sfc = (status, when) => ({ key: 'sfc', skill: 'spec-from-concept', target: 'stoa-concept.md', status, when });
    const do11 = (status, when) => ({ key: 'do11', skill: 'design-options', target: 'v1.1 — Features in the spec', status, when });
    const tail = [
      { key: 'd012', skill: 'design-options', target: 'D-012 — One theme or two', status: 'done', when: 'Nov 18' },
      { key: 'sess', skill: 'design-options', target: 'Session export', status: 'stopped', when: 'Dec 2' },
      { key: 'old', skill: 'spec-from-concept', target: 'stoa-concept.md', status: 'failed', when: 'Dec 1' }
    ];
    if (v === 'start' || v === 'ended-options') return [do11('done', '14:11')].concat(tail);
    if (v === 'held-comparison') return [do11('held', '13:58')].concat(tail);
    if (v === 'running') return [sfc('running', '14:20'), do11('done', '14:11')].concat(tail);
    if (v === 'held-points' || v === 'held-table') return [sfc('held', '14:20'), do11('done', '14:11')].concat(tail);
    if (v === 'ended-concept') return [sfc('done', '15:48'), do11('done', '14:11')].concat(tail);
    return [];
  }

  function side(v, ctx, o) {
    const runs = runsFor(v);
    return h('div', { class: 'px-side px-spec-side' },
      h('div', { class: 'px-side-head px-spec-side-head' }, 'Spec', h('span', { style: 'flex:1' }), h('span', { class: 'px-spec-side-dir' }, 'specification/')),
      h('div', { class: 'px-spec-starts' },
        o.starts.map(([label, ic]) => h('button', { class: ['btn btn-secondary px-spec-start', v === 'start' && 'is-on'],
          disabled: o.startOff, title: o.startTitle, onClick: () => ctx.go('spec', 'start') },
          icon(ic, { size: 16 }), h('span', { class: 'px-spec-start-label' }, label), icon('caret-right', { size: 11 }))),
        o.startNote ? h('span', { class: 'px-spec-start-note' }, o.startNote) : null),
      h('div', { class: 'px-spec-runs-label' }, 'Runs', runs.length ? h('span', { class: 'px-spec-count' }, String(runs.length)) : null),
      h('div', { class: 'px-spec-runs px-scroll' },
        runs.length ? null : h('div', { class: 'px-spec-noruns' }, 'No runs yet.'),
        runs.map((r) => {
          const on = r.key === o.selKey;
          const target = r.key === 'sfc' ? (v === 'held-points' || v === 'held-table' ? 'held-table' : v === 'running' ? 'running' : 'ended-concept')
            : r.key === 'do11' ? (v === 'held-comparison' ? 'held-comparison' : 'ended-options') : null;
          return h('div', { class: ['px-spec-run', on && 'is-selected'], onClick: () => { if (target && target !== v) ctx.go('spec', target); } },
            runIcon(r.status, 14),
            h('span', { class: 'px-spec-run-id' }, h('span', { class: 'px-spec-run-skill' }, r.skill), h('span', { class: 'px-spec-run-target' }, r.target)),
            h('span', { class: 'px-spec-run-st' }, h('span', { style: { color: RST[r.status][3] } }, RST[r.status][4]), h('span', { class: 'px-faint' }, r.when)));
        })));
  }

  /* ── the start ──────────────────────────────────────────────────────────────────────────────────── */

  function startView(ctx, o) {
    const rr = () => ctx.rerender();
    const target = form.target === 'outline' ? form.outline : form.target === 'feature' ? '--feature "Session export"' : '--decision ' + form.rec;
    const chosenFiles = FILES.filter((f) => form.files[f]);
    const seg = (id, label) => h('label', { class: 'seg-opt px-spec-seg' },
      h('input', { type: 'radio', name: 'px-spec-target', checked: form.target === id, onChange: () => { form.target = id; rr(); } }), label);
    const radio = (name, on, pick, id, label) => h('label', { class: 'radio', style: 'font-size:13px' },
      h('input', { type: 'radio', name, checked: on, onChange: pick }), h('span', { class: 'dot' }),
      h('span', { class: 'px-spec-mono' }, id), h('span', { class: 'px-nowrap' }, label));
    return [
      h('div', { class: 'px-spec-held-head' },
        h('span', { class: 'px-spec-title' }, 'Start a run'),
        h('span', { class: 'px-muted px-spec-pretty' }, 'The command goes to the chat, which shows the run as a turn; its steps show here.')),
      h('div', { class: 'px-spec-card' },
        h('div', { class: 'px-spec-card-head' }, icon('scales', { size: 18, color: 'var(--px-text-muted)' }), h('span', { class: 'px-spec-card-title' }, 'Design options')),
        h('span', { class: 'px-muted px-spec-card-sub' }, 'Turns one design question into two or three options, a comparison and your choice.'),
        h('div', { class: 'px-spec-field' },
          h('span', { class: 'px-spec-field-label' }, 'Target'),
          h('div', { class: 'seg', style: 'align-self:flex-start;max-width:100%' }, seg('outline', 'Outline phase'), seg('feature', 'Feature'), seg('decision', 'Open decision'))),
        form.target === 'outline' ? h('div', { class: 'px-spec-field', style: 'gap:7px' },
          h('span', { class: 'px-spec-field-label' }, 'Phases on the roadmap that are still one outline line'),
          OUTLINES.map(([id, label]) => radio('px-spec-outline', form.outline === id, () => { form.outline = id; rr(); }, id, label))) : null,
        form.target === 'feature' ? h('div', { class: 'px-spec-feature' },
          h('div', { class: 'field' }, h('label', null, 'Name'), h('input', { class: 'input px-spec-input', value: 'Session export' })),
          h('div', { class: 'field' }, h('label', null, 'The idea, in a sentence'),
            h('input', { class: 'input px-spec-input', value: 'Export a chat session as Markdown to share it outside Praxora.' }))) : null,
        form.target === 'decision' ? h('div', { class: 'px-spec-field', style: 'gap:7px' },
          h('span', { class: 'px-spec-field-label' }, 'Open records in Decisions'),
          RECORDS.map(([id, label]) => radio('px-spec-rec', form.rec === id, () => { form.rec = id; rr(); }, id, '— ' + label))) : null,
        h('div', { class: 'px-spec-go' },
          h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: o.startOff, onClick: () => ctx.go('spec', 'held-comparison') },
            icon('play'), 'Start design options'),
          h('span', { class: 'px-spec-command' }, '/design-options ' + target))),
      h('div', { class: 'px-spec-card' },
        h('div', { class: 'px-spec-card-head' }, icon('list-numbers', { size: 18, color: 'var(--px-text-muted)' }), h('span', { class: 'px-spec-card-title' }, 'Spec from concept')),
        h('span', { class: 'px-muted px-spec-card-sub' },
          "Turns the project's concept into its specification in six steps: vision, architecture, use cases, check, roadmap and design."),
        h('div', { class: 'px-spec-field' },
          h('span', { class: 'px-spec-field-label' }, "Concept files, from the project's files"),
          h('div', { class: 'px-spec-filter' }, icon('magnifying-glass', { size: 14, cls: 'px-spec-filter-icon' }),
            h('input', { class: 'input px-spec-filter-input', placeholder: 'Filter files' })),
          h('div', { class: 'px-spec-files' }, FILES.map((f) => h('button', { class: ['px-spec-file', form.files[f] && 'is-on'],
            onClick: () => { form.files[f] = !form.files[f]; rr(); } },
            icon(form.files[f] ? 'check-square' : 'square', { fill: !!form.files[f], size: 16, color: form.files[f] ? 'var(--px-accent)' : 'var(--px-text-faint)' }),
            h('span', { class: 'px-spec-mono' }, f))))),
        h('div', { class: 'px-spec-go' },
          h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: o.busy || !chosenFiles.length,
            onClick: () => ctx.go('spec', 'running') }, icon('play'), 'Start spec from concept'),
          h('span', { class: 'px-spec-command' }, chosenFiles.length ? '/spec-from-concept ' + chosenFiles.join(' ') : 'Choose at least one file')))
    ];
  }

  /* ── a run and its held steps ───────────────────────────────────────────────────────────────────── */

  function runHead(v, ctx, info) {
    const rs = { running: 'running', 'held-points': 'held', 'held-table': 'held', 'held-comparison': 'held' }[v] || 'done';
    return h('div', { class: 'px-spec-run-head' },
      h('div', { class: 'px-spec-path' },
        info.path.map((t, i, a) => h('span', { class: 'px-spec-path-seg' },
          h('span', { class: i === a.length - 1 ? 'px-text' : 'px-muted' }, t),
          i < a.length - 1 ? h('span', { class: 'px-faint' }, '›') : null)),
        h('span', { class: 'px-spec-path-st', style: { color: RST[rs][3] } }, runIcon(rs), RST[rs][4])),
      h('div', { class: 'px-spec-meta' },
        h('span', { class: 'px-nowrap' }, info.meta),
        link({ class: 'px-nowrap', style: 'cursor:pointer', onClick: () => ctx.go('chat') }, 'Show the turn in Chat')));
  }

  function pointsView(ctx) {
    const rr = () => ctx.rerender();
    const empty = POINTS.filter((_, i) => !answer.calls[i] && !String(answer.answers[i]).trim()).length;
    return h('div', { class: 'px-spec-block', style: 'max-width:820px' },
      waits(1, 'Open points', 'The concept leaves four points open. Answer what you can; Your call leaves a point to the agent.'),
      POINTS.map(([text], i) => {
        const yours = !!answer.calls[i];
        return h('div', { class: 'px-spec-point px-rule-fade' },
          h('span', { class: 'px-spec-point-n' }, (i + 1) + '.'),
          h('div', { class: 'px-spec-point-main' },
            h('span', { class: 'px-spec-point-q' }, text),
            h('div', { class: 'px-spec-point-row' },
              yours ? h('div', { class: 'px-spec-agent' }, 'Left to the agent')
                : h('input', { class: 'input px-spec-point-input', value: answer.answers[i], placeholder: 'Your answer',
                  onInput: (e) => { answer.answers[i] = e.target.value; } , onChange: rr }),
              h('button', { class: ['btn btn-secondary px-spec-call', yours && 'is-on'], onClick: () => { answer.calls[i] = !yours; rr(); } },
                icon(yours ? 'check-circle' : 'robot', { fill: yours }), 'Your call'))));
      }),
      h('div', { class: 'px-spec-actions' },
        h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: empty > 0 }, 'Answer'),
        h('span', { class: 'px-spec-note', style: { color: empty ? 'var(--px-warning)' : 'var(--px-text-muted)' } },
          empty ? (empty === 1 ? '1 point has no answer: answer it or choose Your call.' : empty + ' points have no answer: answer them or choose Your call.')
            : 'Your answers go to the skill; the run carries on.')));
  }

  function comparisonView(ctx) {
    const rr = () => ctx.rerender();
    const chooseBtn = (o, i, compact) => (answer.chosen == null
      ? h('button', { class: o[1] ? 'btn btn-primary' : 'btn btn-secondary', style: compact ? 'font-size:12px;padding:3px 10px' : 'font-size:12.5px;padding:4px 12px',
          onClick: () => { answer.chosen = i; rr(); } }, 'Choose')
      : answer.chosen === i ? h('span', { class: 'px-spec-chosen' }, icon('check-circle'), 'Chosen') : null);
    const cell = (c) => [levelTag(c[0]), h('span', { class: 'px-spec-fact' }, segs(c[1])), c[3] ? unverified() : null, h('span', { class: 'px-spec-ev' }, c[2])];
    const table = h('div', { class: 'px-scroll', style: 'overflow-x:auto;overflow-y:hidden' },
      h('table', { class: 'table px-spec-compare' },
        h('thead', null, h('tr', null,
          h('th', { style: 'width:128px' }, 'Option'),
          CRIT.map((c, j) => h('th', { class: j === DECIDES && 'is-decides' }, c, j === DECIDES ? [' ', icon('seal-check', { style: 'vertical-align:-1px' })] : null)),
          h('th', { style: 'width:84px' }))),
        h('tbody', null, OPTS.map((o, i) => h('tr', { class: o[1] && 'is-rec' },
          h('td', null, h('div', { class: 'px-spec-opt' }, h('span', { class: 'px-spec-opt-name' }, o[0]),
            o[1] ? h('span', { class: 'tag tag-accent px-spec-rec-tag' }, 'recommended') : null)),
          o[2].map((c) => h('td', null, h('div', { class: 'px-spec-cell' }, cell(c)))),
          h('td', { style: 'text-align:right' }, chooseBtn(o, i, false)))))));
    const cards = h('div', { class: 'px-spec-cards' }, OPTS.map((o, i) => h('div', { class: ['px-spec-optcard', o[1] && 'is-rec'] },
      h('div', { class: 'px-spec-optcard-head' }, h('span', { class: 'px-spec-opt-name', style: 'flex:1;min-width:0' }, o[0]),
        o[1] ? h('span', { class: 'tag tag-accent px-spec-rec-tag' }, 'recommended') : null, chooseBtn(o, i, true)),
      o[2].map((c, j) => h('div', { class: 'px-spec-optcard-row px-rule-fade' },
        h('span', { class: j === DECIDES ? 'px-spec-decides' : 'px-muted' }, CRIT[j]),
        h('div', { class: 'px-spec-cell' }, h('span', { class: 'px-spec-cell-top' }, levelTag(c[0]), c[3] ? unverified() : null),
          h('span', { class: 'px-spec-fact' }, segs(c[1])), h('span', { class: 'px-spec-ev' }, c[2])))))));
    return h('div', { class: 'px-spec-block' },
      waits(5, 'Comparison', ['Three options for ', h('span', { class: 'px-mono12 px-text' }, 'v1.1'), ' — Features in the spec, against seven criteria.']),
      h('div', { class: 'px-spec-recbox' },
        h('div', { class: 'px-spec-recline' }, icon('seal-check', { size: 15, color: 'var(--px-accent-text)', style: 'position:relative;top:2px' }),
          h('span', null, h('span', { style: 'font-weight:500' }, 'Recommended: B — the clean design.'), ' Decided by ',
            h('span', { class: 'px-spec-decides' }, 'Contracts and access'), ': B settles the configuration contract now; A and C would change it again in v2.')),
        h('div', { class: 'px-spec-recline px-muted' }, h('span'),
          h('span', null, 'What the others do better: ', h('span', { class: 'px-text' }, 'A'), ' is smaller, quicker to review and easiest to undo; ',
            h('span', { class: 'px-text' }, 'C'), ' changes no contract now and takes less of your time.'))),
      ctx.compact ? cards : table,
      h('div', { class: 'px-spec-rationale' },
        h('label', null, 'Rationale ', h('span', { class: 'px-faint' }, '— optional, sent with your choice')),
        h('input', { class: 'input px-spec-input', placeholder: 'Why this option' })),
      answer.chosen == null ? null : h('div', { class: 'px-spec-chosen-line' },
        icon('check-circle', { fill: true, size: 15, color: 'var(--px-success)' }),
        'Chosen: ' + OPTS[answer.chosen][0] + ' — sent to the skill with your rationale.'));
  }

  function tableView(ctx) {
    const rr = () => ctx.rerender();
    const rows = TABLE.map(([id, q, opts, rec, reason]) => {
      const sel = answer.table[id] != null ? answer.table[id] : rec >= 0 ? rec : null;
      return { id, q, opts, rec, reason, sel, changed: rec >= 0 && sel !== rec };
    });
    const missing = rows.filter((r) => r.rec < 0);
    const unanswered = rows.filter((r) => r.sel == null);
    const changedN = rows.filter((r) => r.changed).length;
    const chips = (r) => h('div', { class: 'px-spec-chips' }, r.opts.map((label, k) => h('button', {
      class: ['px-spec-chip', r.sel === k && 'is-on'], onClick: () => { answer.table[r.id] = k; rr(); } },
      r.sel === k ? icon('check', { size: 12 }) : null, label,
      k === r.rec ? icon('seal-check', { size: 13, cls: 'px-spec-chip-rec', title: 'Recommended' }) : null)));
    const rationale = (r) => (r.changed ? h('input', { class: 'input px-spec-row-why', placeholder: 'Rationale for the change (optional)',
      value: r.id === 'D-033' ? 'One fixed port is easier to bookmark.' : '' }) : null);
    const changedTag = (r) => (r.changed ? h('span', { class: 'tag tag-outline px-spec-rec-tag' }, 'changed') : null);
    const reasonCell = (r) => (r.rec >= 0 ? [h('span', { class: 'px-text' }, r.opts[r.rec]), ' — ', r.reason] : r.reason);
    const wide = h('table', { class: 'table px-spec-dtable' },
      h('thead', null, h('tr', null, h('th', { style: 'width:236px' }, 'Decision'), h('th', null, 'Options'), h('th', { style: 'width:30%' }, 'Recommendation'))),
      h('tbody', null, rows.map((r) => h('tr', { class: r.rec < 0 && 'is-norec' },
        h('td', null, h('div', { class: 'px-spec-dq' }, h('span', { class: 'px-spec-dq-id' }, h('span', { class: 'px-spec-id' }, r.id), changedTag(r)),
          h('span', { class: 'px-spec-dq-q' }, r.q))),
        h('td', null, h('div', { class: 'px-spec-dopts' }, chips(r), rationale(r))),
        h('td', { class: ['px-spec-dreason', r.rec < 0 && 'is-warn'] }, reasonCell(r))))));
    const narrow = h('div', { class: 'px-spec-cards' }, rows.map((r) => h('div', { class: ['px-spec-dcard', r.rec < 0 && 'is-norec'] },
      h('span', { class: 'px-spec-dq-id' }, h('span', { class: 'px-spec-id' }, r.id), h('span', { class: 'px-spec-dq-q', style: 'flex:1;min-width:0' }, r.q), changedTag(r)),
      chips(r), rationale(r),
      h('span', { class: ['px-spec-dreason', r.rec < 0 && 'is-warn'], style: 'font-size:12px' }, r.reason))));
    const blocked = missing.length && unanswered.length;
    return h('div', { class: 'px-spec-block' },
      waits(2, 'Five decisions for the architecture', 'Each row starts on its recommended option. Change any row, then Answer; the rows are in Decisions too.'),
      ctx.compact ? narrow : wide,
      h('div', { class: 'px-spec-actions' },
        h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', disabled: missing.length > 0,
          title: missing.length ? 'Unavailable while a row has no recommendation' : null }, 'Accept all'),
        h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: unanswered.length > 0 }, 'Answer'),
        h('span', { class: 'px-spec-note', style: { color: blocked ? 'var(--px-warning)' : 'var(--px-text-muted)', flex: '1 1 260px' } },
          blocked ? 'Accept all is unavailable: ' + missing.map((r) => r.id).join(', ') + ' has no recommendation. Choose one of its options to Answer.'
            : changedN ? changedN + ' row changed from its recommendation. Answer sends every row to the skill.' : 'Answer sends every row to the skill.')));
  }

  /* ── an ended run, and the empty states ─────────────────────────────────────────────────────────── */

  function outputs(rows, ctx) {
    return rows.map(([ic, kind, ref, note, btn, to]) => h('div', { class: 'px-spec-out px-rule-fade' },
      icon(ic, { size: 15, color: 'var(--px-text-muted)' }),
      h('span', { class: 'px-muted' }, kind),
      h('span', { class: 'px-spec-out-ref' }, h('span', { class: 'px-spec-mono px-nowrap' }, ref), note ? h('span', { class: 'px-muted px-nowrap', style: 'font-size:12.5px' }, note) : null),
      h('button', { class: 'btn btn-secondary px-spec-out-btn', onClick: () => ctx.go(to[0], to[1]) }, btn)));
  }

  function endedOptions(ctx) {
    return h('div', { class: 'px-spec-block', style: 'max-width:820px;gap:12px' },
      h('div', { class: 'px-spec-ended' }, icon('check-circle', { fill: true, size: 18, color: 'var(--px-success)' }),
        h('span', { class: 'px-spec-title px-nowrap' }, 'Chosen: B — the clean design'),
        h('span', { class: 'tag tag-accent px-spec-rec-tag' }, 'recommended'),
        h('span', { class: 'px-muted px-nowrap', style: 'font-size:12.5px' }, 'by you at 14:09')),
      outputs([
        ['file-md', 'Design document', 'specification/implementation/v1.1-design.md', '', 'Open in Documents', ['documents', 'doc']],
        ['git-commit', 'Commit', '7c2e1a9', 'Design options for v1.1: B — the clean design', 'Open in Commits', ['commits', 'commit']]
      ], ctx));
  }

  function endedConcept(ctx, busy) {
    const docs = [['VISION.md', 'the vision'], ['ARCHITECTURE.md', 'with D-031 … D-035'], ['UX.md', 'the screens and use cases'],
      ['ROADMAP.md', 'v0 in nine phases'], ['design/brief.md', 'the brief for Claude Design']];
    return h('div', { class: 'px-spec-block', style: 'max-width:820px;gap:12px' },
      h('div', { class: 'px-spec-ended' }, icon('check-circle', { fill: true, size: 18, color: 'var(--px-success)' }),
        h('span', { class: 'px-spec-title px-nowrap' }, 'The specification is written'),
        h('span', { class: 'px-muted px-nowrap', style: 'font-size:12.5px' }, 'six steps, finished at 15:48')),
      outputs(docs.map(([f, note]) => ['file-md', 'Document', 'specification/' + f, note, 'Open in Documents', ['documents', 'doc']])
        .concat([['git-commit', 'Commit', 'e4b81c0', 'Specification from stoa-concept.md', 'Open in Commits', ['commits', 'commit']]]), ctx),
      h('div', { class: 'px-spec-next' },
        h('span', { class: 'px-section-label' }, 'Next'),
        h('div', { class: 'px-spec-next-row' },
          h('span', { class: 'px-spec-mono px-nowrap', style: 'font-size:14px' }, '/ship-phase v0.1'),
          h('span', { class: 'px-muted px-nowrap' }, 'the first phase on the roadmap, v0.1 — the static page'),
          h('span', { style: 'flex:1' }),
          h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', disabled: busy, onClick: () => ctx.go('chat') },
            icon('paper-plane-tilt'), 'Send to the chat'))));
  }

  function emptyRuns(ctx) {
    return PX.empty({
      icon: 'list-numbers', title: 'No spec runs yet', maxWidth: 560,
      body: ['Start one with ', h('span', { class: 'px-text' }, 'Design options'), ', for a single design question, or ',
        h('span', { class: 'px-text' }, 'Spec from concept'), ", to write the specification from the project's concept."],
      actions: [
        h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('spec', 'start') }, icon('scales'), 'Design options'),
        h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('spec', 'start') }, icon('list-numbers'), 'Spec from concept')
      ]
    });
  }

  function noPipeline(ctx) {
    return PX.empty({
      icon: 'package', title: "The pipeline isn't installed in stoa", maxWidth: 560,
      body: 'Design options and Spec from concept are skills of the delivery pipeline. Install it from the Pipeline panel, then start a run here.',
      actions: [h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('pipeline', 'not-installed') },
        icon('package'), 'Open Pipeline')]
    });
  }

  /* ── the panel ──────────────────────────────────────────────────────────────────────────────────── */

  function render(v0, ctx) {
    if (shown !== v0) { shown = v0; resetAnswer(); }
    const v = v0 === 'start-busy' ? 'start' : v0;
    const runningish = ['running', 'held-points', 'held-table', 'held-comparison'].includes(v);
    const busy = !!ctx.chatBusy || runningish || v0 === 'start-busy';
    const noPipe = v === 'no-pipeline';
    const sfcRun = ['running', 'held-points', 'held-table', 'ended-concept'].includes(v);
    const doRun = ['held-comparison', 'ended-options'].includes(v);
    const info = sfcRun
      ? { path: ['spec-from-concept', 'stoa-concept.md'], steps: sfcSteps(v),
          meta: v === 'ended-concept' ? 'started 14:20 · finished 15:48' : 'started 14:20 · run 2026-12-06-1420' }
      : { path: ['design-options', 'v1.1 — Features in the spec'], steps: doSteps(v),
          meta: v === 'ended-options' ? 'started 13:58 · finished 14:11' : 'started 13:58 · run 2026-12-06-1358' };
    const o = {
      busy, selKey: sfcRun ? 'sfc' : doRun ? 'do11' : null,
      starts: [['Design options', 'scales'], ['Spec from concept', 'list-numbers']],
      startOff: busy || noPipe,
      startTitle: noPipe ? 'Needs the pipeline' : busy ? 'Available when the chat turn ends' : null,
      startNote: noPipe ? 'Needs the pipeline, from the Pipeline panel.' : busy ? 'Available when the chat turn ends.' : ''
    };
    let body;
    if (v === 'start') body = startView(ctx, o);
    else if (v === 'empty') body = emptyRuns(ctx);
    else if (noPipe) body = noPipeline(ctx);
    else {
      body = [
        h('div', { class: 'px-spec-block', style: 'gap:20px' }, runHead(v, ctx, info), PX.steps(info.steps, { compact: ctx.compact, busy, go: ctx.go })),
        v === 'held-points' ? pointsView(ctx) : null,
        v === 'held-comparison' ? comparisonView(ctx) : null,
        v === 'held-table' ? tableView(ctx) : null,
        v === 'ended-options' ? endedOptions(ctx) : null,
        v === 'ended-concept' ? endedConcept(ctx, busy) : null
      ];
    }
    const title = v === 'start' ? 'start a run' : sfcRun || doRun ? info.path.join(' › ') : '';
    return h('div', { class: ['px-spec', ctx.compact && 'is-compact'] },
      ctx.compact ? null : side(v, ctx, o),
      h('div', { class: 'px-spec-main' },
        ctx.compact ? h('div', { class: 'px-toolbar px-spec-bar' },
          h('span', { style: 'font-weight:500' }, 'Spec'),
          h('span', { class: 'px-spec-bar-title' }, title),
          o.starts.map(([label, ic]) => h('button', { class: 'btn btn-ghost px-spec-bar-btn', disabled: o.startOff, title: label,
            onClick: () => ctx.go('spec', 'start') }, icon(ic, { size: 15 })))) : null,
        h('div', { class: 'px-spec-scroll px-scroll' }, h('div', { class: 'px-spec-content' }, body))));
  }

  PX.registerPanel({
    id: 'spec', label: 'Spec', icon: 'file-text', noun: 'spec runs',
    error: 'tracking/runs/2026-12-06-1420/events.jsonl, line 9: not valid JSON (Unterminated string: column 61)',
    states: [['start', 'Start'], ['start-busy', 'Start — chat turn running'], ['running', 'Run — running'],
      ['held-points', 'Held — open points'], ['held-comparison', 'Held — comparison'], ['held-table', 'Held — decision table'],
      ['ended-options', 'Ended — design options'], ['ended-concept', 'Ended — spec from concept'],
      ['empty', 'No run yet'], ['no-pipeline', 'Pipeline not installed'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

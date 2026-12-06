/* Praxora — the Decisions panel (handoff §8 Decisions; PraxoraDecisions.dc.html): the open queue (one
 * click on an option chooses it and collapses the card), the record form with its validation state, the
 * history, and the empty queue. The second handoff (design_handoff_praxora_v0_18) marks the recommended
 * option with its reason, and a question that is a row of a decision table links to the table in Spec.
 * Sample data only (v0.1); the shell draws Loading and Error.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  // The rows of the decision table that spec-from-concept asks at its Architecture step (UC-39); they are
  // in the queue too, and link to the table in Spec. [id, question, options, recommended index, reason]
  const TABLE_ROWS = [
    ['D-031', 'The language and its version', ['Python 3.12, uv', 'Python 3.13, uv', 'Node 22, pnpm'], 0, 'stoa-concept.md names a Python CLI; 3.12 is the newest with every library it lists.'],
    ['D-032', 'The framework', ['FastAPI', 'Starlette', 'Flask'], 0, 'The concept asks for a typed HTTP API and a WebSocket; FastAPI has both.'],
    ['D-033', 'The network and the port', ['127.0.0.1, a free port', '127.0.0.1:8417', '0.0.0.0, a free port'], 0, 'Local only, and a free port never collides with another app.'],
    ['D-034', 'Logins and tokens', ['A launch token', 'No login', 'A password'], 0, 'One user on one machine; the token stops other local apps from calling stoa.'],
    ['D-035', 'The storage engine', ['SQLite', 'JSON files', 'PostgreSQL'], -1, "No recommendation yet: the concept doesn't say how much data a project keeps."]
  ].map(([id, question, opts, rec, reason], i) => ({
    id, from: 'asked by spec-from-concept, step Architecture', fromIcon: 'list-numbers', when: '14:32', doc: 'specification/ARCHITECTURE.md',
    question, context: '', noRec: rec < 0 ? reason : '',
    table: 'Row ' + (i + 1) + ' of 5 of a decision table · spec-from-concept › Architecture',
    options: opts.map((label, k) => [label, '', k === rec, k === rec ? reason : ''])
  }));
  // options: [label, description, recommended, the recommendation's reason]
  const QUEUE = TABLE_ROWS.concat([
    {
      id: 'D-021', from: 'asked by the agent in Chat', fromIcon: 'chat-circle-text', when: '14:09', doc: 'specification/ARCHITECTURE.md',
      question: 'Which watcher backend should the file tree use?',
      context: 'ProjectWatcher needs a source of change events for the project folder. The turn waits for this answer before writing the pending set.',
      options: [
        ['watchfiles', 'Rust-backed; one dependency; notices a change within ~50 ms.', true, 'The only option that notices a change within a second on the 30k-file tree.'],
        ['Polling every 2 s', 'No dependency; up to 2 s late; reads the whole tree each pass.'],
        ['watchdog', 'Pure Python; larger API; slower on big trees.']
      ]
    },
    {
      id: 'D-022', from: 'asked during run 2026-12-05-0912 · PRAX-014 held', fromIcon: 'pulse', when: '13:52', doc: 'specification/UX.md',
      question: 'Should the update notice list files that .gitignore excludes?',
      context: 'Build output under dist/ changes on every test run and would fill the notice.',
      options: [
        ['No — leave ignored files out', 'The notice lists tracked and untracked files only.', true, 'Build output would fill the notice on every test run.'],
        ['Yes, in a collapsed group', 'Listed last, closed by default.']
      ]
    }
  ]);
  const HISTORY = [
    { id: 'D-020', status: 'Decided', who: 'you', date: 'Dec 2, 16:20', question: 'Which library renders unified diffs?', options: ['diff2html', 'jsdiff and our own renderer', 'Monaco diff editor'], chosen: 0, rationale: 'Unified view only, no editor, and it works as a plain script with no build step.', links: [['file-md', 'specification/ARCHITECTURE.md#diffs'], ['chat-circle-text', 'session · Decide the diff library'], ['signpost', 'supersedes D-014']] },
    { id: 'D-019', status: 'Decided', who: 'the agent', date: 'Dec 1, 10:42', question: 'Where are project permission rules kept?', options: ['.claude/settings.local.json', '.claude/settings.json'], chosen: 0, rationale: 'Claude Code reads it, and it is not committed, so rules stay with this machine.', links: [['file-md', 'specification/SPEC.md#permissions']] },
    { id: 'D-014', status: 'Superseded by D-020', who: 'you', date: 'Nov 20, 11:05', question: 'Which library renders unified diffs?', options: ['diff2html', 'jsdiff and our own renderer'], chosen: 1, rationale: 'Fewer bytes; we only need unified diffs.', links: [['file-md', 'specification/ARCHITECTURE.md#diffs']], superseded: true },
    { id: 'D-012', status: 'Decided', who: 'you', date: 'Nov 18, 09:30', question: 'One theme or two for v0?', options: ['One dark theme, tokens named for a second', 'Light and dark from the start'], chosen: 0, rationale: 'Ship one theme well; naming the tokens keeps a light theme cheap later.', links: [['file-md', 'specification/UX.md#theme']] }
  ];
  const FORM_OPTIONS = ['watchfiles', 'Polling every 2 s', 'watchdog'];
  const FORM_LINKS = ['specification/ARCHITECTURE.md#watching-the-project', 'specification/issues/v0.7-files.md#prax-012'];

  // The options chosen in the queue (kept while the page lives): {D-021: 'watchfiles'}.
  const chosen = {};

  // An in-page link: an <a> without href (no underline, as in the mocks), reachable with the keyboard.
  const link = (props, ...kids) => h('a', Object.assign({
    role: 'link', tabindex: '0', onKeydown: (e) => { if (e.key === 'Enter') e.currentTarget.click(); }
  }, props), ...kids);

  /* ── the toolbar ────────────────────────────────────────────────────────────────────────────────── */

  function toolbar(view, ctx) {
    const isEmpty = view === 'empty';
    const open = QUEUE.filter((q) => !chosen[q.id]).length;
    const tabs = [['queue', 'Open queue', isEmpty || !open ? null : String(open)], ['history', 'History'], ['form', 'Record']];
    return h('div', { class: 'px-toolbar px-decisions-tabs' },
      tabs.map(([id, label, count]) => {
        const on = view === id || (id === 'queue' && isEmpty);
        return h('button', { class: ['px-decisions-tab', on && 'is-on'], onClick: () => ctx.go('decisions', id) },
          label,
          count ? h('span', { class: 'px-decisions-count' }, count) : null,
          h('span', { class: 'px-decisions-tab-bar' }));
      }),
      h('span', { style: 'flex:1' }),
      view === 'queue' ? h('span', { class: 'px-decisions-live' }, h('span', { class: 'px-decisions-live-dot px-pulse' }), 'Live') : null);
  }

  /* ── the open queue ─────────────────────────────────────────────────────────────────────────────── */

  function openCard(q, ctx) {
    return h('div', { class: 'px-decisions-card' },
      h('div', { class: 'px-decisions-meta' },
        h('span', { class: 'px-decisions-id' }, q.id),
        h('span', { class: 'px-decisions-from' }, icon(q.fromIcon), q.from),
        h('span', null, q.when),
        h('span', { class: 'px-decisions-from' }, icon('file-md'),
          link({ class: 'px-decisions-doc', onClick: () => ctx.go('documents', 'doc') }, q.doc))),
      q.table ? h('div', { class: 'px-decisions-table-line' },
        h('span', { class: 'px-decisions-table-name' }, icon('table', { size: 14, color: 'var(--px-text-muted)' }), q.table),
        link({ class: 'px-nowrap', style: 'cursor:pointer', onClick: () => ctx.go('spec', 'held-table') }, 'Open the table in Spec →')) : null,
      h('div', { class: 'px-decisions-q' },
        h('div', { class: 'px-decisions-question' }, q.question),
        q.context ? h('div', { class: 'px-decisions-context' }, q.context) : null,
        q.noRec ? h('div', { class: 'px-decisions-norec' }, icon('seal-question', { size: 14 }), q.noRec) : null),
      h('div', { class: 'px-decisions-rationale' },
        h('label', null, 'Rationale ', h('span', { class: 'px-faint' }, '— optional, sent with your choice')),
        h('input', { class: 'input px-decisions-rationale-input', placeholder: 'Why this option' })),
      h('div', { class: 'px-decisions-options' },
        q.options.map(([label, desc, rec, reason]) => h('button', {
          class: 'px-decisions-option',
          onClick: () => { chosen[q.id] = label; ctx.rerender(); }
        },
          h('span', { class: 'px-decisions-option-text' },
            h('span', { class: 'px-decisions-option-line' },
              h('span', { class: 'px-decisions-option-label' }, label),
              rec ? h('span', { class: 'tag tag-accent px-decisions-suggest' }, 'recommended') : null),
            desc ? h('span', { class: 'px-decisions-option-desc' }, desc) : null,
            rec && reason ? h('span', { class: 'px-decisions-reason' }, icon('seal-check', { size: 13 }), h('span', null, reason)) : null),
          h('span', { class: 'px-decisions-choose' }, 'Choose')))));
  }

  function decidedLine(q) {
    return h('div', { class: 'px-decisions-decided' },
      icon('check-circle', { fill: true, size: 16, color: 'var(--px-success)' }),
      h('span', { class: 'px-decisions-id px-decisions-id-12' }, q.id),
      h('span', null, q.question),
      h('span', { class: 'px-muted' }, '→ ' + chosen[q.id]),
      h('span', { style: 'flex:1' }),
      h('span', { class: 'px-decisions-decided-by' }, 'decided by you · sent to the agent'));
  }

  function queueView(ctx) {
    return h('div', { class: 'px-decisions-page px-decisions-queue' },
      QUEUE.map((q) => (chosen[q.id] ? decidedLine(q) : openCard(q, ctx))));
  }

  function emptyView(ctx) {
    return PX.empty({
      icon: 'signpost',
      title: 'No open questions',
      body: 'When the agent asks for a decision — in Chat or during a run — it appears here as it is asked.',
      actions: [
        h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('decisions', 'history') }, 'See the history'),
        h('button', { class: 'btn btn-ghost px-nowrap', style: 'font-size:13px;padding:6px 10px', onClick: () => ctx.go('decisions', 'form') }, 'Record a decision')
      ]
    });
  }

  /* ── the record form ────────────────────────────────────────────────────────────────────────────── */

  function removable(value, title, mono) {
    return h('div', { class: 'px-decisions-row' },
      h('input', { class: ['input', mono ? 'px-decisions-input-mono' : 'px-decisions-input'], value }),
      h('button', { class: 'btn btn-secondary btn-icon px-decisions-remove', title, 'aria-label': title }, icon('x')));
  }

  function formView(ctx) {
    return h('div', { class: 'px-decisions-page px-decisions-form' },
      h('div', { class: 'px-decisions-form-head' },
        h('div', { class: 'px-decisions-form-title' }, 'Record a decision'),
        h('div', { class: 'px-decisions-form-source' }, "From Claude's message at 14:11 in ",
          link({ onClick: () => ctx.go('chat') }, 'File tree: notice outside changes'), '. Fields marked * are required.')),
      h('div', { class: 'field' },
        h('label', null, 'Question *'),
        h('input', { class: 'input px-decisions-input', value: 'Which file watcher does the tree use?' })),
      h('div', { class: 'px-decisions-group' },
        h('label', { class: 'px-decisions-field-label' }, 'Options *'),
        FORM_OPTIONS.map((o) => removable(o, 'Remove option')),
        h('div', null, h('button', { class: 'btn btn-ghost px-decisions-add' }, icon('plus'), 'Add option'))),
      h('div', { class: 'px-decisions-invalid' },
        h('label', { class: 'px-decisions-invalid-label' }, 'Chosen option *'),
        FORM_OPTIONS.map((o) => h('label', { class: 'radio px-decisions-radio' },
          h('input', { type: 'radio', name: 'px-decisions-chosen' }), h('span', { class: 'dot' }), o)),
        h('div', { class: 'px-decisions-invalid-msg' }, icon('warning-circle', { size: 14 }), 'Chosen option is empty — pick one of the options.')),
      h('div', { class: 'field' },
        h('label', null, 'Rationale'),
        h('textarea', { class: 'input px-decisions-textarea' },
          'Notices changes within 50 ms and costs one dependency; polling was slower on the 30k-file test tree.')),
      h('div', { class: 'px-decisions-group' },
        h('label', { class: 'px-decisions-field-label' }, 'Links'),
        FORM_LINKS.map((l) => removable(l, 'Remove link', true)),
        h('div', null, h('button', { class: 'btn btn-ghost px-decisions-add' }, icon('plus'), 'Add link'))),
      h('div', { class: 'px-decisions-submit' },
        h('button', { class: 'btn btn-primary px-decisions-record' }, 'Record decision'),
        h('button', { class: 'btn btn-secondary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('decisions', 'queue') }, 'Cancel'),
        h('span', { class: 'px-decisions-submit-msg' }, '1 required field is empty: Chosen option.')));
  }

  /* ── the history ────────────────────────────────────────────────────────────────────────────────── */

  function linkTarget(iconName, ctx) {
    if (iconName === 'file-md') return () => ctx.go('documents', 'doc');
    if (iconName === 'chat-circle-text') return () => ctx.go('chat');
    return null;
  }

  function historyEntry(e, ctx) {
    return h('div', { class: ['px-decisions-entry', e.superseded && 'is-superseded'] },
      h('div', { class: 'px-decisions-entry-side' },
        h('span', { class: 'px-decisions-id' }, e.id),
        h('span', { class: ['px-decisions-status', e.superseded && 'is-superseded'] },
          icon(e.superseded ? 'arrow-bend-down-right' : 'check-circle'), e.status),
        h('span', null, 'by ' + e.who),
        h('span', { class: 'px-faint' }, e.date)),
      h('div', { class: 'px-decisions-entry-main' },
        h('div', { class: 'px-decisions-entry-q' }, e.question),
        h('div', { class: 'px-decisions-chips' }, e.options.map((label, i) => h('span', { class: ['px-decisions-chip', i === e.chosen && 'is-chosen'] },
          i === e.chosen ? icon('check', { size: 12 }) : null, label))),
        h('div', { class: 'px-decisions-entry-why' }, e.rationale),
        h('div', { class: 'px-decisions-links' }, e.links.map(([ic, t]) => link({ class: 'px-decisions-link', onClick: linkTarget(ic, ctx) },
          icon(ic, { size: 12 }), t)))));
  }

  function historyView(ctx) {
    const seg = (label, on) => h('label', { class: 'seg-opt px-decisions-seg-opt' },
      h('input', { type: 'radio', name: 'px-decisions-hst', checked: on }), label);
    return h('div', { class: 'px-decisions-page px-decisions-history' },
      h('div', { class: 'px-decisions-filters' },
        h('div', { class: 'px-decisions-select' },
          h('select', { class: 'input', 'aria-label': 'Document' },
            h('option', null, 'All documents'), h('option', null, 'specification/ARCHITECTURE.md'), h('option', null, 'specification/UX.md')),
          icon('caret-down', { cls: 'px-decisions-select-caret' })),
        h('div', { class: 'seg' }, seg('All', true), seg('Decided'), seg('Superseded')),
        h('span', { class: 'px-decisions-total' }, '21 decisions')),
      HISTORY.map((e) => historyEntry(e, ctx)));
  }

  function render(view, ctx) {
    let body;
    if (view === 'form') body = formView(ctx);
    else if (view === 'history') body = historyView(ctx);
    else if (view === 'empty') body = emptyView(ctx);
    else body = queueView(ctx);
    return h('div', { class: ['px-decisions', ctx.compact && 'is-compact'] },
      toolbar(view, ctx),
      h('div', { class: 'px-decisions-scroll px-scroll' }, body));
  }

  PX.registerPanel({
    id: 'decisions', label: 'Decisions', icon: 'signpost', noun: 'decisions',
    error: "tracking/decisions.jsonl, line 14: not valid JSON (Expecting ',' delimiter: column 88)",
    states: [['queue', 'Open queue'], ['form', 'Record form'], ['history', 'History'], ['empty', 'Queue empty'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

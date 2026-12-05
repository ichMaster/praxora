/* Praxora — the Documents panel (handoff §7 Documents; PraxoraDocuments.dc.html): the nav column with the
 * Groups | By roadmap phase switch, the title search and Recent; a rendered document; a roadmap phase as
 * three document columns; the empty state. Sample data only (v0.1); the shell draws Loading and Error.
 * The rendered Markdown and the highlighted code are static samples built from elements: markdown-it and
 * highlight.js arrive in a later phase.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  const GROUPS = [
    ['Specification', ['SPEC.md', 'UX.md', 'ARCHITECTURE.md', 'ROADMAP.md']],
    ['Issues', ['v0.1 — Shell', 'v0.2 — Projects', 'v0.3 — Chat', 'v0.4 — Chat tools', 'v0.5 — Terminal', 'v0.6 — Commits', 'v0.7 — Files']],
    ['Execution reports', 6],
    ['Reviews', 5],
    ['Release notes', 6],
    ['Project guides', 3]
  ];
  const RECENT = [
    { title: 'v0.7 — Files · Issues', when: '14:02' },
    { title: 'v0.6 — Commits · Review', when: 'yesterday' },
    { title: 'UX.md', when: 'yesterday' }
  ];
  const RESULTS = [
    ['v0.6 — Commits · ', 'Review', '', 'Reviews'],
    ['v0.5 — Terminal · ', 'Review', '', 'Reviews'],
    ['v0.4 — Chat tools · ', 'Review', '', 'Reviews'],
    ['', 'Review', ' checklist', 'Project guides'],
    ['How a phase is ', 'review', 'ed', 'Project guides']
  ];
  const PHASES = [
    ['v0.1 — Shell', 'Completed'], ['v0.2 — Projects', 'Completed'], ['v0.3 — Chat', 'Completed'], ['v0.4 — Chat tools', 'Completed'],
    ['v0.5 — Terminal', 'Completed'], ['v0.6 — Commits', 'Completed'], ['v0.7 — Files', 'In progress'], ['v0.8 — Documents', 'Planned'], ['v0.9 — Run', 'Planned']
  ];
  const ISSUES = [
    ['PRAX-010', 'Open folders one at a time', '1', 'Merged'],
    ['PRAX-011', 'Render Markdown with a source toggle', '1', 'Merged'],
    ['PRAX-012', 'Update notice for outside changes', '2', 'In execution'],
    ['PRAX-013', 'Binary and too-large files', '2', 'Sent back'],
    ['PRAX-014', 'Open in VS Code', '2', 'Planned']
  ];
  const EXEC = [['PRAX-010', 'Merged', '1'], ['PRAX-011', 'Merged', '1'], ['PRAX-012', 'Running', '2'], ['PRAX-013', 'Sent back', '1']];

  // The groups open in the nav (kept while the page lives; only groups with titles in the sample open).
  const openGroups = new Set(['Issues']);

  /* ── the nav column ─────────────────────────────────────────────────────────────────────────────── */

  function modeSwitch(view, ctx) {
    const byPhase = view === 'phase';
    const opt = (label, on, to) => h('label', { class: 'seg-opt px-documents-seg-opt' },
      h('input', { type: 'radio', name: 'px-documents-mode', checked: on, onChange: () => ctx.go('documents', to) }), label);
    return h('div', { class: 'seg px-documents-seg' },
      opt('Groups', !byPhase, 'doc'),
      opt('By roadmap phase', byPhase, 'phase'));
  }

  function search(view, ctx) {
    const active = view === 'search';
    return h('div', { class: 'px-documents-search' },
      icon('magnifying-glass', { cls: 'px-documents-search-icon' }),
      active
        ? [h('input', { class: 'input px-documents-search-input is-active', value: 'review', 'aria-label': 'Search titles' }),
          h('i', { class: 'ph ph-x-circle px-documents-search-clear', title: 'Clear the search', role: 'button', tabindex: '0', onClick: () => ctx.go('documents', 'doc') })]
        : h('input', { class: 'input px-documents-search-input', placeholder: 'Search titles' }));
  }

  function groupsList(isEmpty, ctx) {
    return [
      h('div', { class: 'px-documents-block' },
        h('div', { class: 'px-documents-label' }, 'Recent'),
        (isEmpty ? [] : RECENT).map((r) => h('div', { class: 'px-documents-recent' },
          icon('clock-counter-clockwise', { cls: 'px-documents-recent-icon' }),
          h('span', { class: 'px-ellipsis' }, r.title),
          h('span', { class: 'px-documents-recent-when' }, r.when)))),
      h('div', { class: 'px-documents-block' },
        GROUPS.map(([name, docs]) => {
          const titles = Array.isArray(docs) ? docs : [];
          const canOpen = !isEmpty && titles.length > 0;
          const open = canOpen && openGroups.has(name);
          const toggle = () => { if (open) openGroups.delete(name); else openGroups.add(name); ctx.rerender(); };
          return [
            h('div', { class: ['px-documents-group', canOpen && 'is-openable'], onClick: canOpen ? toggle : null },
              icon(open ? 'caret-down' : 'caret-right', { cls: 'px-documents-caret' }),
              h('span', { class: 'px-documents-group-name' }, name),
              h('span', { class: 'px-documents-count' }, isEmpty ? '0' : String(titles.length || docs))),
            open ? titles.map((t) => h('div', { class: ['px-documents-doc', t === 'v0.7 — Files' && 'is-selected'] },
              icon('file-md', { cls: 'px-documents-doc-icon' }),
              h('span', { class: 'px-ellipsis', style: 'flex:1' }, t))) : null
          ];
        }))
    ];
  }

  function resultsList() {
    return h('div', { class: 'px-documents-block' },
      h('div', { class: 'px-documents-match-head' }, '5 titles match ', h('span', { class: 'px-documents-match-q' }, 'review')),
      RESULTS.map(([pre, match, post, group]) => h('div', { class: 'px-documents-result' },
        h('span', null, pre, h('span', { class: 'px-documents-match' }, match), post),
        h('span', { class: 'px-documents-result-group' }, group))));
  }

  function phasesList() {
    return h('div', { class: 'px-documents-block' },
      h('div', { class: 'px-documents-label' }, 'v0 — The page'),
      PHASES.map(([name, status]) => {
        const dot = status === 'Completed' ? 'var(--px-success)' : status === 'In progress' ? 'var(--px-accent)' : 'transparent';
        const ring = status === 'Planned' ? 'var(--px-text-faint)' : 'transparent';
        return h('div', { class: ['px-documents-phase', name.startsWith('v0.7') && 'is-selected'] },
          h('span', { class: 'px-documents-dot', style: { background: dot, borderColor: ring } }),
          h('span', { class: 'px-nowrap' }, name),
          h('span', { class: 'px-documents-count' }, status));
      }));
  }

  function nav(view, ctx) {
    const isEmpty = view === 'empty';
    let list;
    if (view === 'search') list = resultsList();
    else if (view === 'phase') list = phasesList();
    else list = groupsList(isEmpty, ctx);
    return h('div', { class: 'px-side px-documents-nav' },
      h('div', { class: 'px-documents-nav-top' },
        modeSwitch(view, ctx),
        view !== 'phase' ? search(view, ctx) : null),
      h('div', { class: 'px-documents-nav-list px-scroll' }, list));
  }

  /* ── the document ───────────────────────────────────────────────────────────────────────────────── */

  const code = (text, cls) => h('code', { class: cls || 'px-documents-code' }, text);
  const hl = (kind, text) => h('span', { class: 'px-documents-hl-' + kind }, text);
  const bullet = (...kids) => h('div', { class: 'px-documents-bullet' }, h('span', { class: 'px-muted' }, '•'), h('span', null, kids));

  function documentBody() {
    return h('div', { class: 'px-documents-md' },
      h('h1', null, 'v0.7 — Files: issues'),
      h('p', { class: 'px-muted' }, 'Five issues, executed on ', code('trial/v0.7'),
        ' in two waves. Each is done when its acceptance checks pass and the review signs it off.'),
      h('table', { class: 'table px-documents-table' },
        h('thead', null, h('tr', null, ['Issue', 'Title', 'Wave', 'Status'].map((t) => h('th', null, t)))),
        h('tbody', null, ISSUES.map(([id, title, wave, status]) => h('tr', null,
          h('td', { class: 'px-documents-td-id' }, id), h('td', null, title), h('td', null, wave), h('td', null, status))))),
      h('h2', null, 'PRAX-012 — Update notice for outside changes'),
      h('p', null, 'When the project changes — through the agent or outside Praxora — the header shows a notice. Opened, it lists the changed files and the git changes. ',
        h('strong', null, 'Nothing on screen changes until the owner presses Update.')),
      h('h3', null, 'Acceptance'),
      h('div', { class: 'px-documents-bullets' },
        bullet('A file written in a terminal appears in the notice, marked ', h('em', null, 'made outside Praxora'), '.'),
        bullet('The open file is listed first.'),
        bullet('Until Update, the tree, the open file and the history keep what they show.')),
      h('div', { class: 'px-documents-codeblock px-scroll' },
        hl('k', 'def'), ' ', hl('f', 'test_notice_lists_outside_change'), '(client, project):\n',
        '    project.write(', hl('s', '"README.md"'), ', ', hl('s', '"changed outside"'), ')\n',
        '    ', hl('k', 'assert'), ' client.get(', hl('s', '"/pending"'), ').json()[', hl('s', '"files"'), '][', hl('n', '0'), '][',
        hl('s', '"origin"'), '] == ', hl('s', '"outside"')));
  }

  function documentView(ctx) {
    const wide = !ctx.compact;
    return h('div', { class: 'px-documents-main' },
      h('div', { class: 'px-toolbar px-documents-toolbar' },
        h('span', { class: 'px-documents-path px-ellipsis' }, h('span', { class: 'px-muted' }, 'specification/issues/'), 'v0.7-files.md'),
        wide ? h('span', { class: 'px-documents-meta' }, 'Issues · changed 14:02') : null,
        h('span', { style: 'flex:1' }),
        h('button', { class: 'btn btn-secondary px-documents-files-btn', title: 'Show in Files', onClick: () => ctx.go('files', 'markdown') },
          icon('folder-simple'), wide ? h('span', null, 'Show in Files') : null)),
      h('div', { class: 'px-documents-scroll px-scroll' }, documentBody()));
  }

  /* ── a roadmap phase as three columns ───────────────────────────────────────────────────────────── */

  function card(iconName, title, path, body, missing) {
    return h('div', { class: ['px-documents-card', missing && 'is-missing'] },
      h('div', { class: 'px-documents-card-head' },
        icon(iconName, { cls: 'px-documents-card-icon' }),
        h('span', { class: 'px-documents-card-title' }, title),
        h('span', { style: 'flex:1' }),
        h('span', { class: 'px-documents-card-path px-ellipsis' }, path)),
      body);
  }

  function phaseView() {
    const issues = h('div', { class: 'px-documents-card-body px-scroll' },
      h('div', { class: 'px-documents-card-h1' }, 'v0.7 — Files: issues'),
      h('p', { class: 'px-muted' }, 'Five issues in two waves.'),
      h('div', { class: 'px-documents-card-issues' }, ISSUES.map(([id, title]) => h('div', { class: 'px-documents-card-issue' },
        h('span', { class: 'px-documents-card-id' }, id), h('span', null, title)))),
      h('div', { class: 'px-documents-card-h2' }, 'PRAX-012 — Update notice'),
      h('p', null, 'When the project changes, the header shows a notice. Nothing on screen changes until the owner presses Update.'));
    const report = h('div', { class: 'px-documents-card-body px-scroll' },
      h('div', { class: 'px-documents-card-h1' }, 'Execution report — v0.7'),
      h('p', { class: 'px-muted' }, 'Run 2026-12-05-0912 · wave 2 of 2 under way'),
      h('table', { class: 'table px-documents-card-table' },
        h('thead', null, h('tr', null, ['Issue', 'Result', 'Tries'].map((t) => h('th', null, t)))),
        h('tbody', null, EXEC.map(([id, result, tries]) => h('tr', null,
          h('td', { class: 'px-documents-card-td-id' }, id), h('td', null, result), h('td', null, tries))))),
      h('p', null, 'PRAX-012 was sent back once: ', code('test_update_applies_pending_changes', 'px-documents-code-sm'), ' failed on the first attempt.'));
    const review = h('div', { class: 'px-documents-card-missing' },
      h('div', { class: 'px-documents-card-missing-title' }, 'Not written yet'),
      h('div', { class: 'px-documents-card-missing-body' }, "The review is written after the phase's issues are executed. It will open here once that file exists."));
    return h('div', { class: 'px-documents-main' },
      h('div', { class: 'px-toolbar px-documents-phase-bar' },
        h('span', { class: 'px-documents-phase-title' }, 'v0.7 — Files'),
        h('span', { class: 'tag tag-accent px-documents-tag' }, 'In progress'),
        h('span', { class: 'px-documents-meta' }, '2 of 3 documents written')),
      // Wide: the three columns fill the height and each card scrolls. Compact: the cards stack, each as
      // tall as its document (at least 260px), and the stack scrolls.
      h('div', { class: 'px-documents-cols-wrap px-scroll' },
        h('div', { class: 'px-documents-cols px-scroll' },
          card('list-checks', 'Issues', 'issues/v0.7-files.md', issues),
          card('clipboard-text', 'Execution report', 'reports/v0.7-files-execution.md', report),
          card('seal-check', 'Review', 'reviews/v0.7-files-review.md', review, true))));
  }

  function emptyView(ctx) {
    return h('div', { class: 'px-documents-empty' },
      PX.empty({
        icon: 'book-open-text', maxWidth: 620, // the mock's 540px content box inside the 40px side padding
        title: 'No documents in specification/ yet',
        body: 'Praxora groups the Markdown documents it finds there — specification, issues, execution reports, reviews, release notes — and the project guides. Ask the agent in Chat to write the specification first.',
        actions: [h('button', { class: 'btn btn-primary px-nowrap', style: 'font-size:13px', onClick: () => ctx.go('chat') }, icon('chat-circle-text'), 'Go to Chat')]
      }));
  }

  function render(view, ctx) {
    const wide = !ctx.compact;
    let main;
    if (view === 'phase') main = phaseView();
    else if (view === 'empty') main = emptyView(ctx);
    else main = documentView(ctx);
    return h('div', { class: ['px-documents', ctx.compact && 'is-compact'] },
      wide ? nav(view, ctx) : null,
      main);
  }

  PX.registerPanel({
    id: 'documents', label: 'Documents', icon: 'book-open-text', noun: 'documents',
    error: 'UnicodeDecodeError: specification/ISSUES-v0.6.md is not UTF-8 (byte 0xe9 at position 2041)',
    states: [['doc', 'Groups + document'], ['phase', 'By roadmap phase'], ['search', 'Search'], ['empty', 'No documents'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

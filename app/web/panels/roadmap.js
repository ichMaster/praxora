/* Praxora — the Roadmap panel (handoff §9 Roadmap; PraxoraRoadmap.dc.html): the released-phases bar, the
 * current version's phase table with its artifact links and a status-line mismatch, the later versions as
 * collapsed rows, and the empty state. Sample data only (v0.1); the shell draws Loading and Error.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  // [name, status, status line, [issues, report, review] written?, tag, issue count, mismatch note]
  const PHASES = [
    ['v0.1 — Shell', 'Completed', 'Completed — released as v0.1.0.', [1, 1, 1], 'v0.1.0', 4],
    ['v0.2 — Projects', 'Completed', 'Completed — released as v0.2.0.', [1, 1, 1], 'v0.2.0', 3],
    ['v0.3 — Chat', 'Completed', 'Completed — released as v0.3.1.', [1, 1, 1], 'v0.3.1', 6],
    ['v0.4 — Chat tools', 'Completed', 'Completed — released as v0.4.0.', [1, 1, 1], 'v0.4.0', 5],
    ['v0.5 — Terminal', 'In progress', 'In progress — review pending.', [1, 1, 1], 'v0.5.0', 4, 'Says In progress, but the review and the release tag v0.5.0 exist.'],
    ['v0.6 — Commits', 'Completed', 'Completed — released as v0.6.2.', [1, 1, 1], 'v0.6.2', 5],
    ['v0.7 — Files', 'In progress', 'In progress — PRAX-010 and PRAX-011 merged; PRAX-012 in execution.', [1, 1, 0], '', 5],
    ['v0.8 — Documents', 'Planned', 'Planned.', [0, 0, 0], '', '—'],
    ['v0.9 — Run', 'Planned', 'Planned.', [0, 0, 0], '', '—']
  ];
  const ART = ['specification/issues/', 'specification/reports/', 'specification/reviews/'];
  const LATER = [
    ['v1 — Spec', 'The Spec panel: edit-free view of the specification with its history', 4],
    ['v2 — Validation', 'Acceptance checks per issue, run from the page', 5],
    ['v3 — Deploy', 'Deploy targets and their runs', 4],
    ['v4 — Projects', 'A project switcher inside the window', 3],
    ['v5 — Reviews', 'Review threads on issues and phases', 4],
    ['v6 — Releases', 'Release notes and tags from the roadmap', 3],
    ['v7 — Hardening', 'Performance, recovery, packaging', 8]
  ];
  const RELEASED = 6;
  const TOTAL = 40;

  // An in-page link: an <a> without href (no underline, as in the mocks), reachable with the keyboard.
  const link = (props, ...kids) => h('a', Object.assign({
    role: 'link', tabindex: '0', onKeydown: (e) => { if (e.key === 'Enter') e.currentTarget.click(); }
  }, props), ...kids);

  const dot = (status) => h('span', {
    class: 'px-roadmap-dot',
    style: {
      background: status === 'Completed' ? 'var(--px-success)' : status === 'In progress' ? 'var(--px-accent)' : 'transparent',
      borderColor: status === 'Planned' ? 'var(--px-text-faint)' : 'transparent'
    }
  });

  function toolbar(hasData, ctx) {
    return h('div', { class: 'px-toolbar px-roadmap-toolbar' },
      h('span', { class: 'px-roadmap-title' }, 'Roadmap'),
      ctx.compact ? null : h('span', { class: 'px-roadmap-path' }, 'specification/ROADMAP.md'),
      h('span', { style: 'flex:1' }),
      hasData ? h('span', { class: 'px-roadmap-released' },
        h('span', { class: 'px-muted' }, 'Phases released'),
        h('span', { class: 'px-roadmap-released-n' }, RELEASED + ' of ' + TOTAL),
        h('span', { class: 'px-roadmap-bar', title: RELEASED + ' of ' + TOTAL + ' phases released' },
          Array.from({ length: TOTAL }, (_, i) => h('span', {
            style: { background: i < RELEASED ? 'var(--px-success)' : i === RELEASED ? 'var(--px-accent)' : 'var(--px-border)' }
          })))) : null);
  }

  function phaseRow(p, ctx) {
    const [name, status, line, arts, tag, issues, warn] = p;
    return h('tr', { class: warn ? 'is-mismatch' : null },
      h('td', { class: 'px-nowrap' }, h('span', { class: 'px-roadmap-phase' },
        warn ? icon('warning', { fill: true, size: 14, color: 'var(--px-warning)' }) : null,
        name)),
      h('td', null, h('span', { class: ['px-roadmap-status', status === 'Planned' && 'is-planned'] }, dot(status), status)),
      h('td', { class: 'px-roadmap-line' },
        h('div', null, line),
        warn ? h('div', { class: 'px-roadmap-warn' }, warn) : null),
      arts.map((x, i) => h('td', { class: 'px-roadmap-art' }, x
        ? link({ class: 'px-roadmap-art-link', title: ART[i] + name.split(' ')[0] + '.md', onClick: () => ctx.go('documents', 'doc') }, icon('file-text', { size: 15 }))
        : h('span', { class: 'px-faint', title: 'Not written yet' }, '—'))),
      h('td', null, tag
        ? link({ class: 'px-roadmap-tag', title: 'Show the tag in Commits', onClick: () => ctx.go('commits', 'commit') }, icon('tag', { size: 12 }), tag)
        : h('span', { class: 'px-faint' }, '—')),
      h('td', { class: 'px-roadmap-count' }, String(issues)));
  }

  function table(ctx) {
    const th = (text, cls) => h('th', { class: cls || null }, text);
    return h('table', { class: 'table px-roadmap-table' },
      h('thead', null, h('tr', null,
        th('Phase', 'px-roadmap-w-phase'), th('Status', 'px-roadmap-w-status'), th('Status line'),
        th('Issues', 'px-roadmap-w-art'), th('Report', 'px-roadmap-w-art'), th('Review', 'px-roadmap-w-art'),
        th('Tag', 'px-roadmap-w-tag'), th('Issues', 'px-roadmap-w-count'))),
      h('tbody', null, PHASES.map((p) => phaseRow(p, ctx))));
  }

  function later() {
    return h('div', { class: 'px-roadmap-later' }, LATER.map(([name, scope, n]) => h('div', { class: 'px-roadmap-later-row' },
      icon('caret-right', { cls: 'px-roadmap-caret' }),
      h('span', { class: 'px-roadmap-later-name' }, name),
      h('span', { class: 'px-roadmap-status is-planned' }, dot('Planned'), 'Planned'),
      h('span', { class: 'px-roadmap-later-scope' }, scope),
      h('span', { class: 'px-roadmap-later-n' }, '0 of ' + n + ' phases'))));
  }

  function roadmapView(ctx) {
    return h('div', { class: 'px-roadmap-scroll px-scroll' },
      h('div', { class: 'px-roadmap-content' },
        h('div', { class: 'px-roadmap-version' },
          h('div', { class: 'px-roadmap-version-line' },
            h('span', { class: 'px-roadmap-version-name' }, 'v0 — The page'),
            h('span', { class: 'tag tag-accent px-roadmap-tag-status' }, 'In progress'),
            h('span', { class: 'px-roadmap-version-meta' }, '6 of 9 phases released · 32 issues')),
          h('div', { class: 'px-roadmap-version-status' },
            h('span', { class: 'px-faint' }, 'Status line:'), ' In progress — six phases released; v0.7 is under way on ',
            h('span', { class: 'px-roadmap-mono' }, 'trial/v0.7'), '.')),
        // Compact: the table and the later versions scroll sideways in their own box.
        h('div', { class: 'px-roadmap-wide px-scroll' },
          h('div', { class: 'px-roadmap-wide-in' }, table(ctx), later()))));
  }

  function emptyView() {
    return PX.empty({
      icon: 'map-trifold',
      title: 'No roadmap yet',
      body: ['Praxora reads the roadmap from ', h('span', { class: 'px-roadmap-mono px-text' }, 'specification/ROADMAP.md'),
        ", which doesn't exist in this project. Ask the agent in Chat to write it."]
    });
  }

  function render(view, ctx) {
    const hasData = view !== 'empty';
    return h('div', { class: ['px-roadmap', ctx.compact && 'is-compact'] },
      toolbar(hasData, ctx),
      hasData ? roadmapView(ctx) : emptyView());
  }

  PX.registerPanel({
    id: 'roadmap', label: 'Roadmap', icon: 'map-trifold', noun: 'the roadmap',
    error: "specification/ROADMAP.md has no version headings (expected '## v0 — …')",
    states: [['roadmap', 'Versions and phases'], ['empty', 'No roadmap'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

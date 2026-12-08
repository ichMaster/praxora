/* Praxora — the Terminal panel (handoff §6 Terminal; PraxoraTerminal.dc.html): the tab bar, the terminal
 * area, the exited-shell bar and the empty state. Sample data only (v0.1); the output is a static sample
 * drawn with the --ansi-* tokens (xterm.js arrives later). Compact (a side dock): no tab subtitles and an
 * icon-only New terminal button.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  // "{g}text{/}" → a green segment; "{*r}…{/}" bold red. Colours: g r y b m c (ANSI), d faint, t text.
  function ansi(s) {
    const out = [];
    const re = /\{(\*?)([a-z])\}([\s\S]*?)\{\/\}/g;
    let i = 0, m;
    while ((m = re.exec(s))) {
      if (m.index > i) out.push(s.slice(i, m.index));
      out.push(h('span', { class: ['px-terminal-' + m[2], m[1] && 'px-terminal-bold'] }, m[3]));
      i = re.lastIndex;
    }
    if (i < s.length) out.push(s.slice(i));
    return out;
  }

  const PROMPT = '{g}ada@stoa{/} {b}~/Projects/stoa{/} {m}(trial/v0.7){/} $ ';
  const MAIN = [
    PROMPT + 'uv run pytest tests/server -q',
    '{g}........................................................{/} [ 61%]',
    '{g}...............................{/}{r}F{/}{g}......{/}                    [100%]',
    '{r}=================================== FAILURES ==================================={/}',
    '{*r}____________________ test_update_applies_pending_changes _____________________{/}',
    '',
    '    def test_update_applies_pending_changes(client, project):',
    '        project.write("README.md", "changed outside")',
    '        client.post("/update")',
    '{*t}>       assert client.get("/tree").json() == snapshot_after{/}',
    '{*r}E       AssertionError: assert [Entry(name=\'README.md\', …)] == [Entry(…)]{/}',
    '',
    '{*r}tests/server/test_files.py{/}:88: AssertionError',
    '{c}=========================== short test summary info ============================{/}',
    '{r}FAILED{/} tests/server/test_files.py::{*t}test_update_applies_pending_changes{/}',
    '{r}1 failed{/}, {g}37 passed{/} in 4.38s',
    PROMPT + 'git status --short',
    ' {r}M{/} app/web/files.js',
    ' {r}M{/} app/web/header.css',
    '{r}??{/} app/web/update-notice.js',
    PROMPT + '{*t}█{/}'
  ];
  const WEB = [PROMPT.replace('~/Projects/stoa', '~/Projects/stoa/app/web') + '{*t}█{/}'];
  const SERVER = [
    PROMPT + 'uv run praxora --dev --port 8417',
    '{d}14:02:11{/} {g}INFO{/}     Praxora 0.7.0.dev3 — projects in ~/Projects',
    '{d}14:02:11{/} {g}INFO{/}     Uvicorn running on {*t}http://127.0.0.1:8417{/} (Press CTRL+C to quit)',
    '{d}14:02:12{/} {g}INFO{/}     GET /api/projects 200',
    '{d}14:02:15{/} {g}INFO{/}     WS /api/stoa/events [accepted]',
    '{d}14:06:40{/} {g}INFO{/}     POST /api/stoa/chat 202',
    '{d}14:07:02{/} {y}WARNING{/}  watcher: 3 changes pending (update notice raised)',
    '{d}14:09:17{/} {g}INFO{/}     POST /api/stoa/update 200',
    '^C{d}14:11:52{/} {g}INFO{/}     Shutting down',
    '{d}14:11:52{/} {g}INFO{/}     Finished server process [48213]',
    '',
    '{d}[process exited with code 130]{/}'
  ];
  const TABS = [
    { name: 'zsh', sub: '~/Projects/stoa', icon: 'terminal-window', lines: MAIN },
    { name: 'zsh', sub: 'app/web', icon: 'terminal-window', lines: WEB },
    { name: 'server', sub: 'exited', icon: 'power', exited: true, lines: SERVER }
  ];

  // The active tab is kept per state; another state resets it.
  const st = { view: null, tab: 0 };

  function tab(t, i, ctx, repaint) {
    const active = i === st.tab;
    return h('div', {
      class: ['px-terminal-tab', active && 'is-active', t.exited && 'is-exited'],
      onClick: active ? null : () => { st.tab = i; repaint(); }
    },
      icon(t.icon, { size: 14, cls: 'px-terminal-tab-icon' }),
      h('span', { class: 'px-nowrap' }, t.name),
      ctx.compact ? null : h('span', { class: 'px-terminal-tab-sub' }, t.sub),
      h('button', { class: 'px-terminal-tab-x', title: 'Close terminal', onClick: (e) => e.stopPropagation() }, icon('x', { size: 12 })),
      active ? h('span', { class: 'px-terminal-tab-mark' }) : null);
  }

  function render(view, ctx) {
    const v = view === 'exited' || view === 'empty' ? view : 'running';
    if (st.view !== v) { st.view = v; st.tab = v === 'exited' ? 2 : 0; }
    const root = h('div', { class: 'px-terminal' });
    const repaint = () => root.replaceChildren(...content(v, ctx, repaint).filter(Boolean));
    repaint();
    return root;
  }

  function content(v, ctx, repaint) {
    const isEmpty = v === 'empty';
    const cur = TABS[st.tab];
    return [
      h('div', { class: 'px-terminal-bar' },
        isEmpty ? null : TABS.map((t, i) => tab(t, i, ctx, repaint)),
        h('button', { class: 'btn btn-ghost px-terminal-new', title: 'New terminal' }, icon('plus'), ctx.compact ? null : h('span', null, 'New terminal'))),
      isEmpty ? null : h('div', { class: 'px-terminal-area px-scroll' },
        h('div', { class: 'px-terminal-out' }, cur.lines.map((l) => h('div', { class: 'px-terminal-line' }, ansi(l))))),
      !isEmpty && cur.exited ? h('div', { class: 'px-terminal-exited' },
        icon('power', { size: 16, color: 'var(--px-text-muted)' }),
        h('span', null, 'The shell has exited'),
        h('span', { class: 'px-terminal-exit-code' }, 'code 130 · 14:11:52'),
        h('span', { style: 'flex:1' }),
        h('button', { class: 'btn btn-secondary px-terminal-exit-btn' }, 'Close'),
        h('button', { class: 'btn btn-primary px-terminal-exit-btn' }, icon('plus'), 'New terminal')) : null,
      isEmpty ? h('div', { class: 'px-terminal-empty' },
        h('div', { class: 'px-terminal-empty-in' },
          icon('terminal-window', { size: 28, color: 'var(--px-text-muted)' }),
          h('div', { class: 'px-terminal-empty-title' }, 'No terminal open'),
          h('div', { class: 'px-muted' }, 'A new terminal starts your shell in ', h('span', { class: 'px-mono12 px-text' }, PX.state.project ? PX.tilde(PX.state.project.root) : '~/Projects/stoa'), '.'),
          h('div', { style: 'display:flex;margin-top:6px' }, h('button', { class: 'btn btn-primary', style: 'font-size:13px' }, icon('plus'), 'New terminal')))) : null
    ];
  }

  PX.registerPanel({
    id: 'terminal', label: 'Terminal', icon: 'terminal-window', noun: 'terminals',
    error: 'Could not start /bin/zsh: [Errno 2] No such file or directory',
    states: [['running', 'Terminals'], ['exited', 'Shell exited'], ['empty', 'No terminal'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

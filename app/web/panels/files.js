/* Praxora — the Files panel (handoff §3 Files; PraxoraFiles.dc.html): the project tree (one folder open at
 * a time) and the viewer — highlighted code, Markdown rendered or as source, a binary file, a deleted file.
 * Sample data only (v0.1). The highlighting and the rendered Markdown are static samples drawn with spans
 * and the --hl-* tokens; highlight.js and markdown-it replace them in later phases.
 * Compact (a side dock, or a narrow main area): the viewer only, with an icon-only VS Code button.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  /* ── sample files ──────────────────────────────────────────────────────────────────────────────── */

  const CHAT_PY = `"""Chat: one Claude Code session per project, streamed to the page."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient

from .billing import refuse_api_key_billing
from .events import Broadcaster, Event
from .permissions import PermissionBroker


@dataclass
class ChatSession:
    project_root: Path
    broadcaster: Broadcaster
    permissions: PermissionBroker
    session_id: str | None = None
    running: bool = False
    _history: list[Event] = field(default_factory=list)

    async def send(self, prompt: str) -> None:
        """Run one turn; the page shows each event as it arrives."""
        refuse_api_key_billing()  # raises before anything is sent
        if self.running:
            raise RuntimeError("a turn is already running")
        self.running = True
        options = ClaudeAgentOptions(
            cwd=self.project_root,
            resume=self.session_id,
            can_use_tool=self.permissions.ask,
        )
        try:
            async with ClaudeSDKClient(options=options) as client:
                await client.query(prompt)
                async for message in client.receive_response():
                    await self._publish(message)
        finally:
            self.running = False

    async def stop(self) -> None:
        await self.broadcaster.send(Event.stopped())

    async def _publish(self, message) -> None:
        event = Event.from_message(message)
        self._history.append(event)  # replayed after a reload (UC-04)
        await self.broadcaster.send(event)`;

  const ROADMAP_MD = `# Roadmap

Praxora's versions, each a set of phases. A phase is released when its
tag exists; its Status line says where it stands.

## v0 — The page

**Status:** In progress — six phases released; v0.7 is under way on \`trial/v0.7\`.

| Phase             | Scope                         | Status      |
|-------------------|-------------------------------|-------------|
| v0.5 — Terminal   | Tabs, colours, exited shells  | Completed   |
| v0.6 — Commits    | History, diffs, working tree  | Completed   |
| v0.7 — Files      | Tree, viewer, update notice   | In progress |
| v0.8 — Documents  | Groups, phases, search        | Planned     |
| v0.9 — Run        | Pipeline runs, live           | Planned     |

### v0.7 — Files

**Status:** In progress — PRAX-010 and PRAX-011 merged; PRAX-012 in execution.

- Issues: [specification/issues/v0.7-files.md](issues/v0.7-files.md)
- Done when a change made outside Praxora shows in the update notice,
  and nowhere else, until Update.

Check it with:

\`\`\`sh
uv run pytest tests/server -q   # 38 tests
\`\`\``;

  // A small Python tokenizer for the static sample (highlight.js arrives later). Token → class suffix.
  const KW = new Set('def class return if elif else for in while import from as with try except finally raise yield async await not and or is None True False lambda pass'.split(' '));
  function hl(line) {
    const out = [];
    const re = /(#.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(\b\d+(?:\.\d+)?\b)|(@?[A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)/g;
    let m;
    const push = (t, c) => { const l = out[out.length - 1]; if (l && l.c === c) l.t += t; else out.push({ t, c }); };
    while ((m = re.exec(line))) {
      if (m[1]) push(m[1], 'com');
      else if (m[2]) push(m[2], 'str');
      else if (m[3]) push(m[3], 'num');
      else if (m[4]) {
        const w = m[4], nx = line[re.lastIndex];
        push(w, w[0] === '@' ? 'fn' : KW.has(w) || w === 'self' ? 'kw' : nx === '(' ? 'fn' : /^[A-Z]/.test(w) ? 'type' : '');
      } else if (m[5]) push(m[5], '');
      else push(m[0], 'punct');
    }
    return out;
  }
  const tok = (t) => (t.c ? h('span', { class: 'px-files-hl-' + t.c }, t.t) : t.t);
  const mdClass = (t) => (/^#/.test(t) ? 'kw' : /^\|/.test(t) ? 'punct' : /^```/.test(t) ? 'com' : /^\*\*/.test(t) ? 'type' : /^- /.test(t) ? 'str' : '');

  /* ── the tree ──────────────────────────────────────────────────────────────────────────────────── */

  const F = (name, depth, kind, sel) => ({ name, depth, kind, sel: !!sel });
  const TREES = {
    code: [
      F('.claude', 0, 'dir'), F('app', 0, 'open'), F('server', 1, 'open'),
      F('__init__.py', 2, 'py'), F('billing.py', 2, 'py'), F('chat.py', 2, 'py', true), F('events.py', 2, 'py'), F('files.py', 2, 'py'), F('permissions.py', 2, 'py'), F('routes.py', 2, 'py'), F('tree.py', 2, 'py'), F('watch.py', 2, 'py'),
      F('web', 1, 'dir'), F('specification', 0, 'dir'), F('tests', 0, 'dir'), F('tracking', 0, 'dir'),
      F('.gitignore', 0, 'txt'), F('CLAUDE.md', 0, 'md'), F('pyproject.toml', 0, 'txt'), F('README.md', 0, 'md'), F('uv.lock', 0, 'txt')
    ],
    md: [
      F('.claude', 0, 'dir'), F('app', 0, 'dir'), F('specification', 0, 'open'),
      F('issues', 1, 'dir'), F('reports', 1, 'dir'), F('reviews', 1, 'dir'), F('release-notes', 1, 'dir'),
      F('ARCHITECTURE.md', 1, 'md'), F('ROADMAP.md', 1, 'md', true), F('SPEC.md', 1, 'md'), F('UX.md', 1, 'md'),
      F('tests', 0, 'dir'), F('tracking', 0, 'dir'), F('.gitignore', 0, 'txt'), F('CLAUDE.md', 0, 'md'), F('pyproject.toml', 0, 'txt'), F('README.md', 0, 'md'), F('uv.lock', 0, 'txt')
    ],
    binary: [
      F('.claude', 0, 'dir'), F('app', 0, 'dir'), F('docs', 0, 'open'), F('demo', 1, 'open'), F('stoa-walkthrough.mov', 2, 'bin', true), F('walkthrough.md', 2, 'md'),
      F('specification', 0, 'dir'), F('tests', 0, 'dir'), F('tracking', 0, 'dir'), F('CLAUDE.md', 0, 'md'), F('pyproject.toml', 0, 'txt'), F('README.md', 0, 'md')
    ],
    deleted: [
      F('.claude', 0, 'dir'), F('app', 0, 'open'), F('server', 1, 'dir'), F('web', 1, 'open'),
      F('assets', 2, 'dir'), F('chat.css', 2, 'css'), F('chat.js', 2, 'js'), F('files.js', 2, 'js'), F('header.css', 2, 'css'), F('index.html', 2, 'html'), F('main.js', 2, 'js'),
      F('specification', 0, 'dir'), F('tests', 0, 'dir'), F('tracking', 0, 'dir'), F('CLAUDE.md', 0, 'md'), F('README.md', 0, 'md')
    ]
  };
  // What a closed folder holds when it is opened in the tree (names from the mocks).
  const CHILDREN = {
    '.claude': [['settings.local.json', 'txt']],
    app: [['server', 'dir'], ['web', 'dir']],
    'app/server': ['__init__.py', 'billing.py', 'chat.py', 'events.py', 'files.py', 'permissions.py', 'routes.py', 'tree.py', 'watch.py'].map((n) => [n, 'py']),
    'app/web': [['assets', 'dir'], ['chat.css', 'css'], ['chat.js', 'js'], ['files.js', 'js'], ['header.css', 'css'], ['index.html', 'html'], ['main.js', 'js']],
    specification: [['issues', 'dir'], ['reports', 'dir'], ['reviews', 'dir'], ['release-notes', 'dir'], ['ARCHITECTURE.md', 'md'], ['ROADMAP.md', 'md'], ['SPEC.md', 'md'], ['UX.md', 'md']],
    docs: [['demo', 'dir']],
    'docs/demo': [['stoa-walkthrough.mov', 'bin'], ['walkthrough.md', 'md']],
    tests: [['server', 'dir']],
    'tests/server': [['test_files.py', 'py'], ['test_watch.py', 'py']],
    tracking: [['runs', 'dir'], ['decisions.jsonl', 'txt']]
  };
  // A file with a sample in the viewer opens it there.
  const FILE_VIEW = { 'app/server/chat.py': 'code', 'specification/ROADMAP.md': 'markdown', 'docs/demo/stoa-walkthrough.mov': 'binary' };
  const ICON = { dir: 'folder-simple', open: 'folder-open', py: 'file-py', md: 'file-md', txt: 'file-text', js: 'file-js', css: 'file-css', html: 'file-html', bin: 'file-video' };
  const isFolder = (k) => k === 'dir' || k === 'open';

  // The flat list of a state → nested nodes {name, path, kind, sel, children}.
  function parse(flat) {
    const roots = [];
    const stack = [];
    for (const e of flat) {
      const parent = e.depth ? stack[e.depth - 1] : null;
      const node = { name: e.name, path: parent ? parent.path + '/' + e.name : e.name, kind: e.kind, sel: e.sel, children: isFolder(e.kind) ? [] : null };
      (parent ? parent.children : roots).push(node);
      stack[e.depth] = node;
      stack.length = e.depth + 1;
    }
    return roots;
  }
  function childrenOf(node) {
    if (node.children && node.children.length) return node.children;
    return (CHILDREN[node.path] || []).map(([name, kind]) => ({ name, path: node.path + '/' + name, kind, sel: false, children: isFolder(kind) ? [] : null }));
  }
  function defaultOpen(flat) {
    let path = '';
    const stack = [];
    for (const e of flat) {
      stack[e.depth] = e.name; stack.length = e.depth + 1;
      if (e.kind === 'open') path = stack.join('/');
    }
    return path;
  }

  /* ── the panel ─────────────────────────────────────────────────────────────────────────────────── */

  const HEAD = {
    code: ['app/server/', 'chat.py', 'Python · 51 lines · 1.9 KB'],
    markdown: ['specification/', 'ROADMAP.md', 'Markdown · 33 lines'],
    source: ['specification/', 'ROADMAP.md', 'Markdown · 33 lines'],
    binary: ['docs/demo/', 'stoa-walkthrough.mov', '48.2 MB'],
    deleted: ['app/web/', 'legacy-tree.js', 'deleted']
  };
  const TREE_OF = { code: 'code', markdown: 'md', source: 'md', binary: 'binary', deleted: 'deleted' };

  // The open folder is kept per tree, so switching Rendered / Source keeps it; another state resets it.
  const st = { tree: null, open: '' };

  function treeRows(nodes, depth, ctx, out) {
    for (const n of nodes) {
      const folder = isFolder(n.kind);
      const open = folder && (st.open === n.path || st.open.startsWith(n.path + '/'));
      const onClick = folder
        ? () => { st.open = open ? n.path.split('/').slice(0, -1).join('/') : n.path; repaintTree(); }
        : FILE_VIEW[n.path] ? () => ctx.go('files', FILE_VIEW[n.path]) : null;
      out.push(h('div', {
        class: ['px-files-row', n.sel && 'is-selected', n.name.startsWith('.') && 'is-dot'],
        style: 'padding-left:' + (8 + depth * 14) + 'px',
        title: n.path,
        onClick
      },
        folder ? icon(open ? 'caret-down' : 'caret-right', { cls: 'px-files-caret' }) : h('span', { class: 'px-files-caret' }),
        icon(folder ? (open ? 'folder-open' : 'folder-simple') : ICON[n.kind], { cls: 'px-files-icon' }),
        h('span', { class: 'px-files-name' }, n.name)));
      if (open) treeRows(childrenOf(n), depth + 1, ctx, out);
    }
    return out;
  }

  let repaintTree = () => {};

  function tree(treeKey, ctx) {
    const nodes = parse(TREES[treeKey]);
    const list = h('div', { class: 'px-files-tree-list' });
    repaintTree = () => list.replaceChildren(...treeRows(nodes, 0, ctx, []));
    repaintTree();
    return h('div', { class: 'px-files-tree px-scroll' },
      h('div', { class: 'px-files-tree-head' }, 'stoa', h('span', { style: 'flex:1' }), h('span', { class: 'px-files-tree-root' }, '~/Projects/stoa')),
      list);
  }

  function toolbar(v, ctx) {
    const head = HEAD[v] || HEAD.code;
    const isMd = v === 'markdown' || v === 'source';
    const canOpen = v !== 'deleted' && v !== 'binary';
    const segOpt = (label, view) => h('label', { class: 'seg-opt px-files-seg-opt' },
      h('input', { type: 'radio', name: 'px-files-md', checked: v === view, onChange: () => ctx.go('files', view) }), label);
    return h('div', { class: 'px-files-bar', style: 'padding-left:' + (ctx.compact ? 14 : 20) + 'px' },
      h('span', { class: 'px-files-path' }, h('span', { class: 'px-muted' }, head[0]), h('span', null, head[1])),
      ctx.compact ? null : h('span', { class: 'px-files-meta' }, head[2]),
      h('span', { style: 'flex:1' }),
      isMd ? h('div', { class: 'seg', style: 'font-size:12px' }, segOpt('Rendered', 'markdown'), segOpt('Source', 'source')) : null,
      canOpen ? h('button', { class: 'btn btn-secondary px-files-vscode', title: 'Open in VS Code' },
        icon('arrow-square-out'), ctx.compact ? null : h('span', null, 'Open in VS Code')) : null);
  }

  function codeLines(text, lineFn) {
    return h('div', { class: 'px-files-code px-scroll' },
      text.split('\n').map((l, i) => h('div', { class: 'px-files-line' },
        h('span', { class: 'px-files-no' }, String(i + 1)), lineFn(l))));
  }

  const code = (t) => h('code', { class: 'px-files-icode' }, t);
  const bullet = (...kids) => h('div', { class: 'px-files-li' }, h('span', { class: 'px-muted' }, '•'), h('span', null, kids));

  function rendered() {
    const rows = [
      ['v0.5 — Terminal', 'Tabs, colours, exited shells', 'Completed'],
      ['v0.6 — Commits', 'History, diffs, working tree', 'Completed'],
      ['v0.7 — Files', 'Tree, viewer, update notice', 'In progress'],
      ['v0.8 — Documents', 'Groups, phases, search', 'Planned'],
      ['v0.9 — Run', 'Pipeline runs, live', 'Planned']
    ];
    return h('div', { class: 'px-files-md px-scroll' },
      h('div', { class: 'px-files-md-in' },
        h('h1', null, 'Roadmap'),
        h('p', { class: 'px-muted' }, "Praxora's versions, each a set of phases. A phase is released when its tag exists; its Status line says where it stands."),
        h('h2', null, 'v0 — The page'),
        h('p', null, h('strong', null, 'Status:'), ' In progress — six phases released; v0.7 is under way on ', code('trial/v0.7'), '.'),
        h('table', { class: 'table' },
          h('thead', null, h('tr', null, h('th', null, 'Phase'), h('th', null, 'Scope'), h('th', null, 'Status'))),
          h('tbody', null, rows.map((r) => h('tr', null, h('td', { style: 'white-space:nowrap' }, r[0]), h('td', null, r[1]), h('td', null, r[2]))))),
        h('h3', null, 'v0.7 — Files'),
        h('p', null, h('strong', null, 'Status:'), ' In progress — PRAX-010 and PRAX-011 merged; PRAX-012 in execution.'),
        h('div', { class: 'px-files-ul' },
          bullet('Issues: ', h('a', { class: 'px-files-link', title: 'specification/issues/v0.7-files.md' }, 'specification/issues/v0.7-files.md')),
          bullet('Done when a change made outside Praxora shows in the update notice, and nowhere else, until Update.')),
        h('p', { style: 'margin-top:6px' }, 'Check it with:'),
        h('div', { class: 'px-files-pre' },
          h('span', { class: 'px-files-hl-fn' }, 'uv'), ' run pytest tests/server ', h('span', { class: 'px-files-hl-kw' }, '-q'), ' ',
          h('span', { class: 'px-files-hl-com' }, '# 38 tests'))));
  }

  function notShown(iconName, ...kids) {
    return h('div', { class: 'px-files-note' }, h('div', { class: 'px-files-note-in' }, icon(iconName, { size: 30, color: 'var(--px-text-muted)' }), kids));
  }

  function viewer(v) {
    if (v === 'markdown') return rendered();
    if (v === 'source') return codeLines(ROADMAP_MD, (l) => h('span', { class: 'px-files-src' + (mdClass(l) ? ' px-files-hl-' + mdClass(l) : '') }, l));
    if (v === 'binary') {
      return notShown('file-dashed',
        h('div', { class: 'px-files-note-name' }, 'stoa-walkthrough.mov'),
        h('div', { class: 'px-muted' }, '48.2 MB · a binary file, so it is not shown here.'),
        h('div', { class: 'px-files-note-actions' }, h('button', { class: 'btn btn-primary', style: 'font-size:13px' }, icon('arrow-square-out'), 'Open in VS Code')));
    }
    if (v === 'deleted') {
      return notShown('file-x',
        h('div', { class: 'px-files-note-title' }, h('span', { class: 'px-files-note-name' }, 'app/web/legacy-tree.js'), ' no longer exists'),
        h('div', { class: 'px-muted', style: 'text-wrap:pretty' }, 'It was deleted outside Praxora and the deletion arrived with the last Update. Pick another file in the tree.'));
    }
    return codeLines(CHAT_PY, (l) => h('span', { class: 'px-files-src' }, hl(l).map(tok)));
  }

  // No file open (PRAX-020): the open project's Files before this panel reads its tree.
  function emptyView() {
    const name = PX.state.project ? PX.state.project.name : 'stoa';
    return h('div', { class: 'px-files' },
      h('div', { class: 'px-files-view' },
        notShown('folder-simple',
          h('div', { class: 'px-files-note-title' }, 'No file open'),
          h('div', { class: 'px-muted', style: 'text-wrap:pretty' }, 'The file tree of ' + name + ' is shown here in a later version of Praxora. Open its files in VS Code meanwhile.'))));
  }

  function render(view, ctx) {
    if (view === 'empty') return emptyView();
    const v = HEAD[view] ? view : 'code';
    const treeKey = TREE_OF[v];
    if (st.tree !== treeKey) { st.tree = treeKey; st.open = defaultOpen(TREES[treeKey]); }
    return h('div', { class: 'px-files' },
      ctx.compact ? null : tree(treeKey, ctx),
      h('div', { class: 'px-files-view' }, toolbar(v, ctx), viewer(v)));
  }

  PX.registerPanel({
    id: 'files', label: 'Files', icon: 'folder-simple', noun: 'the file tree',
    error: "PermissionError: [Errno 13] Permission denied: 'app/server/secrets'",
    states: [['code', 'Code file'], ['markdown', 'Markdown — rendered'], ['source', 'Markdown — source'], ['binary', 'Binary / too large'],
      ['deleted', 'Deleted file'], ['empty', 'No file open'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

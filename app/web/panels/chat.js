/* Praxora — the Chat panel (handoff §2 Chat: PraxoraChat.dc.html and PraxoraToolCard.dc.html).
 *
 * Column: toolbar 40 · conversation (anchored to the bottom) · prompt box; a todo column while a turn runs.
 *
 * From v0.6 (PRAX-023) the panel is the server's chat when a project is open and the query chose no sample
 * view: it connects to WS /ws/chat (CONTRACTS.md §The chat socket), shows the conversation the server sends,
 * streams the reply as it comes, rendered by PX.markdown, and sends the owner's message from the prompt box
 * (UC-03). Its state is the server's messages and nothing else; a reload or a dropped socket gets the whole
 * conversation again from the server's replay (UC-04).
 *
 * The sample states stay for the views the query picks (`?screen=chat&view=running` and the rest), until the
 * phase that builds what they show: tool cards and permissions v0.7; sessions, @ files and Stop v0.11; the
 * model and the context v0.12; commands and attachments v0.13; decisions v0.15. Their prompt box footer
 * carries the v0.11/v0.12 elements that are not in the handoff, built from its patterns: Attach, the model
 * and effort chips, the context meter, the / command list, attachments and dropping files. Their Markdown,
 * highlighted code and diffs are static samples drawn with spans.
 *
 * Every node is built with PX.h; text goes in as text nodes, and a reply only through PX.markdown.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  // UI state the static page keeps across re-renders: tool and agent cards opened or closed by the owner,
  // a prompt's answer, and the model and effort picked from their menus.
  const UI = { cards: {}, agents: {}, model: 'opus', effort: 'high' };

  /* ── Sample data (PraxoraChat.dc.html) ─────────────────────────────────────────────────────────── */

  const KW = new Set('def class return if elif else for in while import from as with try except finally raise yield async await not and or is None True False lambda pass'.split(' '));
  // A static Python highlighter for the sample code block (highlight.js replaces it later).
  function hl(line) {
    const out = [];
    const re = /(#.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)/g;
    let m;
    const push = (t, c) => { const l = out[out.length - 1]; if (l && l.c === c) l.t += t; else out.push({ t, c }); };
    while ((m = re.exec(line))) {
      if (m[1]) push(m[1], 'comment');
      else if (m[2]) push(m[2], 'string');
      else if (m[3]) push(m[3], 'number');
      else if (m[4]) {
        const w = m[4], nx = line[re.lastIndex];
        push(w, KW.has(w) ? 'keyword' : nx === '(' ? 'function' : /^[A-Z]/.test(w) ? 'type' : w === 'self' ? 'keyword' : '');
      } else if (m[5]) push(m[5], '');
      else push(m[0], 'punct');
    }
    return out;
  }

  const CODE = `class ProjectWatcher:
    def __init__(self, root: Path, notify: Callable[[Pending], None]):
        self.root = root
        self.pending = Pending()
        self._notify = notify

    async def run(self) -> None:
        async for changes in awatch(self.root, watch_filter=ignore_git):
            self.pending.add(changes)
            self._notify(self.pending)  # the header shows it; views keep theirs`;
  const EDIT_DIFF = `@@ -38,9 +38,14 @@ from .tree import Entry, ignore_git

-def list_tree(root: Path) -> list[Entry]:
-    return [Entry.from_path(p) for p in sorted(root.iterdir())]
+def list_tree(root: Path, snapshot: Snapshot) -> list[Entry]:
+    """Serve the snapshot taken at the last Update, never the live folder."""
+    return snapshot.entries(root)
+
+
+def take_snapshot(root: Path) -> Snapshot:
+    return Snapshot.read(root, ignore=ignore_git)


 class ProjectWatcher:`;
  const ROUTES_DIFF = `@@ -84,7 +84,8 @@ async def tree(request: Request) -> JSONResponse:
     project = request.app.state.project
-    entries = list_tree(project.root)
+    snapshot = project.snapshot  # replaced only by POST /update
+    entries = list_tree(project.root, snapshot)
     return JSONResponse([e.to_json() for e in entries])`;
  const PYTEST_LIVE = `........................................ [ 61%]
.........................`;
  const PYTEST_DONE = `...................................... [100%]
38 passed in 4.21s`;
  const SESSIONS = [
    ['Today 13:41', 'File tree: notice outside changes', true],
    ['Today 09:12', 'PRAX-011 — a reload keeps the running reply'],
    ['Yesterday 17:50', 'Execution report for v0.6'],
    ['Yesterday 11:03', 'Review v0.6 — Commits panel'],
    ['Dec 2', 'Decide the diff library: diff2html'],
    ['Dec 1', 'Split v0.7 into phases on the roadmap'],
    ['Nov 28', 'Terminal tabs on xterm.js']
  ];
  const MODE_LIST = [
    ['default', 'Default', 'Asks before each edit and each command.', 'shield-check'],
    ['accept', 'Accept edits', 'Edits apply without asking; commands still ask.', 'pencil-simple-line'],
    ['plan', 'Plan', 'Reads and plans; changes nothing.', 'compass'],
    ['bypass', 'Bypass permissions', 'Nothing asks. Confirmed first; the header shows it on every panel.', 'warning-octagon']
  ];
  const MODE_LABEL = { default: ['Default', 'shield-check'], accept: ['Accept edits', 'pencil-simple-line'], plan: ['Plan', 'compass'] };
  // v0.11: the model and effort menus.
  const MODELS = [
    ['default', 'Default', "The CLI's default for your plan", 'cube-transparent'],
    ['opus', 'Opus', 'Most capable; slower', 'cube'],
    ['sonnet', 'Sonnet', 'Fast and capable for most work', 'cube'],
    ['haiku', 'Haiku', 'Fastest; for small tasks', 'cube']
  ];
  // The last field is the effort level, drawn as 1–5 bars (0: the gauge icon).
  const EFFORTS = [
    ['default', 'Default', "The CLI's default", 0],
    ['low', 'Low', 'Answers quickly; thinks least', 1],
    ['medium', 'Medium', 'Balanced', 2],
    ['high', 'High', 'Thinks longer on hard steps', 3],
    ['xhigh', 'Extra high', 'Thinks longer still', 4],
    ['max', 'Max', 'Thinks the longest; slowest', 5]
  ];
  // v0.11: the context usage (tokens, in thousands) of the sample session.
  const CONTEXT_MAX = 200;
  const CONTEXT = [
    ['System prompt', 3.1, 'var(--color-accent-400)'],
    ['System tools', 11.8, 'var(--color-neutral-500)'],
    ['MCP tools', 2.4, 'var(--px-success)'],
    ['Memory files', 4.6, 'var(--px-warning)'],
    ['Messages', 62.3, 'var(--px-accent)']
  ];
  // v0.12: the / command list for "/re".
  const COMMANDS = [
    ['/review-and-fix-issues', 'Code-review a phase, fix the fix-now items, record them', 'skill · project'],
    ['/release-version', 'Bump the version, tag and push', 'skill · project'],
    ['/review', 'Review a pull request', 'built-in'],
    ['/resume-run', 'Resume a stopped pipeline run', 'command · user']
  ];
  const MENTIONS = [
    ['app/server/', '', 'chat', '.py', 'file-py'],
    ['app/web/', '', 'chat', '.js', 'file-js'],
    ['app/web/', '', 'chat', '.css', 'file-css'],
    ['tests/server/', 'test_', 'chat', '.py', 'file-py'],
    ['specification/issues/', 'PRAX-011-', 'chat', '-reload.md', 'file-md']
  ];
  const TODO = ['Add ProjectWatcher and the snapshot to files.py', 'Serve list_tree from the snapshot', 'Run the server tests', 'Pass the snapshot from routes.py', 'Write tests for the pending set'];

  const I = { read: 'file-text', grep: 'magnifying-glass', bash: 'terminal', edit: 'pencil-simple', write: 'file-plus' };
  const BASH_RULES = [
    { rule: 'Bash(uv run pytest:*)', where: '· this session', short: 'this session' },
    { rule: 'Bash(uv run pytest:*)', where: '· this project, in .claude/settings.local.json', short: 'this project' }
  ];
  const EDIT_RULES = [
    { rule: 'Edit(app/server/**)', where: '· this session', short: 'this session' },
    { rule: 'Edit(app/server/**)', where: '· this project, in .claude/settings.local.json', short: 'this project' }
  ];
  const tool = (id, ic, name, input, status, meta, x) => ({ tool: true, card: Object.assign({ id, icon: ic, name, input, status, meta }, x || {}) });
  const md = (paras, x) => Object.assign({ md: true, paras }, x || {});
  const agent = (id, title, kind, status, children, x) => Object.assign({ agent: true, id, title, kind, status, children }, x || {});

  // The conversation of each state, block by block (PraxoraChat renderVals → blocks()).
  function blocks(v) {
    const turn1 = [
      { user: true, time: '13:41', text: 'PRAX-012: the file tree should notice changes made outside Praxora, but nothing may refresh until I press Update. Start from app/server/files.py.' },
      md(["I'll read the tree code and the update rule first."], { head: true, time: '13:41' }),
      tool('t1', I.read, 'Read', 'app/server/files.py', 'done', '214 lines', { result: '    1  from __future__ import annotations\n    2  \n    3  from pathlib import Path\n  …\n   41  def list_tree(root: Path) -> list[Entry]:\n   42      return [Entry.from_path(p) for p in sorted(root.iterdir())]' }),
      tool('t2', I.grep, 'Grep', '"def list_tree|list_tree\\(" in app/', 'done', '3 matches', { result: 'app/server/files.py:41:  def list_tree(root: Path) -> list[Entry]:\napp/server/routes.py:88:      entries = list_tree(project.root)\napp/server/routes.py:131:     return list_tree(project.root / sub)' }),
      md(['The tree is rebuilt on every request in `list_tree()` and nothing watches the folder. I\'ll add a `ProjectWatcher` that only collects changes and raises the update notice, while [[app/server/files.py]] keeps serving the last snapshot until **Update** is pressed:']),
      { code: true, lang: 'python', lines: CODE.split('\n').map(hl) },
      tool('t3', I.edit, 'Edit', 'app/server/files.py', 'done', '', { open: true, diff: EDIT_DIFF, stat: true, add: '+7', del: '−2', answered: 'Allowed by you, once' }),
      { usage: 'in 9.8k · out 2.1k · cache read 148k · 1m 04s' }
    ];
    const ask2 = { user: true, time: '14:06', text: 'Run the server tests, and have two agents check the UX rule and every caller of list_tree in parallel.' };
    const lead = md(['Running the tests while two agents look at the spec and at the callers.'], { head: true, time: '14:06' });
    const agentUX = (status, kids, x) => agent('a1', 'Check the update rule in specification/UX.md', 'Explore', status, kids, x);
    const agentCallers = (status, kids, x) => agent('a2', 'Find every caller of list_tree and pass the snapshot', 'general-purpose', status, kids, x);
    const uxKids = (last) => [
      tool('a1a', I.read, 'Read', 'specification/UX.md', 'done', '0.1s'),
      tool('a1b', I.grep, 'Grep', '"nothing changes under" in specification/', 'done', '2 matches', { result: 'specification/UX.md:212: Nothing changes under the owner\'s eyes: a view keeps what it shows\nspecification/issues/PRAX-012.md:9: …until the owner presses Update.' }),
      tool('a1c', I.read, 'Read', 'specification/issues/PRAX-012.md', last, last === 'done' ? '0.1s' : '')
    ];
    const callerKids = (editStatus) => [
      tool('a2a', I.grep, 'Grep', '"list_tree\\(" in app/ tests/', 'done', '4 matches'),
      tool('a2b', I.read, 'Read', 'app/server/routes.py', 'done', '0.1s'),
      ...(editStatus ? [tool('a2c', I.edit, 'Edit', 'app/server/routes.py', editStatus, '', {
        diff: ROUTES_DIFF, stat: true, add: '+2', del: '−1',
        perm: { ask: 'Allow this edit?', detail: 'app/server/routes.py', rules: EDIT_RULES },
        answered: editStatus === 'done' ? 'Allowed by you · rule Edit(app/server/**) kept for this session' : ''
      })] : [])
    ];
    const ended = () => [...turn1, ask2, lead,
      tool('b1', I.bash, 'Bash', 'uv run pytest tests/server -q', 'done', '4.2s', { result: PYTEST_DONE, answered: 'Allowed by you · rule Bash(uv run pytest:*) kept for this session' }),
      agentUX('done', uxKids('done'), { time: '18s' }),
      agentCallers('done', callerKids('done'), { time: '26s' }),
      tool('b2', I.write, 'Write', 'specification/reports/v0.7-files-execution.md', 'done', '48 lines', { openDoc: true }),
      md([
        'Done. The tree now serves a snapshot, and nothing on screen moves until **Update**:',
        '- [[app/server/watch.py]] — new: `ProjectWatcher` and the pending set',
        '- [[app/server/files.py]] — `list_tree` reads the snapshot',
        '- [[app/server/routes.py]] — `POST /update` takes a new snapshot',
        'Tests: 38 passed. I chose `watchfiles` over polling for the watcher; that is worth recording.'
      ], { actions: true }),
      { usage: 'in 18.2k · out 4.9k · cache read 212k · 2m 31s' }
    ];

    if (v === 'running') return [...turn1, ask2, lead,
      tool('b1', I.bash, 'Bash', 'uv run pytest tests/server -q', 'running', '', { open: true, result: PYTEST_LIVE, answered: 'Allowed by you · rule Bash(uv run pytest:*) kept for this session' }),
      agentUX('running', uxKids('running'), { say: 'Reading the issue to compare its wording with UX.md…' }),
      agentCallers('running', callerKids(null), { say: 'Two callers in routes.py; preparing the edit…' }),
      md(['While those run: the watcher ignores `.git/`, so a `git status` from a terminal raises no notice by itself; a branch switch still does, through `HEAD`▍'])
    ];
    if (v === 'permission') return [...turn1, ask2, lead,
      tool('b1', I.bash, 'Bash', 'uv run pytest tests/server -q', 'waiting', '', { perm: { ask: 'Allow this command?', detail: 'runs in ~/Projects/stoa', cmd: 'uv run pytest tests/server -q', rules: BASH_RULES } }),
      agentUX('running', uxKids('running'), { open: false }),
      agentCallers('waiting', callerKids('waiting'))
    ];
    if (v === 'waiting') return [...turn1, ask2, lead,
      tool('b1', I.bash, 'Bash', 'uv run pytest tests/server -q', 'done', '4.2s', { result: PYTEST_DONE, answered: 'Allowed by you · rule Bash(uv run pytest:*) kept for this session' }),
      agentUX('done', uxKids('done'), { time: '18s' }),
      agentCallers('done', callerKids('done'), { time: '26s' }),
      md(['Tests pass and both agents agree the rule holds. One choice is yours before I write the pending set: `watchfiles` (Rust, one dependency) or polling the tree every two seconds (no dependency, slower to notice).']),
      { decision: true }
    ];
    if (v === 'ended' || v === 'drop') return ended();
    if (v === 'attachments') return [...ended(), {
      user: true, time: '14:12', text: "Here's the tree after the change — why doesn't the caret turn?",
      files: [{ kind: 'image', name: 'tree-caret.png', size: '412 KB' }, { kind: 'pdf', name: 'design-review.pdf', size: '2.1 MB' }]
    }];
    if (v === 'stopped') return [...turn1, ask2, lead,
      tool('b1', I.bash, 'Bash', 'uv run pytest tests/server -q', 'interrupted', '', { open: true, result: PYTEST_LIVE + '\n^C' }),
      agentUX('interrupted', uxKids('interrupted'), { open: false }),
      agentCallers('interrupted', callerKids(null), { open: false }),
      { stopped: true },
      { usage: 'in 11.0k · out 1.2k · cache read 160k · 0m 22s' }
    ];
    if (v === 'sdk-error') return [...turn1, ask2, lead,
      tool('b1', I.bash, 'Bash', 'uv run pytest tests/server -q', 'done', '4.2s', { result: PYTEST_DONE }),
      { error: true }
    ];
    if (v === 'refusal') return [...turn1, Object.assign({}, ask2, { notSent: true }), { refusal: true }];
    return turn1;
  }

  /* ── Conversation blocks ───────────────────────────────────────────────────────────────────────── */

  // Inline Markdown of the samples: `code`, [[path link]], **bold**, ▍ (the streaming caret).
  function segs(s, ctx) {
    const out = [];
    const re = /`([^`]+)`|\[\[([^\]]+)\]\]|\*\*([^*]+)\*\*|(▍)/g;
    let i = 0, m;
    while ((m = re.exec(s))) {
      if (m.index > i) out.push(s.slice(i, m.index));
      if (m[1]) out.push(h('code', { class: 'px-chat-icode' }, m[1]));
      else if (m[2]) out.push(h('a', { class: 'px-chat-path', title: 'Open in Files', tabindex: '0', onClick: () => ctx.go('files', 'code') }, m[2]));
      else if (m[3]) out.push(h('strong', { class: 'px-chat-b' }, m[3]));
      else out.push(h('span', { class: 'px-chat-caret px-caret' }));
      i = re.lastIndex;
    }
    if (i < s.length) out.push(s.slice(i));
    return out;
  }

  function attachChip(f, removable) {
    const big = f.kind === 'big';
    const lead = f.kind === 'image' ? thumb()
      : h('span', { class: 'px-chat-chip-icon' }, big ? icon('warning-circle', { size: 16, color: 'var(--px-danger)' }) : icon('file-pdf', { size: 18, color: 'var(--px-text-muted)' }));
    return h('span', { class: ['px-chat-att', big && 'is-big'], title: f.name },
      lead,
      h('span', { class: 'px-chat-att-name' }, f.name),
      h('span', { class: 'px-chat-att-size' }, f.size),
      removable ? h('button', { class: 'px-chat-att-x', title: 'Remove ' + f.name }, icon('x', { size: 11 })) : null);
  }
  // A miniature screenshot of the file tree, drawn with bars.
  function thumb() {
    const bars = [[5, 4, 11, false], [9, 7, 13, true], [13, 7, 9, false], [17, 4, 14, false], [21, 7, 8, false]];
    return h('span', { class: 'px-chat-thumb', 'aria-hidden': 'true' },
      bars.map(([top, left, w, on]) => h('span', { class: ['px-chat-thumb-bar', on && 'is-on'], style: `top:${top}px;left:${left}px;width:${w}px` })));
  }

  function userBlock(b) {
    return h('div', { class: 'px-chat-you' },
      h('div', { class: 'px-chat-who' }, 'You', h('span', { class: 'px-faint' }, b.time), b.notSent ? h('span', { class: 'px-chat-danger' }, 'not sent') : null),
      h('div', { class: 'px-chat-bubble' }, b.text),
      b.files ? h('div', { class: 'px-chat-atts' }, b.files.map((f) => attachChip(f, false))) : null);
  }

  function mdBlock(b, ctx) {
    return h('div', { class: 'px-chat-md' },
      b.head ? h('div', { class: 'px-chat-who px-chat-who-claude' }, h('span', { class: 'px-chat-claude' }, 'Claude'), h('span', { class: 'px-faint' }, b.time)) : null,
      b.paras.map((p) => p.startsWith('- ')
        ? h('div', { class: 'px-chat-li' }, h('span', { class: 'px-muted' }, '•'), h('span', null, segs(p.slice(2), ctx)))
        : h('div', { class: 'px-chat-p' }, segs(p, ctx))),
      b.actions ? h('div', { class: 'px-chat-actions' },
        h('button', { class: 'btn btn-ghost px-chat-record', onClick: () => ctx.go('decisions', 'form') }, icon('signpost'), 'Record decision')) : null);
  }

  function codeBlock(b) {
    return h('div', { class: 'px-chat-codeblock' },
      h('div', { class: 'px-chat-codehead' }, h('span', null, b.lang), h('span', { class: 'px-chat-copy' }, icon('copy'), 'Copy')),
      h('div', { class: 'px-chat-codebody px-scroll' },
        b.lines.map((ln) => h('div', { class: 'px-chat-codeline' }, ln.map((tk) => h('span', { class: tk.c ? 'px-chat-hl-' + tk.c : null }, tk.t))))));
  }

  function parseDiff(txt) {
    const out = [];
    let o = 0, n = 0;
    for (const raw of (txt || '').split('\n')) {
      const hm = raw.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      if (hm) { o = +hm[1]; n = +hm[2]; out.push({ k: 'hunk', o: '', n: '', sign: '', text: raw }); continue; }
      const s = raw[0], t = raw.slice(1);
      if (s === '+') out.push({ k: 'add', o: '', n: String(n++), sign: '+', text: t });
      else if (s === '-') out.push({ k: 'del', o: String(o++), n: '', sign: '−', text: t });
      else out.push({ k: 'ctx', o: String(o++), n: String(n++), sign: '', text: t });
    }
    return out;
  }

  const STATUS = {
    done: ['check', 'var(--px-success)'],
    running: ['circle-notch', 'var(--px-accent-text)', 'px-spin'],
    waiting: ['hand-palm', 'var(--px-warning)'],
    interrupted: ['prohibit', 'var(--px-warning)'],
    failed: ['x', 'var(--px-danger)'],
    denied: ['prohibit', 'var(--px-danger)']
  };
  function statusEl(status, text) {
    const st = STATUS[status] || STATUS.done;
    return h('span', { class: 'px-chat-status-s', style: 'color:' + st[1] }, icon(st[0], { size: 13, cls: st[2] }), text);
  }

  // A tool call card (PraxoraToolCard): the header toggles the body; a waiting card holds the permission prompt.
  function toolCard(c, ctx, key) {
    const st = UI.cards[key] || (UI.cards[key] = { open: null, answer: null });
    const open = st.open != null ? st.open : !!c.open;
    const ans = st.answer;
    const waiting = c.status === 'waiting' && !ans;
    const status = ans ? (ans.deny ? 'denied' : 'running') : c.status;
    const sText = waiting ? 'waiting for you' : ans ? (ans.deny ? 'denied' : 'running') : (c.status === 'interrupted' ? 'interrupted' : c.meta || '');
    const answered = ans ? ans.text : c.answered;
    const deny = ans ? ans.deny : c.answeredDeny;
    let el = null;
    const redraw = () => { const next = toolCard(c, ctx, key); el.replaceWith(next); };
    const answer = (a) => { st.answer = a; redraw(); };

    const head = h('div', { class: 'px-chat-tool-head', onClick: () => { st.open = !open; redraw(); } },
      icon(open ? 'caret-down' : 'caret-right', { cls: 'px-chat-tool-caret' }),
      icon(c.icon, { size: 15, color: 'var(--px-text-muted)' }),
      h('span', { class: 'px-chat-tool-name' }, c.name),
      h('span', { class: 'px-chat-tool-input' }, c.input),
      c.openDoc ? h('button', { class: 'btn btn-secondary px-chat-tool-open', onClick: (e) => { e.stopPropagation(); ctx.go('documents', 'doc'); } }, icon('book-open-text'), 'Open') : null,
      c.stat ? h('span', { class: 'px-chat-stat' }, h('span', { class: 'px-chat-add' }, c.add), ' ', h('span', { class: 'px-chat-del' }, c.del)) : null,
      statusEl(status, sText));

    const perm = waiting && c.perm ? h('div', { class: 'px-chat-perm' },
      h('div', { class: 'px-chat-perm-line' },
        icon('hand-palm', { size: 15, color: 'var(--px-warning)' }),
        h('span', { class: 'px-chat-perm-ask' }, c.perm.ask),
        h('span', { class: 'px-chat-perm-detail' }, c.perm.detail)),
      c.perm.cmd ? h('div', { class: 'px-chat-perm-cmd' }, h('span', { class: 'px-faint' }, '$ '), c.perm.cmd) : null,
      h('div', { class: 'px-chat-perm-btns' },
        h('button', { class: 'btn btn-primary px-chat-perm-allow', onClick: () => answer({ text: 'Allowed by you, once' }) }, 'Allow'),
        (c.perm.rules || []).map((r) => h('button', {
          class: 'btn btn-secondary px-chat-perm-rule',
          onClick: () => answer({ text: 'Allowed by you · rule ' + r.rule + ' kept for ' + r.short })
        }, h('span', { class: 'px-nowrap' }, 'Allow with rule'), h('span', { class: 'px-chat-perm-rulename' }, r.rule), h('span', { class: 'px-muted px-nowrap' }, r.where)))),
      h('div', { class: 'px-chat-perm-deny' },
        h('button', { class: 'btn px-chat-deny', onClick: () => answer({ text: 'Denied by you', deny: true }) }, 'Deny'),
        h('input', { class: 'input px-chat-perm-note', placeholder: 'Note for Claude with the denial (optional)' }))) : null;

    el = h('div', { class: ['px-chat-tool', waiting && 'is-waiting'] },
      head,
      answered ? h('div', { class: 'px-chat-answer' },
        h('span', { class: 'px-chat-answer-icon' }, icon(deny ? 'prohibit' : 'check-circle', { size: 13, color: deny ? 'var(--px-danger)' : 'var(--px-success)' })),
        h('span', { class: 'px-ellipsis' }, answered)) : null,
      open && c.result ? h('div', { class: 'px-chat-result px-scroll' }, c.result) : null,
      (open || waiting) && c.diff ? h('div', { class: 'px-chat-diff px-scroll' }, parseDiff(c.diff).map((l) => h('div', { class: 'px-chat-dl is-' + l.k },
        h('span', { class: 'px-chat-dl-no' }, l.o), h('span', { class: 'px-chat-dl-no' }, l.n),
        h('span', { class: 'px-chat-dl-sign' }, l.sign), h('span', { class: 'px-chat-dl-text' }, l.text)))) : null,
      perm);
    return el;
  }

  const AGENT_TEXT = { running: 'running', waiting: 'waiting for you', interrupted: 'interrupted' };
  function agentCard(b, ctx, v) {
    const key = v + ':' + b.id;
    const stored = UI.agents[key];
    const open = stored != null ? stored : (b.open != null ? b.open : b.status !== 'done');
    let el = null;
    const head = h('div', { class: 'px-chat-agent-head', onClick: () => { UI.agents[key] = !open; el.replaceWith(agentCard(b, ctx, v)); } },
      icon(open ? 'caret-down' : 'caret-right', { cls: 'px-chat-tool-caret' }),
      icon('robot', { size: 15, color: 'var(--px-accent)' }),
      h('span', { class: 'px-chat-agent-label' }, 'Agent'),
      h('span', { class: 'px-chat-agent-title' }, b.title),
      h('span', { class: 'px-chat-agent-kind' }, b.kind),
      h('span', { class: 'px-chat-agent-calls' }, b.children.length + ' calls'),
      statusEl(b.status, b.status === 'done' ? (b.time || 'done') : AGENT_TEXT[b.status]));
    el = h('div', { class: ['px-chat-agent', b.status === 'waiting' && 'is-waiting'] },
      head,
      open ? h('div', { class: 'px-chat-agent-body' },
        h('span', { class: 'px-chat-agent-thread' }),
        b.children.map((ch) => toolCard(ch.card, ctx, v + ':' + ch.card.id)),
        b.say ? h('div', { class: 'px-chat-agent-say' }, icon('circle-notch', { size: 12, cls: 'px-spin', color: 'var(--px-accent-text)' }), h('span', null, b.say)) : null) : null);
    return el;
  }

  function decisionLine(ctx) {
    return h('div', { class: 'px-chat-decision' },
      icon('signpost', { size: 17, color: 'var(--px-accent-text)' }),
      h('div', { class: 'px-chat-decision-text' },
        h('span', { class: 'px-chat-decision-id' }, 'This turn waits for a decision · D-021'),
        h('span', { class: 'px-chat-decision-q' }, 'Which watcher backend should the file tree use?')),
      h('button', { class: 'btn btn-primary px-chat-decision-btn', onClick: () => ctx.go('decisions', 'queue') }, 'Open in Decisions', icon('arrow-right')));
  }

  function stoppedLine() {
    return h('div', { class: 'px-chat-stopped' },
      icon('stop-circle', { size: 16, color: 'var(--px-warning)' }),
      h('span', { class: 'px-text' }, 'Turn stopped by you at 14:08:31.'),
      h('span', null, 'The running calls were interrupted; nothing else was undone.'));
  }

  function errorBox() {
    return h('div', { class: 'px-chat-errbox' },
      h('div', { class: 'px-chat-errbox-head' }, icon('warning-circle', { size: 16, color: 'var(--px-danger)' }), h('span', { class: 'px-chat-errbox-title' }, 'The turn ended on an error from the Claude Code SDK')),
      h('div', { class: 'px-chat-errbox-msg' }, 'API Error: 529 {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'),
      h('div', { class: 'px-chat-errbox-note' }, 'The conversation is kept as it was. Send a message to carry on.'));
  }

  function refusalBox() {
    return h('div', { class: 'px-chat-errbox' },
      h('div', { class: 'px-chat-errbox-head' }, icon('hand-palm', { size: 16, color: 'var(--px-danger)' }), h('span', { class: 'px-chat-errbox-title' }, "Praxora didn't send this message")),
      h('div', { class: 'px-chat-errbox-body' }, 'The session would be billed to an API key instead of your Claude subscription: ',
        h('span', { class: 'px-chat-envvar' }, 'ANTHROPIC_API_KEY'), ' is set in the environment Praxora was started from.'),
      h('div', { class: 'px-chat-errbox-note' }, 'Unset it and restart Praxora; your message is back in the prompt box.'));
  }

  function block(b, ctx, v) {
    if (b.user) return userBlock(b);
    if (b.md) return mdBlock(b, ctx);
    if (b.code) return codeBlock(b);
    if (b.tool) return toolCard(b.card, ctx, v + ':' + b.card.id);
    if (b.agent) return agentCard(b, ctx, v);
    if (b.decision) return decisionLine(ctx);
    if (b.stopped) return stoppedLine();
    if (b.error) return errorBox();
    if (b.refusal) return refusalBox();
    if (b.usage) return h('div', { class: 'px-chat-usage' }, h('span', null, b.usage));
    return null;
  }

  /* ── Toolbar, todo column, session list ─────────────────────────────────────────────────────────── */

  function toolbar(v, ctx, busy, compact) {
    const title = v === 'empty' ? 'New session' : 'File tree: notice outside changes';
    const meta = compact ? '' : (v === 'empty' ? 'not started' : 'Today 13:41');
    const waitingText = v === 'permission' ? 'Waiting for you · 2 prompts' : 'Waiting for decision D-021';
    const later = busy ? { disabled: true, title: 'Available when the turn ends' } : {};
    return h('div', { class: 'px-toolbar px-chat-bar' },
      h('span', { class: 'px-chat-title' }, title),
      meta ? h('span', { class: 'px-chat-meta' }, meta) : null,
      h('span', { style: 'flex:1' }),
      !compact && v === 'running' ? h('span', { class: 'px-chat-status px-chat-status-run' }, icon('circle-notch', { cls: 'px-spin' }), 'Turn running · 1:12') : null,
      !compact && (v === 'permission' || v === 'waiting') ? h('span', { class: 'px-chat-status px-chat-status-wait' }, icon('hand-palm'), waitingText) : null,
      h('span', { class: 'px-chat-bardiv' }),
      h('button', Object.assign({
        class: ['btn btn-secondary px-chat-barbtn', v === 'sessions' && 'is-on'],
        onClick: () => ctx.go('chat', v === 'sessions' ? 'ended' : 'sessions')
      }, later), icon('clock-counter-clockwise'), 'Sessions'),
      h('button', Object.assign({ class: 'btn btn-secondary px-chat-barbtn', onClick: () => ctx.go('chat', 'empty') }, later), icon('plus'), 'New'));
  }

  function todoColumn(v) {
    const ts = { running: [2, 2], permission: [2, 2], waiting: [3, 4], stopped: [2, 2] }[v];
    if (!ts) return null;
    return h('div', { class: 'px-chat-todo' },
      h('div', { class: 'px-chat-todo-label' }, 'Todo', h('span', { class: 'px-chat-todo-count' }, ts[0] + ' of ' + TODO.length)),
      TODO.map((t, i) => {
        const done = i < ts[0];
        const cur = !done && i <= ts[1] && i === ts[0];
        const stopped = v === 'stopped' && cur;
        const ic = done ? icon('check-circle', { fill: true, size: 13, color: 'var(--px-success)' })
          : cur ? (stopped ? icon('prohibit', { size: 13, color: 'var(--px-warning)' }) : icon('circle-notch', { size: 13, cls: 'px-spin', color: 'var(--px-accent-text)' }))
          : icon('circle', { size: 13, color: 'var(--px-text-faint)' });
        return h('div', { class: ['px-chat-todo-item', cur && 'is-current'] }, h('span', { class: 'px-chat-todo-icon' }, ic), h('span', null, t));
      }));
  }

  function sessionList(ctx) {
    return h('div', { class: 'px-chat-sessions' },
      h('div', { class: 'px-chat-sessions-head' },
        h('span', { class: 'px-chat-sessions-title' }, 'Sessions in stoa'), h('span', { class: 'px-chat-sessions-count' }, '7'), h('span', { style: 'flex:1' }),
        h('button', { class: 'btn btn-ghost px-chat-sessions-new', onClick: () => ctx.go('chat', 'empty') }, icon('plus'), 'New session')),
      SESSIONS.map(([date, summary, current]) => current
        ? h('div', { class: 'px-chat-session is-current' },
            h('span', { class: 'px-chat-session-date' }, date), h('span', { class: 'px-ellipsis' }, summary),
            h('span', { class: 'px-chat-session-cur' }, h('span', { class: 'px-chat-session-dot' }), 'current'))
        : h('div', { class: 'px-chat-session' },
            h('span', { class: 'px-chat-session-date' }, date), h('span', { class: 'px-ellipsis' }, summary),
            h('button', { class: 'btn btn-ghost px-chat-session-resume', onClick: () => ctx.go('chat', 'ended') }, 'Resume'))));
  }

  // A new session: in the open project's folder and on its branch (PRAX-020), or the sample project's.
  function emptyState(compact) {
    const mono = (t) => h('span', { class: 'px-chat-empty-mono' }, t);
    const p = PX.state.project;
    const where = p ? PX.tilde(p.root) : '~/Projects/stoa';
    const on = !p ? mono('main') : p.branch ? mono(p.branch) : 'a detached HEAD';
    return h('div', { class: 'px-chat-empty', style: compact ? 'padding:40px 14px' : null },
      icon('chat-circle-text', { size: 26, color: 'var(--px-text-muted)' }),
      h('div', { class: 'px-chat-empty-title' }, 'New session'),
      h('div', { class: 'px-chat-empty-body' }, 'Messages go to Claude Code, working in ', mono(where), ' on ', on,
        '. Start a message with ', mono('/'), ' to run a command; type ', mono('@'), ' to point at a file.'));
  }

  /* ── Prompt box ────────────────────────────────────────────────────────────────────────────────── */

  // The menu built like the mode menu: a label, rows (icon · name + description · check), an optional footer.
  function menu(cls, label, rows, foot) {
    return h('div', { class: 'px-chat-menu ' + cls },
      h('div', { class: 'px-chat-menu-label' }, label),
      rows,
      foot ? h('div', { class: 'px-chat-menu-foot' }, foot) : null);
  }
  function menuRow(ic, label, desc, current, onPick) {
    return h('button', { class: ['px-chat-menu-row', current && 'is-current'], onClick: onPick },
      typeof ic === 'string' ? icon(ic, { size: 16, cls: 'px-chat-menu-icon' }) : ic,
      h('span', { class: 'px-chat-menu-text' }, h('span', { class: 'px-chat-menu-name' }, label), h('span', { class: 'px-chat-menu-desc' }, desc)),
      current ? icon('check', { size: 14, cls: 'px-chat-menu-check' }) : h('span'));
  }

  function modeMenu(ctx, mode) {
    return menu('px-chat-modemenu', 'Permission mode', MODE_LIST.map(([id, label, desc, ic]) => id === 'bypass'
      ? h('button', { class: ['px-chat-menu-row px-chat-menu-danger', mode === id && 'is-current'], onClick: () => ctx.pickMode(id) },
          icon(ic, { size: 16, cls: 'px-chat-menu-icon' }),
          h('span', { class: 'px-chat-menu-text' }, h('span', { class: 'px-chat-menu-name' }, label), h('span', { class: 'px-chat-menu-desc' }, desc)),
          mode === id ? icon('check', { size: 14, cls: 'px-chat-menu-check' }) : h('span'))
      : menuRow(ic, label, desc, mode === id, () => ctx.pickMode(id))));
  }

  function modelMenu(ctx) {
    return menu('px-chat-chipmenu', 'Model', MODELS.map(([id, label, desc, ic]) => menuRow(ic, label, desc, UI.model === id, () => { UI.model = id; ctx.go('chat', 'ended'); })),
      'Applies from the next turn; the conversation stays.');
  }

  function effortMenu(ctx) {
    const glyph = (n) => n ? h('span', { class: 'px-chat-level', 'aria-hidden': 'true' },
      [1, 2, 3, 4, 5].map((i) => h('span', { class: i <= n ? 'is-on' : null, style: 'height:' + (2 + i * 2) + 'px' }))) : 'gauge';
    return menu('px-chat-chipmenu', 'Effort', EFFORTS.map(([id, label, desc, n]) => menuRow(glyph(n), label, desc, UI.effort === id, () => { UI.effort = id; ctx.go('chat', 'ended'); })),
      'Applies from the next turn: the session reconnects and keeps its history.');
  }

  const fmtK = (k) => k.toFixed(1) + 'k';
  function contextUsage() {
    const used = CONTEXT.reduce((s, c) => s + c[1], 0);
    const free = CONTEXT_MAX - used;
    const model = (MODELS.find((m) => m[0] === UI.model) || MODELS[1])[1];
    const share = (k) => (k / CONTEXT_MAX * 100).toFixed(2) + '%';
    return h('div', { class: 'px-chat-ctx' },
      h('div', { class: 'px-chat-ctx-head' },
        h('span', { class: 'px-chat-ctx-title' }, 'Context'),
        h('span', { class: 'px-chat-ctx-sub' }, fmtK(used) + ' of ' + CONTEXT_MAX + 'k tokens · ' + model)),
      h('div', { class: 'px-chat-ctx-bar' },
        CONTEXT.map(([name, k, color]) => h('span', { title: name, style: `width:${share(k)};background:${color}` })),
        h('span', { class: 'is-free', title: 'Free space', style: `width:${share(free)}` })),
      h('div', { class: 'px-chat-ctx-rows' },
        CONTEXT.map(([name, k, color]) => h('div', { class: 'px-chat-ctx-row' },
          h('span', { class: 'px-chat-ctx-sq', style: 'background:' + color }), h('span', null, name), h('span', { class: 'px-chat-ctx-k' }, fmtK(k)))),
        h('div', { class: 'px-chat-ctx-row is-free' },
          h('span', { class: 'px-chat-ctx-sq' }), h('span', null, 'Free space'), h('span', { class: 'px-chat-ctx-k' }, fmtK(free)))),
      h('div', { class: 'px-chat-ctx-foot' }, 'Claude Code compacts the conversation when it fills up; /compact does it now.'));
  }

  function contextMeter(v, ctx, compact) {
    // A new session holds no messages yet: only the fixed part of the context.
    const used = CONTEXT.reduce((s, c) => s + (v === 'empty' && c[0] === 'Messages' ? 0 : c[1]), 0);
    const pct = Math.round(used / CONTEXT_MAX * 100);
    const level = pct >= 95 ? 'is-danger' : pct >= 80 ? 'is-warn' : null;
    const text = compact ? pct + '%' : pct + '% · ' + Math.round(used) + 'k / ' + CONTEXT_MAX + 'k';
    return h('span', { class: 'px-chat-anchor' },
      h('button', {
        class: ['px-chat-meter', level, v === 'context' && 'is-open'], title: 'Context usage',
        onClick: () => ctx.go('chat', v === 'context' ? 'ended' : 'context')
      }, h('span', { class: 'px-chat-ring', style: '--pct:' + pct }), text),
      v === 'context' ? contextUsage() : null);
  }

  function chip(ic, label, open, title, onClick) {
    return h('button', { class: ['px-chat-chip', open && 'is-open'], title, onClick },
      icon(ic, { size: 14 }), label, icon('caret-down', { size: 10, cls: 'px-chat-chip-caret' }));
  }

  function listPopover(cls, head, rows) {
    return h('div', { class: 'px-chat-list ' + cls },
      h('div', { class: 'px-chat-list-head' }, head),
      rows,
      h('div', { class: 'px-chat-list-foot' }, h('span', null, '↑↓ move'), h('span', null, '↵ insert'), h('span', null, 'esc close')));
  }
  const matchSpan = (t) => h('span', { class: 'px-chat-match' }, t);

  function mentionList() {
    return listPopover('', ['Files matching ', h('span', { class: 'px-chat-list-q' }, 'chat')],
      MENTIONS.map(([dir, pre, match, post, ic], i) => h('div', { class: ['px-chat-list-row px-chat-mention', i === 0 && 'is-selected'] },
        icon(ic, { size: 15, color: 'var(--px-text-muted)' }),
        h('span', { class: 'px-chat-mention-text' },
          h('span', { class: 'px-chat-mention-name' }, pre, matchSpan(match), post),
          h('span', { class: 'px-chat-mention-dir' }, dir)))));
  }

  function commandList() {
    const q = '/re';
    return listPopover('', ['Commands matching ', h('span', { class: 'px-chat-list-q' }, q)],
      COMMANDS.map(([name, desc, src], i) => h('div', { class: ['px-chat-list-row px-chat-cmd', i === 0 && 'is-selected'] },
        h('span', { class: 'px-chat-cmd-name' }, matchSpan(name.slice(0, q.length)), name.slice(q.length)),
        h('span', { class: 'px-chat-cmd-desc' }, desc),
        h('span', { class: 'px-chat-cmd-src' }, src))));
  }

  function compose(v, ctx, busy, compact) {
    const mode = ctx.mode || 'default';
    const ml = MODE_LABEL[mode] || MODE_LABEL.default;
    const modeOpen = v === 'mode' || v === 'bypass';
    const attaching = v === 'attachments';
    const model = (MODELS.find((m) => m[0] === UI.model) || MODELS[1])[1];
    const effort = (EFFORTS.find((m) => m[0] === UI.effort) || EFFORTS[3])[1];

    let content;
    if (busy) content = h('div', { class: 'px-chat-box-text px-faint' }, 'Claude is working. Stop interrupts the turn.');
    else if (v === 'mention') content = h('div', { class: 'px-chat-box-text' }, 'Compare the reload path in ', h('span', { class: 'px-chat-token' }, '@chat'), h('span', { class: 'px-chat-tcaret px-caret' }));
    else if (v === 'commands') content = h('div', { class: 'px-chat-box-text' }, h('span', { class: 'px-chat-token' }, '/re'), h('span', { class: 'px-chat-tcaret px-caret' }));
    else if (v === 'refusal') content = h('div', { class: 'px-chat-box-text px-chat-prewrap' }, 'Run the server tests, and have two agents check the UX rule and every caller of list_tree in parallel.');
    else content = h('textarea', { class: 'px-chat-textarea', rows: 1, placeholder: 'Message Claude — / runs a command, @ points at a file', 'aria-label': 'Message Claude' });

    const modeBtn = mode === 'bypass'
      ? h('button', { class: ['px-chat-chip px-chat-chip-bypass', modeOpen && 'is-open'], onClick: () => ctx.go('chat', v === 'mode' ? 'ended' : 'mode') },
          icon('warning-octagon', { fill: true, size: 14 }), 'Bypass permissions', icon('caret-up', { size: 10 }))
      : h('button', { class: ['px-chat-chip px-chat-chip-mode', modeOpen && 'is-open'], onClick: () => ctx.go('chat', v === 'mode' ? 'ended' : 'mode') },
          icon(ml[1], { size: 14 }), ml[0], icon('caret-up', { size: 10 }));

    const foot = h('div', { class: 'px-chat-foot' },
      h('div', { class: 'px-chat-foot-l' },
        h('button', Object.assign({ class: 'px-chat-attach', title: 'Attach files or images', onClick: () => ctx.go('chat', 'attachments') },
          busy ? { disabled: true } : {}), icon('paperclip', { size: 15 })),
        modeBtn,
        h('span', { class: 'px-chat-anchor' },
          chip('cube', model, v === 'model', 'Model', () => ctx.go('chat', v === 'model' ? 'ended' : 'model')),
          v === 'model' ? modelMenu(ctx) : null),
        h('span', { class: 'px-chat-anchor' },
          chip('gauge', effort, v === 'effort', 'Effort', () => ctx.go('chat', v === 'effort' ? 'ended' : 'effort')),
          v === 'effort' ? effortMenu(ctx) : null),
        compact ? null : h('span', { class: 'px-chat-hint' }, '@ file · / command')),
      h('div', { class: 'px-chat-foot-r' },
        contextMeter(v, ctx, compact),
        busy
          ? h('button', { class: 'btn px-chat-stop' }, icon('stop', { fill: true }), 'Stop')
          : [h('span', { class: 'px-chat-kbd' }, '⌘↵'),
             h('button', Object.assign({ class: 'btn btn-primary px-chat-send' }, attaching ? { disabled: true, title: 'Remove recording.mov to send' } : {}), icon('arrow-up'), 'Send')]));

    return h('div', { class: 'px-chat-compose' },
      h('div', { class: 'px-chat-compose-in' },
        v === 'mention' ? mentionList() : null,
        v === 'commands' ? commandList() : null,
        modeOpen ? modeMenu(ctx, mode) : null,
        h('div', { class: ['px-chat-box', (v === 'mention' || v === 'commands') && 'is-focus'] },
          attaching ? h('div', { class: 'px-chat-box-atts' },
            attachChip({ kind: 'image', name: 'tree-caret.png', size: '412 KB' }, true),
            attachChip({ kind: 'pdf', name: 'design-review.pdf', size: '2.1 MB' }, true),
            attachChip({ kind: 'big', name: 'recording.mov', size: '48.2 MiB — over the 32 MiB limit' }, true)) : null,
          content,
          foot),
        attaching ? h('div', { class: 'px-chat-box-err' }, 'Remove recording.mov to send it: it is over the 32 MiB limit.') : null));
  }

  function dropOverlay() {
    return h('div', { class: 'px-chat-drop' },
      h('div', { class: 'px-chat-drop-zone' },
        icon('paperclip', { size: 26, color: 'var(--px-accent-text)' }),
        h('div', { class: 'px-chat-drop-title' }, 'Drop to attach to your message'),
        h('div', { class: 'px-chat-drop-sub' }, 'Images go to Claude with the message; other files are kept by Praxora and named in it.')));
  }


  /* ── The server's chat (PRAX-023) ──────────────────────────────────────────────────────────────── */

  // The chat of the open project, on WS /ws/chat. Everything it shows comes from the server's messages:
  // `session` (the session and whether a turn runs), then `user_prompt`, `text_delta`, `turn_end` and `error`,
  // which build the conversation. A `session` on a new socket clears what the page had: the replay that
  // follows brings it all back. What the page keeps of its own is the prompt box: its text, the text it sent
  // until the server answers it, and the answer when the server refused it.
  const REPLACED = 4000;  // another page opened the chat (CONTRACTS.md §The chat socket)
  const POLICY = 1008;  // the server refused the socket: no project open
  const LIVE = {
    root: null,  // the open project's root, once the chat is the server's
    socket: null,
    fresh: true,  // no `session` yet on this socket
    session: null,  // the last `session`: {session_id, mode, turn_running, trusted, settings, digest}
    items: [],  // {kind: 'user', text, ts, notSent} | {kind: 'reply', id, text} | {kind: 'error', code, message, restored}
    fatal: null,  // why the page has no chat: another page took it, or the server refused the socket
    trustNote: null,  // why the last Trust this project was refused: the list changed since it was shown
    notice: null,  // the server's refusal of this page's last prompt (an error it does not keep)
    draft: '',  // the prompt box's text
    pending: null,  // the text this page sent, until its `user_prompt` or the refusal comes back
    sent: null,  // the text of this page's last prompt the server took
    attempts: 0, timer: 0, flush: 0, full: false, grown: new Set()
  };
  const live = () => !!LIVE.root && !PX.sampled('chat');
  const two = (n) => String(n).padStart(2, '0');
  function hhmm(ts) {
    const d = new Date(ts);
    return isNaN(d.getTime()) ? '' : two(d.getHours()) + ':' + two(d.getMinutes());
  }
  function lastOf(kind) {
    for (let i = LIVE.items.length - 1; i >= 0; i--) if (LIVE.items[i].kind === kind) return LIVE.items[i];
    return null;
  }

  // The session could not start: its first turn ended on an SDK failure before the CLI reported a session.
  function cannotStart() {
    const last = LIVE.items[LIVE.items.length - 1];
    return !!(LIVE.session && last && last.kind === 'error' && last.code === 'sdk_failed' && !LIVE.session.turn_running &&
      LIVE.session.session_id == null && !LIVE.items.some((i) => i.kind === 'reply'));
  }
  // The panel's view, from the server's messages: Error, Loading until `session` arrives, the turn running,
  // a new session (Empty), or the conversation with its turn ended.
  function liveView() {
    if (LIVE.fatal || cannotStart()) return 'error';
    if (!LIVE.session) return 'loading';
    if (LIVE.session.turn_running) return 'running';
    return LIVE.items.length ? 'ended' : 'empty';
  }
  const socketOpen = () => !!LIVE.socket && LIVE.socket.readyState === WebSocket.OPEN;

  // A project opened (app.js openProject): the chat of its root, on a new socket.
  function openChat(project) {
    if (LIVE.root === project.root && LIVE.socket) return;
    if (LIVE.socket) {
      const ws = LIVE.socket;
      LIVE.socket = null;
      ws.close();
    }
    Object.assign(LIVE, { root: project.root, session: null, items: [], fatal: null, notice: null, trustNote: null, pending: null, sent: null, attempts: 0 });
    PX.state.views.chat = liveView();
    connect();
  }

  function connect() {
    clearTimeout(LIVE.timer);
    LIVE.timer = 0;
    if (!live() || LIVE.socket || PX.state.conn === 'gone') return;
    let ws;
    try { ws = PX.socket('/ws/chat'); } catch (_) { dropped(); return; }
    LIVE.socket = ws;
    LIVE.fresh = true;
    ws.addEventListener('open', () => {
      if (LIVE.socket !== ws) return;
      LIVE.attempts = 0;
      PX.socketUp('chat');
      full();
    });
    ws.addEventListener('message', (e) => { if (LIVE.socket === ws && typeof e.data === 'string') received(e.data); });
    ws.addEventListener('close', (e) => {
      if (LIVE.socket !== ws) return;
      LIVE.socket = null;
      LIVE.pending = null;
      if (e.code === REPLACED) {
        LIVE.fatal = 'Another page opened this chat, so this page no longer shows it. Try again to show it here; the other page then lets it go.';
        PX.socketUp('chat');
        full();
      } else if (e.code === POLICY) {
        LIVE.fatal = LIVE.fatal || 'The server refused the chat: no project is open.';
        PX.socketUp('chat');
        full();
      } else dropped();
    });
  }
  // The socket dropped while the server may still run: the connection is lost (the banner), the page keeps
  // what it shows, and the socket is opened again at the connection's retry times, until the server is gone.
  function dropped() {
    PX.socketDown('chat');
    const wait = PX.RETRY_MS[Math.min(LIVE.attempts, PX.RETRY_MS.length - 1)];
    LIVE.attempts += 1;
    clearTimeout(LIVE.timer);
    LIVE.timer = setTimeout(connect, wait);
    full();
  }

  function received(data) {
    let m;
    try { m = JSON.parse(data); } catch (_) { return; }
    if (!m || typeof m !== 'object') return;
    if (m.type === 'session') {
      if (LIVE.fresh) { LIVE.items = []; LIVE.fresh = false; }
      LIVE.session = {
        session_id: m.session_id == null ? null : String(m.session_id),
        mode: String(m.mode || 'default'),
        turn_running: m.turn_running === true,
        trusted: m.trusted !== false,
        settings: m.project_settings && typeof m.project_settings === 'object' ? m.project_settings : null,
        digest: typeof m.settings_digest === 'string' ? m.settings_digest : null
      };
      if (LIVE.session.trusted) LIVE.trustNote = null;
      full();
    } else if (m.type === 'user_prompt') {
      LIVE.items.push({ kind: 'user', text: String(m.text == null ? '' : m.text), ts: m.ts, notSent: false });
      if (LIVE.pending !== null) { LIVE.sent = LIVE.pending; LIVE.pending = null; }
      full();
    } else if (m.type === 'text_delta') {
      const id = String(m.message_id);
      let reply = LIVE.items.find((i) => i.kind === 'reply' && i.id === id);
      if (!reply) {
        reply = { kind: 'reply', id, text: '' };
        LIVE.items.push(reply);
        full();
      } else grow(id);
      reply.text += String(m.text == null ? '' : m.text);
    } else if (m.type === 'turn_end') {
      full();
    } else if (m.type === 'error') {
      const code = String(m.code || 'internal');
      const message = String(m.message || '');
      if (LIVE.fresh) LIVE.fatal = message;  // before `session`: the server refused the socket
      else if (code === 'stale_settings') LIVE.trustNote = message;  // the notice shows it, over the new list
      else if (LIVE.pending !== null) {
        // The server refused this page's prompt and keeps nothing of it: its answer shows under the box, and
        // the text goes back into it.
        LIVE.notice = message;
        if (!LIVE.draft) LIVE.draft = LIVE.pending;
        LIVE.pending = null;
      } else {
        const item = { kind: 'error', code, message, restored: false };
        if (code === 'not_subscription') {
          const you = lastOf('user');
          if (you) you.notSent = true;
          if (you && LIVE.sent !== null && you.text === LIVE.sent && !LIVE.draft) {
            LIVE.draft = LIVE.sent;
            item.restored = true;
          }
        }
        LIVE.items.push(item);
      }
      full();
    }
    // A message the page does not know is ignored.
  }

  // A change is shown once the messages that came with it are in: a reply that grew is patched in place, and
  // anything else builds the panel again.
  function full() { LIVE.full = true; schedule(); }
  function grow(id) { LIVE.grown.add(id); schedule(); }
  function schedule() { if (!LIVE.flush) LIVE.flush = setTimeout(flush, 0); }
  function flush() {
    LIVE.flush = 0;
    const whole = LIVE.full;
    const grown = [...LIVE.grown];
    LIVE.full = false;
    LIVE.grown.clear();
    if (whole || !grown.every(patch)) repaint();
  }
  const HOST = '.px-panel-host[data-panel="chat"]';
  function patch(id) {
    const reply = LIVE.items.find((i) => i.kind === 'reply' && i.id === id);
    for (const host of document.querySelectorAll(HOST)) {
      const el = [...host.querySelectorAll('[data-reply]')].find((e) => e.dataset.reply === id);
      if (!el || !reply) return false;
      el.querySelector('.px-chat-reply-body').replaceChildren(replyBody(reply));
    }
    return true;
  }
  function repaint() {
    if (!live()) return;
    // The part built again takes the old box's text (app.js), so the old box holds the text to show.
    for (const box of document.querySelectorAll(HOST + ' .px-chat-textarea')) box.value = LIVE.draft;
    const active = document.activeElement;
    const typing = !!(active && active.matches && active.matches(HOST + ' .px-chat-textarea'));
    const caret = typing ? [active.selectionStart, active.selectionEnd] : null;
    PX.state.views.chat = liveView();
    PX.refresh('chat');
    // A part built for another view (the turn ended) is a new box: the owner goes on typing in it.
    const box = typing && document.querySelector(HOST + ' .px-chat-textarea');
    if (box && document.activeElement !== box) {
      box.focus({ preventScroll: true });
      box.setSelectionRange(caret[0], caret[1]);
    }
  }

  function send(text) {
    if (!socketOpen()) return false;
    LIVE.socket.send(JSON.stringify({ type: 'prompt', text }));
    return true;
  }
  // Trust this project: the server keeps it, and its own settings load from the next message. The digest names
  // the list shown; a list that changed since is refused (`stale_settings`), and the new one is shown.
  function trustProject() {
    if (!canSend()) return;
    LIVE.socket.send(JSON.stringify({ type: 'trust', digest: LIVE.session.digest }));
  }
  const canSend = () => socketOpen() && !!LIVE.session && !LIVE.session.turn_running && LIVE.pending === null;
  // Send the prompt box's text as it is written; text of spaces alone is not sent.
  function submit(box) {
    const text = box.value;
    if (!text.trim() || !canSend() || !send(text)) return;
    LIVE.pending = text;
    LIVE.draft = '';
    LIVE.notice = null;
    box.value = '';
    full();
  }

  // Try again: take the chat back from another page, open a refused socket again, or send again the prompt
  // whose session could not start.
  function retryChat() {
    if (!live()) return;
    if (LIVE.fatal) {
      LIVE.fatal = null;
      LIVE.attempts = 0;
      connect();
      repaint();
    } else if (cannotStart()) {
      const you = lastOf('user');
      if (you && canSend() && send(you.text)) {
        LIVE.pending = you.text;
        full();
      }
    }
  }

  function liveReason() {
    if (!live()) return null;
    if (LIVE.fatal) return LIVE.fatal;
    return cannotStart() ? LIVE.items[LIVE.items.length - 1].message : null;
  }

  // A reply: its Markdown, with the caret while it is the end of a running turn.
  function replyBody(reply) {
    const frag = PX.markdown(reply.text);
    const streaming = !!(LIVE.session && LIVE.session.turn_running) && LIVE.items[LIVE.items.length - 1] === reply;
    if (streaming) {
      const last = frag.lastElementChild;
      const caret = h('span', { class: 'px-chat-caret px-caret', 'aria-hidden': 'true' });
      if (last && /^(P|H[1-6])$/.test(last.tagName)) last.appendChild(caret);
      else frag.appendChild(caret);
    }
    return frag;
  }
  function liveBlock(it, before) {
    if (it.kind === 'user') return userBlock({ time: hhmm(it.ts), text: it.text, notSent: it.notSent });
    if (it.kind === 'reply') {
      const head = before && before.kind === 'user'
        ? h('div', { class: 'px-chat-who px-chat-who-claude' }, h('span', { class: 'px-chat-claude' }, 'Claude'), h('span', { class: 'px-faint' }, hhmm(before.ts)))
        : null;
      return h('div', { class: 'px-chat-md px-chat-reply', dataset: { reply: it.id } }, head, h('div', { class: 'px-chat-reply-body' }, replyBody(it)));
    }
    if (it.code === 'not_subscription') {
      return h('div', { class: 'px-chat-errbox', role: 'alert' },
        h('div', { class: 'px-chat-errbox-head' }, icon('hand-palm', { size: 16, color: 'var(--px-danger)' }), h('span', { class: 'px-chat-errbox-title' }, "Praxora didn't send this message")),
        h('div', { class: 'px-chat-errbox-body' }, it.message),
        it.restored ? h('div', { class: 'px-chat-errbox-note' }, 'Your message is back in the prompt box.') : null);
    }
    return h('div', { class: 'px-chat-errbox', role: 'alert' },
      h('div', { class: 'px-chat-errbox-head' }, icon('warning-circle', { size: 16, color: 'var(--px-danger)' }), h('span', { class: 'px-chat-errbox-title' }, 'The turn ended on an error from the Claude Code SDK')),
      h('div', { class: 'px-chat-errbox-msg' }, it.message),
      h('div', { class: 'px-chat-errbox-note' }, 'The conversation is kept as it was. Send a message to carry on.'));
  }

  // The toolbar: the session's first message and its time, or a new session. Sessions and New come with the
  // session list (v0.11).
  function liveBar(v, compact) {
    const first = LIVE.items.find((i) => i.kind === 'user');
    const title = first ? first.text.trim().split('\n')[0] : 'New session';
    const meta = compact ? '' : (first ? hhmm(first.ts) : 'not started');
    const later = { 'aria-disabled': 'true', title: 'Sessions come in a later version' };
    return h('div', { class: 'px-toolbar px-chat-bar' },
      h('span', { class: 'px-chat-title' }, title),
      meta ? h('span', { class: 'px-chat-meta' }, meta) : null,
      h('span', { style: 'flex:1' }),
      !compact && v === 'running' ? h('span', { class: 'px-chat-status px-chat-status-run', role: 'status' }, icon('circle-notch', { cls: 'px-spin' }), 'Turn running') : null,
      h('span', { class: 'px-chat-bardiv' }),
      h('button', Object.assign({ class: 'btn btn-secondary px-chat-barbtn' }, later), icon('clock-counter-clockwise'), 'Sessions'),
      h('button', Object.assign({ class: 'btn btn-secondary px-chat-barbtn' }, later), icon('plus'), 'New'));
  }

  // The prompt box (UC-03): Enter adds a line; Send or ⌘↵ sends. While a turn runs the box keeps its text and
  // Send is unavailable; it is available again when the turn ends. The mode shown is the session's; its menu
  // comes in v0.7.
  // The project's own settings the owner has not trusted yet (code review v0.6 #1): what trusting would load,
  // each line as text, and Trust this project. Messages still go, with the owner's own settings only.
  const TRUST_KINDS = [
    ['hooks', 'Hook'], ['mcp_servers', 'MCP server'], ['allow', 'Allows'], ['env', 'Sets'], ['plugins', 'Plugin'],
    ['commands', 'Runs'], ['skills', 'Skill'], ['agents', 'Agent'], ['slash_commands', 'Command'], ['files', 'File'],
    ['other', 'Setting'], ['unreadable', 'Not readable']
  ];
  function trustNotice() {
    const s = LIVE.session;
    if (!s || s.trusted) return null;
    const found = s.settings || {};
    const items = [];
    for (const [key, label] of TRUST_KINDS) {
      for (const line of Array.isArray(found[key]) ? found[key] : []) {
        items.push(h('li', { class: 'px-chat-trust-item' }, h('span', { class: 'px-chat-trust-kind' }, label), h('code', { class: 'px-chat-trust-code' }, String(line))));
      }
    }
    const ready = canSend();
    return h('div', { class: 'px-chat-trust', role: 'region', 'aria-label': "This project's own settings" },
      h('div', { class: 'px-chat-trust-head' }, icon('shield-warning', { size: 16, color: 'var(--px-warning)' }),
        h('span', { class: 'px-chat-trust-title' }, "This project's own settings are not loaded")),
      h('div', { class: 'px-chat-trust-body' }, 'Claude works here with your own settings only. Trusting the project also loads what its .claude/ folder and .mcp.json hold; trust it only if you know who wrote them.'),
      LIVE.trustNote ? h('div', { class: 'px-chat-trust-stale', role: 'alert' }, LIVE.trustNote) : null,
      items.length ? h('ul', { class: 'px-chat-trust-list px-scroll' }, items) : null,
      h('div', { class: 'px-chat-trust-foot' },
        h('button', { class: 'btn btn-secondary px-chat-trust-btn', 'aria-disabled': ready ? null : 'true', title: ready ? null : 'Available when the turn ends', onClick: trustProject },
          icon('shield-check'), 'Trust this project')));
  }

  function liveCompose(v, compact) {
    const mode = (LIVE.session && LIVE.session.mode) || 'default';
    const ml = MODE_LABEL[mode] || [mode, 'shield-check'];
    const ready = canSend();
    const why = v === 'running' ? 'Available when the turn ends' : !socketOpen() ? 'Available when the connection is back' : null;
    const box = h('textarea', {
      class: 'px-chat-textarea', rows: 1, placeholder: 'Message Claude — / runs a command, @ points at a file', 'aria-label': 'Message Claude',
      on: {
        input: (e) => {
          LIVE.draft = e.target.value;
          if (!LIVE.notice) return;
          LIVE.notice = null;
          const note = e.target.closest('.px-chat-compose-in').querySelector('.px-chat-box-err');
          if (note) note.remove();
        },
        keydown: (e) => {
          if (e.key !== 'Enter' || !(e.metaKey || e.ctrlKey)) return;
          e.preventDefault();
          submit(e.target);
        }
      }
    });
    box.value = LIVE.draft;
    const foot = h('div', { class: 'px-chat-foot' },
      h('div', { class: 'px-chat-foot-l' },
        h('span', { class: 'px-chat-chip px-chat-chip-mode is-static', title: 'Permission mode: ' + ml[0] }, icon(ml[1], { size: 14 }), ml[0], icon('caret-up', { size: 10 })),
        compact ? null : h('span', { class: 'px-chat-hint' }, '@ file · / command')),
      h('div', { class: 'px-chat-foot-r' },
        h('span', { class: 'px-chat-kbd' }, '⌘↵'),
        h('button', { class: 'btn btn-primary px-chat-send', 'aria-disabled': ready ? null : 'true', title: ready ? null : why, onClick: () => submit(box) },
          icon('arrow-up'), 'Send')));
    return h('div', { class: 'px-chat-compose' },
      h('div', { class: 'px-chat-compose-in' },
        trustNotice(),
        h('div', { class: 'px-chat-box' }, box, foot),
        LIVE.notice ? h('div', { class: 'px-chat-box-err', role: 'alert' }, LIVE.notice) : null));
  }

  function liveRender(ctx) {
    const compact = !!ctx.compact;
    const v = liveView();
    const body = h('div', { class: 'px-chat-body' },
      v === 'empty'
        ? emptyState(compact)
        : h('div', { class: 'px-chat-convo px-scroll' },
            h('div', { class: 'px-chat-thread', dataset: { live: '' } }, LIVE.items.map((it, i) => liveBlock(it, LIVE.items[i - 1])))));
    return h('div', { class: ['px-chat', compact && 'is-compact'] },
      liveBar(v, compact),
      h('div', { class: 'px-chat-stage' }, body, liveCompose(v, compact)));
  }

  /* ── The panel ─────────────────────────────────────────────────────────────────────────────────── */

  function render(view, ctx) {
    if (live()) return liveRender(ctx);
    const v = view || 'running';
    const compact = !!ctx.compact;
    const busy = ['running', 'permission', 'waiting'].includes(v);
    const body = h('div', { class: 'px-chat-body' },
      v === 'empty'
        ? emptyState(compact)
        : h('div', { class: 'px-chat-convo px-scroll' },
            h('div', { class: 'px-chat-thread' }, blocks(v).map((b) => block(b, ctx, v)))),
      compact ? null : todoColumn(v),
      v === 'sessions' ? sessionList(ctx) : null);
    return h('div', { class: ['px-chat', compact && 'is-compact'] },
      toolbar(v, ctx, busy, compact),
      h('div', { class: 'px-chat-stage' },
        body,
        compose(v, ctx, busy, compact),
        v === 'drop' ? dropOverlay() : null));
  }

  PX.registerPanel({
    id: 'chat',
    label: 'Chat',
    icon: 'chat-circle-text',
    noun: 'the conversation',
    error: 'The Claude Code SDK did not start: the claude executable was not found on PATH.',
    states: [
      ['running', 'Turn running'], ['permission', 'Permission prompts'], ['waiting', 'Waiting for a decision'],
      ['ended', 'Turn ended'], ['mention', '@ file list'], ['sessions', 'Session list'], ['mode', 'Mode selector'],
      ['bypass', 'Bypass confirmation'], ['stopped', 'Stopped turn'], ['sdk-error', 'SDK error'],
      ['refusal', 'API-key refusal'], ['empty', 'New session'],
      ['model', 'Model selector'], ['effort', 'Effort selector'], ['context', 'Context usage'],
      ['commands', '/ command list'], ['attachments', 'Attachments'], ['drop', 'Dropping files'],
      ['loading', 'Loading'], ['error', 'Error']
    ],
    render,
    view: () => (live() ? liveView() : null),
    open: openChat,
    reason: liveReason,
    retry: retryChat
  });
})();

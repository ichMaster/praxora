/* Praxora — the Chat panel (handoff §2 Chat: PraxoraChat.dc.html and PraxoraToolCard.dc.html), on sample data.
 *
 * Column: toolbar 40 · conversation (anchored to the bottom) · prompt box; a todo column while a turn runs.
 * The prompt box footer also carries the v0.11/v0.12 elements that are not in the handoff, built from its
 * patterns: Attach, the model and effort chips, the context meter, the / command list, attachments and
 * dropping files.
 *
 * Markdown, highlighted code and diffs are static samples drawn with spans (highlight.js, markdown-it and
 * diff2html arrive in later phases). Every node is built with PX.h; text goes in as text nodes.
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

  /* ── The panel ─────────────────────────────────────────────────────────────────────────────────── */

  function render(view, ctx) {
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
    render
  });
})();

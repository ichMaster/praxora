/* Praxora — the Commits panel (handoff §5 Commits; PraxoraCommits.dc.html): the history list with the
 * pinned Working tree row, and the detail of the picked commit — meta, changed files, one unified diff per
 * file. Sample data only (v0.1); the diffs are static samples drawn with the --px-diff-* tokens (diff2html
 * arrives later). No git action buttons anywhere. Compact (a side dock): the list only.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  function parseDiff(txt) {
    const out = [];
    let o = 0, n = 0;
    for (const raw of txt.split('\n')) {
      const hk = raw.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      if (hk) { o = +hk[1]; n = +hk[2]; out.push({ k: 'hunk', o: '', n: '', sign: '', text: raw }); continue; }
      const s = raw[0], t = raw.slice(1);
      if (s === '+') out.push({ k: 'add', o: '', n: String(n++), sign: '+', text: t });
      else if (s === '-') out.push({ k: 'del', o: String(o++), n: '', sign: '−', text: t });
      else out.push({ k: 'ctx', o: String(o++), n: String(n++), sign: '', text: t });
    }
    return out;
  }
  const ST = { M: 'var(--px-warning)', A: 'var(--px-success)', D: 'var(--px-danger)', '?': 'var(--px-success)' };
  const REF_ICON = { head: 'git-branch', branch: 'git-branch', remote: 'cloud', tag: 'tag' };

  const COMMITS = [
    ['a41f0c2', 'Serve the tree from a snapshot until Update (PRAX-012)', 'Ada Lind', '12 min ago', [['head', 'trial/v0.7']]],
    ['9be33d1', 'Show the update notice in the header (PRAX-012)', 'Ada Lind', '40 min ago'],
    ['51d7e08', 'Render Markdown files with a source toggle (PRAX-011)', 'Ada Lind', '2 h ago'],
    ['e03c9aa', 'Open folders one at a time in the tree (PRAX-010)', 'Ada Lind', '3 h ago'],
    ['7f21b4c', 'Merge trial/v0.6 into main', 'Ada Lind', 'yesterday', [['branch', 'main'], ['remote', 'origin/main'], ['tag', 'v0.6.2']]],
    ['3c88d10', 'Load more history on scroll (PRAX-009)', 'Ada Lind', 'yesterday'],
    ['b91e2f7', 'Show the working tree as a diff (PRAX-008)', 'Ada Lind', 'yesterday'],
    ['0d4a6e1', 'Bump markdown-it from 14.0.0 to 14.1.0', 'dependabot[bot]', '2 days ago'],
    ['6ae09f3', 'Unified diffs with diff2html (PRAX-007)', 'Ada Lind', '2 days ago'],
    ['2f7c5b8', 'Commit list with tags and branches (PRAX-006)', 'Ada Lind', '3 days ago', [['tag', 'v0.6.0']]],
    ['c4e1d27', 'Write the v0.5 review', 'Ada Lind', '4 days ago'],
    ['88a3f91', 'Terminal tabs on xterm.js (PRAX-005)', 'Ada Lind', '5 days ago', [['tag', 'v0.5.0']]],
    ['1be7c40', 'Say when a shell has exited (PRAX-004)', 'Ada Lind', '5 days ago']
  ];

  const FILES_DIFF = `@@ -38,9 +38,14 @@ from .tree import Entry, ignore_git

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
  const WATCH_DIFF = `@@ -0,0 +1,14 @@
+"""Watch the project folder; collect changes until the owner updates."""
+
+from watchfiles import awatch
+
+from .pending import Pending
+from .tree import ignore_git
+
+
+class ProjectWatcher:
+    def __init__(self, root, notify):
+        self.root = root
+        self.pending = Pending()
+        self._notify = notify
+`;
  const WT_JS = `@@ -112,10 +112,24 @@ export function renderTree(root, entries) {
   const list = el('ul', { class: 'tree' });
-  for (const e of entries) list.append(row(e));
-  root.replaceChildren(list);
+  for (const e of entries) list.append(row(e, state.openPath));
+  root.replaceChildren(list);
+  // Never re-render on a server push: the notice waits for Update.
+}
+
+export function onPending(pending) {
+  header.showNotice(pending.summary());
 }`;
  const WT_NEW = `@@ -0,0 +1,9 @@
+// The update notice: lists pending changes; nothing applies until Update.
+export function renderNotice(pending) {
+  const panel = el('div', { class: 'notice' });
+  panel.append(section('Files', pending.files));
+  panel.append(section('Git', pending.git));
+  panel.append(button('Update', () => api.post('/update')));
+  return panel;
+}
+`;

  const mkDiff = (st, path, add, del, txt, open, isNew) => ({ st, path, add, del, isNew: !!isNew, open: open !== false, lines: open !== false ? parseDiff(txt) : [] });
  const mkFiles = (rows) => rows.map(([st, path, add, del]) => ({ st, path, add, del }));
  const COMMIT_DETAIL = {
    title: 'Serve the tree from a snapshot until Update (PRAX-012)',
    meta: [
      ['git-commit', 'a41f0c2e9b7d1f04c35a6e2d8b90f1c7a3e45d12', true],
      ['user', 'Ada Lind'],
      ['clock', 'Today 14:02'],
      ['arrow-bend-left-up', 'parent 9be33d1', true],
      ['git-branch', 'trial/v0.7', true]
    ],
    body: 'list_tree() no longer reads the folder on each request; it serves the snapshot taken at the last Update. ProjectWatcher collects changes into a pending set and raises the notice.',
    summary: '4 files changed · +35 −9',
    files: mkFiles([['M', 'app/server/files.py', '+7', '−2'], ['A', 'app/server/watch.py', '+14', ''], ['M', 'app/server/routes.py', '+2', '−1'], ['M', 'tests/server/test_files.py', '+12', '−6']]),
    diffs: [mkDiff('M', 'app/server/files.py', '+7', '−2', FILES_DIFF), mkDiff('A', 'app/server/watch.py', '+14', '', WATCH_DIFF, true, true),
      mkDiff('M', 'app/server/routes.py', '+2', '−1', '', false), mkDiff('M', 'tests/server/test_files.py', '+12', '−6', '', false)]
  };
  const WT_DETAIL = {
    title: 'Working tree',
    meta: [['git-branch', 'trial/v0.7', true], ['info', 'Uncommitted changes, compared with HEAD a41f0c2']],
    body: '',
    summary: '3 files changed, 1 of them new · +25 −2',
    files: mkFiles([['M', 'app/web/files.js', '+7', '−2'], ['A', 'app/web/update-notice.js', '+9', ''], ['M', 'app/web/header.css', '+9', '']]),
    diffs: [mkDiff('M', 'app/web/files.js', '+7', '−2', WT_JS), mkDiff('A', 'app/web/update-notice.js', '+9', '', WT_NEW, true, true), mkDiff('M', 'app/web/header.css', '+9', '', '', false)]
  };

  function detailOf(sel) {
    if (sel === 'wt') return WT_DETAIL;
    if (sel === 'a41f0c2') return COMMIT_DETAIL;
    const c = COMMITS.find((x) => x[0] === sel);
    return Object.assign({}, COMMIT_DETAIL, { title: c[1], meta: [['git-commit', c[0], true], ['user', c[2]], ['clock', c[3]]], body: '' });
  }

  /* ── drawing ───────────────────────────────────────────────────────────────────────────────────── */

  const plusMinus = (add, del) => [h('span', { class: 'px-commits-add' }, add), ' ', h('span', { class: 'px-commits-del' }, del)];

  function diffCard(df) {
    return h('div', { class: 'px-commits-card' },
      h('div', { class: 'px-commits-card-head' },
        icon(df.open ? 'caret-down' : 'caret-right', { size: 10, color: 'var(--px-text-faint)' }),
        h('span', { class: 'px-commits-card-st', style: 'color:' + ST[df.st] }, df.st),
        h('span', { class: 'px-commits-card-path' }, df.path),
        df.isNew ? h('span', { class: 'tag tag-neutral px-commits-new' }, 'new file') : null,
        h('span', { style: 'flex:1' }),
        h('span', { class: 'px-commits-card-pm' }, plusMinus(df.add, df.del))),
      df.open ? h('div', { class: 'px-commits-diff px-scroll' },
        h('div', { class: 'px-commits-diff-in' }, df.lines.map((l) => h('div', { class: 'px-commits-dl is-' + l.k },
          h('span', { class: 'px-commits-dno' }, l.o),
          h('span', { class: 'px-commits-dno' }, l.n),
          h('span', { class: 'px-commits-dsign' }, l.sign),
          h('span', { class: 'px-commits-dtext' }, l.text))))) : null);
  }

  function detail(d) {
    return h('div', { class: 'px-commits-detail-in' },
      h('div', { class: 'px-commits-detail-head' },
        h('div', { class: 'px-commits-title' }, d.title),
        h('div', { class: 'px-commits-meta' }, d.meta.map(([ic, t, mono]) => h('span', { class: 'px-commits-meta-item' },
          icon(ic, { size: 13 }), h('span', { class: mono ? 'px-mono' : null }, t)))),
        d.body ? h('div', { class: 'px-commits-body' }, d.body) : null),
      h('div', { class: 'px-commits-files' },
        h('div', { class: 'px-commits-summary' }, d.summary),
        d.files.map((f) => h('div', { class: 'px-commits-file' },
          h('span', { style: 'color:' + ST[f.st] + ';font-weight:500' }, f.st),
          h('span', null, f.path),
          h('span', { class: 'px-nowrap' }, plusMinus(f.add, f.del))))),
      d.diffs.map(diffCard));
  }

  function emptyDetail() {
    return h('div', { class: 'px-commits-empty' },
      icon('git-commit', { size: 28, color: 'var(--px-text-muted)' }),
      h('div', { class: 'px-commits-empty-title' }, 'No commit yet'),
      h('div', { class: 'px-commits-empty-body' }, 'This repository has no commits. Commits are made through the chat or a terminal; the first one appears here after the next Update. Uncommitted files are under Working tree.'));
  }

  // The open project's Commits before this panel reads its history (PRAX-020): its branch, and what is not
  // shown yet. A repository with no commit says so, as the handoff's empty state does.
  function projectEmpty(p, compact) {
    const none = !p.head;
    const detail = h('div', { class: 'px-commits-empty' },
      icon('git-commit', { size: 28, color: 'var(--px-text-muted)' }),
      h('div', { class: 'px-commits-empty-title' }, none ? 'No commit yet' : 'The history is not shown yet'),
      h('div', { class: 'px-commits-empty-body' }, none
        ? 'This repository has no commits. Commits are made through the chat or a terminal.'
        : 'The commits of ' + p.name + ' are shown here in a later version of Praxora. Commits are made through the chat or a terminal.'));
    return h('div', { class: 'px-commits' },
      h('div', { class: 'px-commits-list', style: compact ? 'width:100%' : null },
        h('div', { class: 'px-commits-head' }, 'History',
          h('span', { class: 'px-commits-head-meta' }, p.branch || 'detached HEAD')),
        h('div', { class: 'px-commits-scroll px-scroll' },
          h('div', { class: 'px-commits-none' }, none ? 'No commit yet.' : 'Not shown yet.'))),
      compact ? null : h('div', { class: 'px-commits-detail px-scroll' }, detail));
  }

  function refChip(kind, name) {
    return h('span', { class: 'px-commits-ref is-' + kind }, icon(REF_ICON[kind], { size: 11 }), name);
  }

  // The picked row is kept per state; another state resets it.
  const st = { view: null, sel: null };

  function render(view, ctx) {
    const v = view === 'worktree' || view === 'empty' ? view : 'commit';
    const isEmpty = v === 'empty';
    if (isEmpty && PX.state.project) return projectEmpty(PX.state.project, ctx.compact);
    if (st.view !== v) { st.view = v; st.sel = v === 'commit' ? 'a41f0c2' : 'wt'; }

    const rows = {};
    const detailBox = ctx.compact ? null : h('div', { class: 'px-commits-detail px-scroll' });
    const paintDetail = () => { if (detailBox) detailBox.replaceChildren(isEmpty ? emptyDetail() : detail(detailOf(st.sel))); };
    const pick = (id) => {
      if (st.sel === id) return;
      st.sel = id;
      for (const k of Object.keys(rows)) rows[k].classList.toggle('is-selected', k === id);
      paintDetail();
      if (detailBox) detailBox.scrollTop = 0;
    };

    rows.wt = h('div', { class: ['px-commits-wt', st.sel === 'wt' && 'is-selected'], onClick: () => pick('wt') },
      icon('pencil-simple-line', { size: 16, color: 'var(--px-warning)', style: 'position:relative;top:1px' }),
      h('div', { class: 'px-commits-wt-text' },
        h('span', { class: 'px-commits-wt-title' }, 'Working tree'),
        h('span', { class: 'px-commits-wt-meta' }, isEmpty ? '6 new files, none committed' : '3 files changed, 1 new')));
    const commitRows = isEmpty ? [] : COMMITS.map(([hash, subject, author, date, refs]) => {
      rows[hash] = h('div', { class: ['px-commits-row px-rule-fade', st.sel === hash && 'is-selected'], onClick: () => pick(hash) },
        h('span', { class: 'px-commits-subject' }, subject),
        h('span', { class: 'px-commits-rowmeta' },
          h('span', { class: 'px-commits-hash' }, hash),
          h('span', null, author),
          h('span', { class: 'px-faint' }, date),
          (refs || []).map(([k, name]) => refChip(k, name))));
      return rows[hash];
    });
    paintDetail();

    return h('div', { class: 'px-commits' },
      h('div', { class: 'px-commits-list', style: ctx.compact ? 'width:100%' : null },
        h('div', { class: 'px-commits-head' }, 'History',
          h('span', { class: 'px-commits-head-meta' }, isEmpty ? '' : 'trial/v0.7 · newest first')),
        h('div', { class: 'px-commits-scroll px-scroll' },
          rows.wt,
          isEmpty ? h('div', { class: 'px-commits-none' }, 'No commit yet.') : null,
          commitRows,
          isEmpty ? null : h('div', { class: 'px-commits-more' }, icon('circle-notch', { cls: 'px-spin' }), 'Loading older commits…'))),
      detailBox);
  }

  PX.registerPanel({
    id: 'commits', label: 'Commits', icon: 'git-commit', noun: 'the history',
    error: 'git log exited with status 128:\nfatal: bad object refs/heads/trial/v0.7',
    states: [['commit', 'History + commit'], ['worktree', 'Working tree'], ['empty', 'No commit yet'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

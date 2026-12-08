/* Praxora — the Projects screen (handoff §1 Projects; PraxoraProjects.dc.html; UX.md UC-01, UC-02): the git
 * repositories of the projects folder from GET /api/projects, each with its branch and Open
 * (POST /api/projects/open), and Add from GitHub (POST /api/projects/clone) with its cloning and error
 * states; the empty and the missing folder. The shell draws Loading and Error (with the server's reason).
 *
 * A view the query names (`?screen=projects&view=cloning`) shows the handoff's sample data instead, through
 * the same drawing, for the tests that render every state.
 */
'use strict';

(function () {
  const { h, icon, tilde } = PX;

  // The handoff's sample: the projects folder and its repositories, and each clone error's field and answer.
  const SAMPLE_DIR = '/Users/ada/Projects';
  const SAMPLE = [
    { name: 'stoa', branch: 'main' },
    { name: 'praxora', branch: 'trial/v0.7' },
    { name: 'lumen-docs', branch: 'main' },
    { name: 'kiln', branch: 'develop' },
    { name: 'atlas-cli', branch: null, at: '9c1e04b' },
    { name: 'field-notes', branch: 'main' }
  ];
  const SAMPLE_ERRS = {
    'err-url': ['gitlab.com/hollis-dev/ember', 'bad_request', "That isn't a GitHub repository URL. Use https://github.com/owner/repository or git@github.com:owner/repository.git."],
    'err-exists': ['https://github.com/hollis-dev/stoa', 'exists', SAMPLE_DIR + '/stoa already exists. Move or rename that folder to clone this repository.'],
    'err-git': ['https://github.com/hollis-dev/ember-private', 'git_failed', "remote: Repository not found.\nfatal: repository 'https://github.com/hollis-dev/ember-private/' not found"]
  };
  // The view of each clone error the server answers.
  const ERR_VIEW = { bad_request: 'err-url', exists: 'err-exists', git_failed: 'err-git' };

  // What the server said: the folder and its projects, the field, the clone in progress and the last error.
  const M = {
    status: 'loading', // loading · ready · error
    reason: '', // the server's reason when the list failed
    dir: '', exists: true, projects: [],
    url: '', // the field's text, kept across a repaint and after an error
    cloning: null, // the repository being cloned: its name
    error: null, // the last clone's error: {code, message}
    notice: null, // why the last Open failed
    opening: null // the project being opened
  };

  // The repository a URL names, for the row of a clone in progress: its last part, without `.git`.
  const repoName = (url) => url.replace(/[/\s]+$/, '').replace(/\.git$/, '').split(/[/:]/).pop() || url;

  const sampled = () => PX.sampled('projects');

  // The screen's state, as the panel host's view: Loading and Error first, then the clone, then the folder.
  function viewOf() {
    if (M.status !== 'ready') return M.status;
    if (M.cloning) return 'cloning';
    if (M.error) return ERR_VIEW[M.error.code] || 'err-clone';
    if (!M.exists) return 'missing';
    return M.projects.length ? 'list' : 'empty';
  }

  // Paint the screen again in its new state; nothing when another screen is shown.
  function repaint() {
    if (sampled() || PX.state.screen !== 'projects') return;
    PX.state.views.projects = viewOf();
    PX.rerender('main');
  }

  // GET /api/projects. The first load shows Loading; a later one keeps the list on screen until the answer.
  // When the server names an open project (a tab opened with Copy browser link), the window goes to it.
  async function load(quiet) {
    if (!quiet) { M.status = 'loading'; M.reason = ''; repaint(); }
    let got;
    try {
      got = await PX.api('GET', '/api/projects');
      if (got.open) { await PX.enterProject(true); return; }
    } catch (e) {
      M.status = 'error';
      M.reason = e.message;
      repaint();
      return;
    }
    Object.assign(M, { status: 'ready', dir: got.projects_dir, exists: got.exists, projects: got.projects });
    repaint();
  }

  // Open: the project's window. A project removed since the list was shown: the reason, and the list again.
  async function open(name) {
    if (M.opening) return;
    M.opening = name;
    M.notice = null;
    repaint();
    try {
      PX.openProject(await PX.api('POST', '/api/projects/open', { name, confirm: false }), true);
      M.opening = null;
    } catch (e) {
      M.opening = null;
      M.notice = e.message;
      if (e.code === 'unreachable') repaint();
      else await load(true);
    }
  }

  // Clone: the field and Clone are unavailable while git clones; the new project then appears in the list.
  // An error stays next to the field, which keeps the URL.
  async function clone() {
    const url = M.url.trim();
    if (!url || M.cloning) return;
    M.cloning = repoName(url);
    M.error = null;
    M.notice = null;
    repaint();
    try {
      await PX.api('POST', '/api/projects/clone', { url });
      M.url = '';
      M.cloning = null;
      await load(true);
    } catch (e) {
      M.cloning = null;
      M.error = { code: e.code, message: e.message };
      repaint();
    }
  }

  /* ── Drawing ───────────────────────────────────────────────────────────────────────────────────── */

  // The field's error, next to it: the server's words, with its own folder written as the owner writes it;
  // git's own output under them.
  function errorLines(err, dir) {
    const git = err.code === 'git_failed';
    const text = git ? "git couldn't clone the repository:" : (dir ? err.message.split(dir).join(tilde(dir)) : err.message);
    return h('div', { class: 'px-projects-err', role: 'alert' },
      h('div', { class: 'px-projects-err-line' }, icon('warning-circle', { size: 15, style: 'position:relative;top:1px' }),
        h('span', { class: 'px-text' }, text)),
      git ? h('div', { class: 'px-projects-git' }, err.message) : null);
  }

  // Add from GitHub. d: {dir, url, cloning, error, live}.
  function cloneBlock(d) {
    const busy = !!d.cloning;
    const field = h('input', {
      class: 'input px-projects-url', id: 'px-projects-url', value: d.url, placeholder: 'https://github.com/owner/repository',
      disabled: busy, spellcheck: 'false', autocomplete: 'off',
      style: busy ? 'opacity:0.7' : d.error ? 'border-color:var(--px-danger)' : null,
      onInput: d.live ? (e) => { M.url = e.target.value; } : null,
      onKeydown: d.live ? (e) => { if (e.key === 'Enter') { e.preventDefault(); clone(); } } : null
    });
    const button = busy
      ? h('button', { class: 'btn btn-primary px-projects-clone', disabled: true, style: 'padding:0 14px' }, icon('circle-notch', { cls: 'px-spin' }), 'Cloning')
      : h('button', { class: 'btn btn-primary px-projects-clone', onClick: d.live ? () => clone() : null }, 'Clone');
    let below;
    if (busy) {
      below = h('div', { class: 'px-projects-progress', role: 'status' },
        h('div', { class: 'px-projects-track is-busy' }, h('div')),
        h('div', { class: 'px-projects-progress-line' }, h('span', { class: 'px-text' }, "Cloning into '" + d.cloning + "'…")));
    } else if (d.error) {
      below = errorLines(d.error, d.dir);
    } else {
      below = h('div', { class: 'px-projects-hint' }, 'Clones into ', h('span', { class: 'px-mono' }, tilde(d.dir) + '/<repository>'), ' with your git credentials.');
    }
    return h('div', { class: 'px-projects-clone-block' },
      h('label', { class: 'px-projects-label', for: 'px-projects-url' }, 'Add from GitHub'),
      h('div', { class: 'px-projects-clone-row' }, field, button),
      below);
  }

  // One repository: its name and branch as text, and Open. A detached HEAD names its commit when it is known.
  function repoRow(r, onOpen, opening) {
    const branch = r.cloning ? '—' : r.branch !== null ? r.branch : r.at ? 'detached at ' + r.at : 'detached HEAD';
    const branchIcon = r.cloning || r.branch !== null ? 'git-branch' : 'git-commit';
    return h('div', { class: 'px-projects-row px-rule-fade', dataset: { project: r.name } },
      icon(r.cloning ? 'download-simple' : 'git-fork', { size: 18, color: 'var(--px-text-muted)' }),
      h('div', { class: 'px-projects-row-main' },
        h('span', { class: 'px-projects-name' }, r.name),
        h('span', { class: 'px-projects-branch' }, icon(branchIcon, { size: 13, style: 'position:relative;top:1px' }), branch),
        r.cloning ? h('span', { class: 'px-projects-cloning' }, 'cloning…') : null),
      h('button', {
        class: 'btn btn-secondary px-projects-open', 'aria-label': 'Open ' + r.name,
        disabled: !!r.cloning || !!opening, onClick: r.cloning ? null : () => onOpen(r.name)
      }, 'Open'));
  }

  // The screen. d: {dir, exists, projects, url, cloning, error, notice, opening, live, onOpen}.
  function screen(d) {
    const rows = d.projects.map((r) => repoRow(r, d.onOpen, d.opening));
    if (d.cloning) rows.unshift(repoRow({ name: d.cloning, cloning: true }, d.onOpen, d.opening));
    const folder = tilde(d.dir);
    return h('div', { class: 'px-projects px-scroll' },
      h('div', { class: 'px-projects-in' },
        h('div', { class: 'px-projects-head' },
          h('div', { class: 'px-projects-title' }, 'Projects'),
          h('div', { class: 'px-muted' }, 'Git repositories in ', h('span', { class: 'px-mono12 px-text' }, folder),
            '. Opening one gives it this window; another project opens in a window of its own.')),

        cloneBlock(d),

        d.notice ? h('div', { class: 'px-projects-err px-projects-notice', role: 'alert' },
          h('div', { class: 'px-projects-err-line' }, icon('warning-circle', { size: 15, style: 'position:relative;top:1px' }),
            h('span', { class: 'px-text' }, d.notice))) : null,

        rows.length ? h('div', { class: 'px-projects-list' },
          h('div', { class: 'px-projects-list-label' }, 'Repositories', h('span', { class: 'px-projects-count' }, String(d.projects.length))),
          rows) : null,

        !rows.length && d.exists ? h('div', { class: 'px-projects-empty', style: 'gap:6px;max-width:520px;padding-top:8px' },
          icon('folder-dashed', { size: 28, color: 'var(--px-text-muted)' }),
          h('div', { class: 'px-projects-empty-title' }, 'No repositories in ' + folder + ' yet'),
          h('div', { class: 'px-projects-empty-body' }, 'Praxora lists the git repositories directly inside this folder. Clone one with Add from GitHub above, or move a repository into the folder and reload.')) : null,

        // UX.md: Add from GitHub stays when the folder is missing, since the first clone creates it.
        !rows.length && !d.exists ? h('div', { class: 'px-projects-empty', style: 'gap:8px;max-width:540px' },
          icon('folder-simple-dashed', { size: 28, color: 'var(--px-warning)' }),
          h('div', { class: 'px-projects-empty-title' }, "The projects folder doesn't exist"),
          h('div', { class: 'px-projects-empty-body' }, 'Praxora looks for projects in this folder, and there is nothing at that path:'),
          h('div', { class: 'px-projects-path' }, d.dir),
          h('div', { class: 'px-projects-empty-body' }, 'Add from GitHub creates it with the first clone.')) : null));
  }

  // The handoff's sample for a view the query names.
  function sample(v, ctx) {
    const err = SAMPLE_ERRS[v];
    return {
      dir: SAMPLE_DIR, exists: v !== 'missing', projects: v === 'empty' || v === 'missing' ? [] : SAMPLE,
      url: v === 'cloning' ? 'https://github.com/hollis-dev/ember' : err ? err[0] : '',
      cloning: v === 'cloning' ? 'ember' : null,
      error: err ? { code: err[1], message: err[2] } : null,
      notice: null, opening: null, live: false, onOpen: () => ctx.go('chat')
    };
  }

  function render(view, ctx) {
    if (sampled()) return screen(sample(view || 'list', ctx));
    return screen(Object.assign({}, M, { live: true, onOpen: open }));
  }

  PX.projectList = { load };

  PX.registerPanel({
    id: 'projects', label: 'Projects', icon: 'squares-four', noun: 'projects',
    error: "PermissionError: [Errno 13] Permission denied: '/Users/ada/Projects'",
    states: [['list', 'Repositories'], ['cloning', 'Cloning'], ['err-url', 'Clone error — not GitHub'], ['err-exists', 'Clone error — folder exists'],
      ['err-git', "Clone error — git's message"], ['empty', 'No repositories'], ['missing', 'Folder missing'], ['loading', 'Loading'], ['error', 'Error']],
    reason: () => (sampled() ? null : M.reason || null),
    retry: () => { if (!sampled()) load(); },
    render
  });
})();

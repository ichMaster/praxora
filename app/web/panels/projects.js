/* Praxora — the Projects screen (handoff §1 Projects; PraxoraProjects.dc.html): the git repositories in
 * the projects folder, Add from GitHub with its cloning and error states, the empty and folder-missing
 * states. Sample data only (v0.1); the shell draws Loading and Error.
 */
'use strict';

(function () {
  const { h, icon } = PX;

  const REPOS = [
    { name: 'stoa', branch: 'main' },
    { name: 'praxora', branch: 'trial/v0.7' },
    { name: 'lumen-docs', branch: 'main' },
    { name: 'kiln', branch: 'develop' },
    { name: 'atlas-cli', branch: 'detached at 9c1e04b', detached: true },
    { name: 'field-notes', branch: 'main' }
  ];
  const ERRS = {
    'err-url': { url: 'gitlab.com/hollis-dev/ember', text: "That isn't a GitHub repository URL. Use https://github.com/owner/repository or git@github.com:owner/repository.git." },
    'err-exists': { url: 'https://github.com/hollis-dev/stoa', text: '~/Projects/stoa already exists. Move or rename that folder to clone this repository.' },
    'err-git': {
      url: 'https://github.com/hollis-dev/ember-private', text: "git couldn't clone the repository:",
      git: "remote: Repository not found.\nfatal: repository 'https://github.com/hollis-dev/ember-private/' not found"
    }
  };

  function cloneBlock(v) {
    const isError = v.startsWith('err-');
    const isCloning = v === 'cloning';
    const err = ERRS[v] || {};
    let row;
    if (isCloning) {
      row = [
        h('input', { class: 'input px-projects-url', value: 'https://github.com/hollis-dev/ember', disabled: true, style: 'opacity:0.7' }),
        h('button', { class: 'btn btn-primary px-projects-clone', disabled: true, style: 'padding:0 14px' }, icon('circle-notch', { cls: 'px-spin' }), 'Cloning')
      ];
    } else if (isError) {
      row = [
        h('input', { class: 'input px-projects-url', value: err.url, style: 'border-color:var(--px-danger)' }),
        h('button', { class: 'btn btn-primary px-projects-clone' }, 'Clone')
      ];
    } else {
      row = [
        h('input', { class: 'input px-projects-url', placeholder: 'https://github.com/owner/repository' }),
        h('button', { class: 'btn btn-primary px-projects-clone' }, 'Clone')
      ];
    }
    let below;
    if (isCloning) {
      below = h('div', { class: 'px-projects-progress' },
        h('div', { class: 'px-projects-track' }, h('div', { style: 'width:64%' })),
        h('div', { class: 'px-projects-progress-line' },
          h('span', { class: 'px-text' }, "Cloning into 'ember'…"),
          h('span', null, 'Receiving objects: 64% (1203/1880), 3.21 MiB | 4.10 MiB/s')));
    } else if (isError) {
      below = h('div', { class: 'px-projects-err' },
        h('div', { class: 'px-projects-err-line' }, icon('warning-circle', { size: 15, style: 'position:relative;top:1px' }),
          h('span', { class: 'px-text' }, err.text)),
        err.git ? h('div', { class: 'px-projects-git' }, err.git) : null);
    } else {
      below = h('div', { class: 'px-projects-hint' }, 'Clones into ', h('span', { class: 'px-mono' }, '~/Projects/<repository>'), ' with your git credentials.');
    }
    return h('div', { class: 'px-projects-clone-block' },
      h('label', { class: 'px-projects-label' }, 'Add from GitHub'),
      h('div', { class: 'px-projects-clone-row' }, row),
      below);
  }

  function repoRow(r, ctx) {
    return h('div', { class: 'px-projects-row px-rule-fade' },
      icon(r.icon, { size: 18, color: 'var(--px-text-muted)' }),
      h('div', { class: 'px-projects-row-main' },
        h('span', { class: 'px-projects-name' }, r.name),
        h('span', { class: 'px-projects-branch' }, icon(r.branchIcon, { size: 13, style: 'position:relative;top:1px' }), r.branch),
        r.cloning ? h('span', { class: 'px-projects-cloning' }, 'cloning…') : null),
      h('button', { class: 'btn btn-secondary px-projects-open', disabled: !!r.cloning, onClick: r.cloning ? null : () => ctx.go('chat') }, 'Open'));
  }

  function render(view, ctx) {
    const v = view || 'list';
    const isError = v.startsWith('err-');
    const hasList = v === 'list' || v === 'cloning' || isError;
    let repos = REPOS.map((r) => ({ name: r.name, branch: r.branch, icon: 'git-fork', branchIcon: r.detached ? 'git-commit' : 'git-branch' }));
    if (v === 'cloning') repos = [{ name: 'ember', branch: '—', icon: 'download-simple', branchIcon: 'git-branch', cloning: true }].concat(repos);

    return h('div', { class: 'px-projects px-scroll' },
      h('div', { class: 'px-projects-in' },
        h('div', { class: 'px-projects-head' },
          h('div', { class: 'px-projects-title' }, 'Projects'),
          h('div', { class: 'px-muted' }, 'Git repositories in ', h('span', { class: 'px-mono12 px-text' }, '~/Projects'),
            '. Opening one gives it this window; another project opens in a window of its own.')),

        cloneBlock(v),

        hasList ? h('div', { class: 'px-projects-list' },
          h('div', { class: 'px-projects-list-label' }, 'Repositories', h('span', { class: 'px-projects-count' }, String(REPOS.length))),
          repos.map((r) => repoRow(r, ctx))) : null,

        v === 'empty' ? h('div', { class: 'px-projects-empty', style: 'gap:6px;max-width:520px;padding-top:8px' },
          icon('folder-dashed', { size: 28, color: 'var(--px-text-muted)' }),
          h('div', { class: 'px-projects-empty-title' }, 'No repositories in ~/Projects yet'),
          h('div', { class: 'px-projects-empty-body' }, 'Praxora lists the git repositories directly inside this folder. Clone one with Add from GitHub above, or move a repository into the folder and reload.')) : null,

        // UX.md: Add from GitHub stays when the folder is missing, since the first clone creates it.
        v === 'missing' ? h('div', { class: 'px-projects-empty', style: 'gap:8px;max-width:540px' },
          icon('folder-simple-dashed', { size: 28, color: 'var(--px-warning)' }),
          h('div', { class: 'px-projects-empty-title' }, "The projects folder doesn't exist"),
          h('div', { class: 'px-projects-empty-body' }, 'Praxora looks for projects in this folder, and there is nothing at that path:'),
          h('div', { class: 'px-projects-path' }, '/Users/ada/Projects'),
          h('div', { class: 'px-projects-empty-body' }, 'Add from GitHub creates it with the first clone.')) : null));
  }

  PX.registerPanel({
    id: 'projects', label: 'Projects', icon: 'squares-four', noun: 'projects',
    error: "PermissionError: [Errno 13] Permission denied: '/Users/ada/Projects'",
    states: [['list', 'Repositories'], ['cloning', 'Cloning'], ['err-url', 'Clone error — not GitHub'], ['err-exists', 'Clone error — folder exists'],
      ['err-git', "Clone error — git's message"], ['empty', 'No repositories'], ['missing', 'Folder missing'], ['loading', 'Loading'], ['error', 'Error']],
    render
  });
})();

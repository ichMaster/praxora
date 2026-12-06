/* Praxora — the page's shell: the window frame (header, rail, docks, overlays) and the panel host.
 *
 * v0.1 is the static page made from the design handoff (specification/design/): every screen and state,
 * on sample data written into the page, with no server and no request. A switcher (the "States" button,
 * or the query string) picks the screen, the state and the window-level switches. v0.4 connects the page
 * to the server; each later phase replaces the sample data of its panel.
 *
 * Rules: plain JavaScript, no framework, no build step, no CDN. Content goes into the page as text nodes
 * (PX.h), never as HTML.
 */
'use strict';

(function () {
  const PX = (window.PX = window.PX || {});

  /* ── DOM helpers ───────────────────────────────────────────────────────────────────────────────── */

  // h(tag, props, ...children): children are nodes, strings (added as text), arrays, or null/false.
  // props: class (string or array), style (string, or object; "--x" keys allowed), on: {event: fn},
  // onClick-style keys, dataset, and any attribute (true → empty attribute, false/null → none).
  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    if (props) {
      for (const k of Object.keys(props)) {
        const v = props[k];
        if (v == null || v === false) continue;
        if (k === 'class') el.className = Array.isArray(v) ? v.filter(Boolean).join(' ') : v;
        else if (k === 'style') {
          if (typeof v === 'string') el.style.cssText = v;
          else for (const p of Object.keys(v)) if (v[p] != null) el.style.setProperty(p.startsWith('--') ? p : kebab(p), v[p]);
        } else if (k === 'on') for (const ev of Object.keys(v)) el.addEventListener(ev, v[ev]);
        else if (k.length > 2 && k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2).toLowerCase(), v);
        else if (k === 'dataset') Object.assign(el.dataset, v);
        else if (v === true) el.setAttribute(k, '');
        else el.setAttribute(k, String(v));
      }
    }
    add(el, kids);
    return el;
  }
  function add(el, kids) {
    for (const c of kids) {
      if (c == null || c === false || c === true) continue;
      if (Array.isArray(c)) add(el, c);
      else el.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return el;
  }
  const kebab = (s) => s.replace(/[A-Z]/g, (m) => '-' + m.toLowerCase());

  // icon('git-branch'), icon('warning-octagon', {fill: true, size: 15, cls: 'px-spin', style: '…'})
  function icon(name, o) {
    o = o || {};
    const cls = (o.fill ? 'ph-fill ph-' : 'ph ph-') + name + (o.cls ? ' ' + o.cls : '');
    const st = (o.size ? 'font-size:' + o.size + 'px;' : '') + (o.color ? 'color:' + o.color + ';' : '') + (o.style || '');
    return h('i', { class: cls, style: st || null, 'aria-hidden': 'true' });
  }

  // The box glyph of the dock places: a small outlined box with one side filled.
  const FILL = {
    left: 'left:0;top:0;bottom:0;width:38%', right: 'right:0;top:0;bottom:0;width:38%',
    bottom: 'left:0;right:0;bottom:0;height:40%',
    main: 'left:1.5px;right:1.5px;top:1.5px;bottom:1.5px;border-radius:1px;opacity:0.45'
  };
  function boxGlyph(where, w, hgt, border, radius) {
    return h('span', { class: 'px-box', style: `width:${w}px;height:${hgt}px;border-width:${border}px;border-radius:${radius}px` },
      h('span', { class: 'px-box-fill', style: FILL[where] }));
  }

  /* ── Shared panel pieces (handoff §Panel-common patterns) ──────────────────────────────────────── */

  function loading(noun) {
    return h('div', { class: 'px-loading' },
      h('div', { class: 'px-loading-line' }, icon('circle-notch', { cls: 'px-spin' }), 'Loading ' + noun + '…'),
      h('div', { class: 'px-skeleton' }, [62, 88, 74, 41, 80, 55].map((w) => h('div', { style: 'width:' + w + '%' }))));
  }
  function errorBlock(noun, reason, compact) {
    return h('div', { class: 'px-error px-scroll', style: 'padding:' + (compact ? '28px 20px' : '40px 48px') },
      h('div', { class: 'px-error-in' },
        icon('warning-circle', { size: 24, color: 'var(--px-danger)' }),
        h('div', { class: 'px-error-title' }, "Couldn't load " + noun),
        h('div', { class: 'px-muted' }, 'The server answered:'),
        h('div', { class: 'px-error-reason' }, reason),
        h('div', { class: 'px-muted' }, 'Other panels keep working.'),
        h('div', null, h('button', { class: 'btn btn-secondary', style: 'font-size:13px' }, 'Try again'))));
  }
  // empty({icon, iconColor, title, body: string|node|array, actions: [nodes], maxWidth})
  function empty(o) {
    return h('div', { class: 'px-empty', style: o.maxWidth ? 'max-width:' + o.maxWidth + 'px' : null },
      icon(o.icon, { size: 28, color: o.iconColor || 'var(--px-text-muted)' }),
      h('div', { class: 'px-empty-title' }, o.title),
      o.body ? h('div', { class: 'px-empty-body' }, o.body) : null,
      o.actions && o.actions.length ? h('div', { class: 'px-empty-actions' }, o.actions) : null);
  }
  const sectionLabel = (text, extra) => h('div', { class: 'px-section-label' }, text, extra || null);

  // The step list of a skill's run (second handoff, PraxoraSteps.dc.html), shared by the Spec panel and the
  // Pipeline panel's onboarding. steps: [{name, status, detail, start, dur, commit, canRun, reason,
  // reasonLabel}]; o: {compact, busy, go}. A done step with canRun has Run step, unavailable while the chat
  // turn runs.
  const STEP = {
    planned: ['circle', '', 'var(--px-text-faint)', 'planned'],
    running: ['circle-notch', 'px-spin', 'var(--px-accent-text)', 'running'],
    held: ['pause-circle', '', 'var(--px-warning)', 'held'],
    done: ['check-circle', '', 'var(--px-success)', 'done'],
    failed: ['x-circle', '', 'var(--px-danger)', 'failed'],
    stopped: ['stop-circle', '', 'var(--px-warning)', 'stopped']
  };
  function steps(list, o) {
    const commitLink = (s) => h('a', { class: 'px-steps-commit', role: 'link', tabindex: '0', title: 'Open in Commits',
      onClick: () => o.go('commits', 'commit') }, icon('git-commit', { size: 12 }), s.commit);
    return h('div', { class: ['px-steps', o.compact && 'is-compact'] },
      o.compact ? null : h('div', { class: 'px-steps-head' },
        h('span', null, 'Step'), h('span', null, 'Status'), h('span', null, 'Started'),
        h('span', { style: 'text-align:right' }, 'Time'), h('span', null, 'Commit'), h('span')),
      list.map((s, i) => {
        const st = STEP[s.status] || STEP.planned;
        const strong = s.status === 'held' || s.status === 'running';
        return h('div', { class: ['px-steps-row', s.status === 'held' && 'is-held'] },
          h('div', { class: 'px-steps-grid' },
            h('span', { class: 'px-steps-name' },
              h('span', { class: 'px-steps-n' }, String(i + 1)),
              icon(st[0], { cls: st[1] || null, size: 15, color: st[2], style: 'flex:none' }),
              h('span', { class: ['px-nowrap', strong && 'px-steps-strong'] }, s.name),
              h('span', { class: 'px-steps-detail' }, s.detail || '')),
            h('span', { class: 'px-steps-st', style: { color: st[2] } }, st[3]),
            o.compact ? null : h('span', { class: 'px-steps-time' }, s.start || ''),
            h('span', { class: 'px-steps-time', style: 'text-align:right' }, s.dur || ''),
            o.compact ? null : h('span', { style: 'min-width:0' }, s.commit ? commitLink(s) : null),
            h('span', { class: 'px-steps-act' }, s.canRun && s.status === 'done'
              ? h('button', { class: 'btn btn-ghost px-steps-run', disabled: !!o.busy,
                  title: o.busy ? 'Available when the chat turn ends' : 'Run this step again' }, icon('play'), 'Run step')
              : null)),
          s.reason ? h('div', { class: 'px-steps-reason' }, h('span', { style: { color: st[2] } }, s.reasonLabel), ' ', s.reason) : null,
          o.compact && s.commit ? h('div', { class: 'px-steps-reason' }, commitLink(s)) : null);
      }));
  }

  Object.assign(PX, { h, add, icon, boxGlyph, loading, errorBlock, empty, sectionLabel, steps, FILL });

  /* ── Panels ────────────────────────────────────────────────────────────────────────────────────── */

  // registerPanel({id, label, icon, noun, error, states: [[view, label]…], render(view, ctx) → Node})
  // ctx: {compact, mode, models…, go(panel, view), pickMode(mode), rerender(), where, app}
  PX.panels = {};
  PX.registerPanel = (def) => { PX.panels[def.id] = def; };

  const RAIL = [
    { id: 'chat', label: 'Chat', icon: 'chat-circle-text' },
    { id: 'files', label: 'Files', icon: 'folder-simple' },
    { id: 'commits', label: 'Commits', icon: 'git-commit' },
    { id: 'terminal', label: 'Terminal', icon: 'terminal-window' },
    { id: 'documents', label: 'Documents', icon: 'book-open-text' },
    { id: 'decisions', label: 'Decisions', icon: 'signpost' },
    { id: 'roadmap', label: 'Roadmap', icon: 'map-trifold' },
    { id: 'run', label: 'Run', icon: 'pulse' },
    { id: 'pipeline', label: 'Pipeline', icon: 'package' },
    { id: 'spec', label: 'Spec', icon: 'file-text' }
  ];
  const FUTURE = [
    { label: 'Validation', icon: 'seal-check', title: 'Validation — later version' },
    { label: 'Deploy', icon: 'rocket-launch', title: 'Deploy — later version' }
  ];
  const MODES = {
    default: ['Default', 'shield-check', false], accept: ['Accept edits', 'pencil-simple-line', false],
    plan: ['Plan', 'compass', false], bypass: ['Bypass permissions', 'warning-octagon', true]
  };
  const SIDES = { left: 'on the left', right: 'on the right', bottom: 'at the bottom', main: 'in the main area' };
  const labelOf = (id) => (RAIL.find((p) => p.id === id) || {}).label;
  PX.RAIL = RAIL;
  PX.MODES = MODES;

  /* ── State ─────────────────────────────────────────────────────────────────────────────────────── */

  const NO_DOCKS = { left: null, right: null, bottom: null };
  const DEFAULT_VIEWS = {
    projects: 'list', chat: 'running', files: 'code', commits: 'commit', terminal: 'running',
    documents: 'doc', decisions: 'queue', roadmap: 'roadmap', run: 'active', pipeline: 'update', spec: 'held-table'
  };
  const LAYOUTS = [
    ['one', 'One panel', { screen: 'chat', docks: NO_DOCKS }],
    ['right-chat', 'Chat on the right', { screen: 'files', docks: { left: null, right: 'chat', bottom: null }, views: { files: 'code', chat: 'ended' } }],
    ['bottom-term', 'Terminal at the bottom', { screen: 'chat', docks: { left: null, right: null, bottom: 'terminal' }, views: { chat: 'ended', terminal: 'running' } }],
    ['full', 'Left, right and bottom', { screen: 'chat', docks: { left: 'commits', right: 'files', bottom: 'terminal' }, views: { chat: 'running', files: 'code', commits: 'commit', terminal: 'running' } }],
    ['menu', 'Dock menu (right-click)', { screen: 'chat', docks: { left: null, right: null, bottom: 'terminal' }, views: { chat: 'ended', terminal: 'running' }, menu: 'files' }],
    ['drag', 'Dragging onto an edge', { screen: 'chat', docks: NO_DOCKS, views: { chat: 'ended' }, dragging: 'files', dropHover: 'right' }],
    ['pipeline-right', 'Pipeline on the right', { screen: 'chat', docks: { left: null, right: 'pipeline', bottom: null }, views: { chat: 'ended', pipeline: 'update' } }],
    ['pipeline-right-plan', 'Pipeline plan, docked', { screen: 'chat', docks: { left: null, right: 'pipeline', bottom: null }, views: { chat: 'ended', pipeline: 'plan-diff' } }],
    ['spec-right-table', 'Spec on the right — table', { screen: 'chat', docks: { left: null, right: 'spec', bottom: null }, views: { chat: 'running', spec: 'held-table' } }],
    ['spec-right-comparison', 'Spec on the right — comparison', { screen: 'documents', docks: { left: null, right: 'spec', bottom: null }, views: { documents: 'doc', chat: 'running', spec: 'held-comparison' } }],
    ['spec-left-points', 'Spec on the left — open points', { screen: 'chat', docks: { left: 'spec', right: null, bottom: null }, views: { chat: 'running', spec: 'held-points' } }]
  ];
  // The Spec and Pipeline states that belong to a running chat turn: a run is a turn, and a held step waits
  // inside it. Picking one in the switcher sets the chat running, and picking another sets it ended.
  const RUNNINGISH = { spec: ['running', 'held-points', 'held-table', 'held-comparison', 'start-busy'], pipeline: ['onboard'] };
  const CHAT_BUSY = ['running', 'permission', 'waiting'];
  function syncChat(screen, view) {
    const rn = RUNNINGISH[screen];
    if (!rn) return;
    const want = rn.includes(view);
    if (want !== CHAT_BUSY.includes(S.views.chat)) S.views.chat = want ? 'running' : 'ended';
  }
  const GLOBALS = [
    { key: 'theme', label: 'Theme', opts: [['system', 'System'], ['dark', 'Dark'], ['light', 'Light']] },
    { key: 'conn', label: 'Connection', opts: [['ok', 'Connected'], ['lost', 'Reconnecting'], ['gone', 'Server gone']] },
    { key: 'mode', label: 'Permission mode', opts: [['default', 'Default'], ['accept', 'Accept'], ['plan', 'Plan'], ['bypass', 'Bypass']] },
    { key: 'update', label: 'Update notice', opts: [['none', 'None'], ['shown', 'Shown'], ['open', 'Open']] },
    { key: 'head', label: 'HEAD', opts: [['main', 'main'], ['trial', 'trial/v0.7'], ['v018', 'trial/v0.18'], ['detached', 'Detached']] }
  ];

  const S = {
    screen: 'chat', theme: 'system', conn: 'ok', mode: 'default', update: 'shown', head: 'main',
    views: Object.assign({}, DEFAULT_VIEWS), docks: Object.assign({}, NO_DOCKS),
    sizes: { left: 300, right: 460, bottom: 250 }, layout: 'one', menu: null, dragging: null, dropHover: null,
    themeMenu: false, index: false
  };
  PX.state = S;

  // The query string sets the state directly: ?screen=chat&view=permission&theme=light&conn=lost&mode=bypass
  // &update=open&head=detached&layout=full&index=1 (used for screenshots).
  function readQuery() {
    const q = new URLSearchParams(location.search);
    if (q.get('layout')) pickLayout(q.get('layout'), true);
    if (q.get('screen')) S.screen = q.get('screen');
    if (q.get('view')) { S.views[S.screen] = q.get('view'); syncChat(S.screen, q.get('view')); }
    for (const g of GLOBALS) if (q.get(g.key)) S[g.key] = q.get(g.key);
    if (q.get('index') === '1') S.index = true;
    if (q.get('thememenu') === '1') S.themeMenu = true;
  }

  function whereIs(id) {
    return Object.keys(S.docks).find((k) => S.docks[k] === id) || (S.screen === id ? 'main' : null);
  }
  function go(screen, view) {
    if (view) S.views[screen] = view;
    const docked = Object.values(S.docks).includes(screen);
    if (!docked) S.screen = screen;
    S.menu = null;
    render();
  }
  function dock(id, where) {
    if (!id) return;
    for (const k of Object.keys(S.docks)) if (S.docks[k] === id) S.docks[k] = null;
    if (where === 'main') S.screen = id;
    else if (where) {
      S.docks[where] = id;
      if (S.screen === id) S.screen = (RAIL.find((p) => p.id !== id && !Object.values(S.docks).includes(p.id)) || RAIL[0]).id;
    }
    S.menu = null; S.dragging = null; S.dropHover = null; S.layout = null;
    render();
  }
  function pickLayout(id, quiet) {
    const L = (LAYOUTS.find((x) => x[0] === id) || LAYOUTS[0])[2];
    S.screen = L.screen; S.docks = Object.assign({}, L.docks); Object.assign(S.views, L.views || {});
    S.menu = L.menu || null; S.dragging = L.dragging || null; S.dropHover = L.dropHover || null; S.layout = id;
    if (!quiet) render();
  }
  function pickMode(m) {
    if (m === 'bypass') go('chat', 'bypass');
    else { S.mode = m; go('chat', 'running'); }
  }
  PX.go = go;
  PX.dock = dock;
  PX.pickMode = pickMode;

  /* ── Rendering ─────────────────────────────────────────────────────────────────────────────────── */

  let root;
  function applyTheme() {
    const sys = window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', S.theme === 'system' ? sys : S.theme);
  }

  function render() {
    applyTheme();
    const isProjects = S.screen === 'projects';
    const frame = h('div', { class: 'px-window' },
      isProjects ? projectsFrame() : projectFrame(),
      S.themeMenu ? themeMenu() : null,
      S.conn === 'gone' ? serverGone() : null);
    root.replaceChildren(frame, mockSwitcher());
  }
  PX.rerender = render;

  function ctxFor(id, where, compact) {
    return { compact, where, mode: S.mode, go, pickMode, rerender: render, dock, app: S, chatBusy: CHAT_BUSY.includes(S.views.chat) };
  }

  function panelHost(id, view, compact, where) {
    const def = PX.panels[id];
    let body;
    if (!def) body = h('div', { class: 'px-missing' }, 'Panel "' + id + '" is not built yet.');
    else if (view === 'loading') body = loading(def.noun);
    else if (view === 'error') body = errorBlock(def.noun, def.error, compact);
    else body = def.render(view, ctxFor(id, where, compact));
    return h('div', { class: 'px-panel-host' + (compact ? ' px-compact' : ''), dataset: { panel: id, view } }, body);
  }

  function reconnectBanner(withReply) {
    return h('div', { class: 'px-banner' },
      icon('arrows-clockwise', { cls: 'px-spin' }),
      h('span', { class: 'px-text' }, 'Connection to Praxora lost — reconnecting (attempt 3).'),
      h('span', { class: 'px-muted' }, "You're seeing the last state it sent, at 14:06:12." + (withReply ? ' A running reply resumes where it left off.' : '')));
  }

  function projectsFrame() {
    const view = S.views.projects;
    return [
      h('div', { class: 'px-header' },
        h('span', { class: 'px-header-name' }, 'Praxora'),
        h('span', { class: 'px-faint' }, '/'),
        h('span', { class: 'px-muted' }, 'Projects'),
        h('span', { style: 'flex:1' }),
        S.conn === 'lost' ? h('span', { class: 'px-conn' }, icon('wifi-slash'), 'Reconnecting') : null,
        themeButton()),
      S.conn === 'lost' ? reconnectBanner(false) : null,
      h('div', { class: 'px-body-projects' }, panelHost('projects', view, false, 'main'))
    ];
  }

  function header() {
    const head = { main: ['git-branch', 'main'], trial: ['git-branch', 'trial/v0.7'], v018: ['git-branch', 'trial/v0.18'], detached: ['git-commit', 'detached at 4f2a9c1'] }[S.head] || ['git-branch', 'main'];
    const m = MODES[S.mode] || MODES.default;
    const openModeMenu = () => go('chat', 'mode');
    return h('div', { class: 'px-header' },
      h('div', { class: 'px-header-left' },
        h('span', { class: 'px-header-name' }, 'stoa'),
        h('span', { class: 'px-header-branch' }, icon(head[0], { size: 14 }), head[1])),
      h('span', { class: 'px-vdiv' }),
      S.mode === 'bypass'
        ? h('button', { class: 'px-chip-bypass', onClick: openModeMenu },
            icon('warning-octagon', { fill: true, size: 15 }), 'Bypass permissions',
            h('span', { class: 'px-chip-bypass-sub' }, '— nothing asks'))
        : h('button', { class: 'px-chip-mode', onClick: openModeMenu }, icon(m[1], { size: 14 }), m[0]),
      h('span', { style: 'flex:1' }),
      S.update !== 'none'
        ? h('button', { class: 'px-update-pill', onClick: () => { S.update = S.update === 'open' ? 'shown' : 'open'; S.themeMenu = false; render(); } },
            h('span', { class: 'px-update-dot' }), 'Project changed',
            h('span', { class: 'px-muted' }, '5 files · 2 commits'), icon('caret-down', { size: 12 }))
        : null,
      S.conn === 'lost' ? h('span', { class: 'px-conn', style: 'height:26px;padding:0 6px' }, icon('wifi-slash', { size: 14 }), 'Reconnecting') : null,
      themeButton());
  }

  // The theme button (UC-35): System follows the system's appearance; Light and Dark override it. The server
  // keeps the choice (PUT /api/settings, from v0.4); the static page keeps it until the page reloads.
  const THEMES = [['system', 'circle-half', 'System', 'Follows the system'], ['light', 'sun', 'Light', ''], ['dark', 'moon', 'Dark', '']];
  function themeButton() {
    const t = THEMES.find((x) => x[0] === S.theme) || THEMES[0];
    return h('button', { class: ['px-theme-btn', S.themeMenu && 'is-open'], title: 'Theme: ' + t[2],
      onClick: () => { S.themeMenu = !S.themeMenu; if (S.update === 'open') S.update = 'shown'; render(); } },
      icon(t[1], { size: 16 }));
  }
  function themeMenu() {
    const close = (e) => { if (e) e.preventDefault(); S.themeMenu = false; render(); };
    return [
      h('div', { class: 'px-menu-catcher', onClick: close, onContextmenu: close }),
      h('div', { class: 'px-dock-menu px-theme-menu' },
        h('div', { class: 'px-dock-menu-head' }, 'Theme'),
        THEMES.map(([id, ic, label, sub]) => h('button', { class: ['px-dock-menu-item', S.theme === id && 'is-here'],
          onClick: () => { S.theme = id; S.themeMenu = false; render(); } },
          icon(ic, { size: 15, style: 'justify-self:center' }),
          h('span', { class: 'px-theme-label' }, h('span', null, label), sub ? h('span', { class: 'px-theme-sub' }, sub) : null),
          S.theme === id ? icon('check', { size: 13, color: 'var(--px-accent-text)' }) : h('span'))),
        h('div', { class: 'px-dock-menu-foot' }, 'Praxora keeps the choice for the next launch.'))
    ];
  }

  function railItem(x) {
    const where = Object.keys(S.docks).find((k) => S.docks[k] === x.id);
    const active = S.screen === x.id && !where;
    const chatView = S.views.chat;
    const countWarn = x.id === 'chat' && chatView === 'permission' ? '2' : (x.id === 'spec' && /^held/.test(S.views.spec) ? '1' : null);
    const countAccent = x.id === 'decisions' && S.views.decisions !== 'empty' ? '7' : null;
    const dot = (x.id === 'chat' && chatView === 'running') || (x.id === 'run' && S.views.run === 'active') ||
      (x.id === 'spec' && S.views.spec === 'running') || (x.id === 'pipeline' && S.views.pipeline === 'onboard');
    return h('button', {
      class: ['px-rail-item', active && 'is-active', where && 'is-docked'],
      title: where ? x.label + ' — open ' + SIDES[where] + '. Right-click to move.' : x.label + ' — right-click or drag to open beside the main panel',
      draggable: 'true',
      onClick: () => go(x.id),
      onContextmenu: (e) => { e.preventDefault(); S.menu = x.id; render(); },
      onDragstart: (e) => {
        try { e.dataTransfer.setData('text/plain', x.id); e.dataTransfer.effectAllowed = 'move'; } catch (_) { /* ignore */ }
        setTimeout(() => { S.dragging = x.id; S.dropHover = null; S.menu = null; render(); }, 0);
      },
      onDragend: () => { if (S.dragging) { S.dragging = null; S.dropHover = null; render(); } }
    },
      active ? h('span', { class: 'px-rail-bar' }) : null,
      icon(x.icon, { size: 20 }),
      h('span', { class: 'px-rail-label' }, x.label),
      where ? h('span', { class: 'px-rail-docked' }, boxGlyph(where, 11, 9, 1.25, 2)) : null,
      countWarn ? h('span', { class: 'px-badge px-badge-warn' }, countWarn) : null,
      countAccent ? h('span', { class: 'px-badge px-badge-accent' }, countAccent) : null,
      dot ? h('span', { class: 'px-rail-dot px-pulse' }) : null);
  }

  function rail() {
    return h('div', { class: 'px-rail' },
      RAIL.map(railItem),
      h('div', { class: 'px-rail-sep' }),
      FUTURE.map((f) => h('div', { class: 'px-rail-future', title: f.title }, icon(f.icon, { size: 20 }), h('span', { class: 'px-rail-label' }, f.label))),
      h('span', { style: 'flex:1' }),
      h('div', { class: 'px-rail-future', title: 'Project switcher — later version' }, icon('squares-four', { size: 20 }), h('span', { class: 'px-rail-label' }, 'Projects')));
  }

  function dockPane(side) {
    const id = S.docks[side];
    const p = RAIL.find((x) => x.id === id);
    const moves = ['left', 'right', 'bottom'].map((w) => h('button', {
      class: ['px-dock-btn', w === side && 'is-here'],
      title: w === side ? 'Open ' + SIDES[w] + ' — here now' : 'Move ' + SIDES[w],
      onClick: () => { if (w !== side) dock(id, w); }
    }, boxGlyph(w, 14, 12, 1.5, 3)));
    const compact = side !== 'bottom';
    const size = S.sizes[side];
    const pane = h('div', { class: 'px-dock px-dock-' + side, style: side === 'bottom' ? 'height:' + size + 'px' : 'width:' + size + 'px' },
      h('div', { class: 'px-dock-inner' },
        h('div', { class: 'px-dock-head' },
          icon(p.icon, { size: 14, color: 'var(--px-text-muted)' }),
          h('span', { class: 'px-dock-label' }, p.label),
          h('span', { style: 'flex:1' }),
          moves,
          h('span', { class: 'px-dock-div' }),
          h('button', { class: 'px-dock-btn', title: 'Open in the main area', onClick: () => dock(id, 'main') }, icon('arrows-out-simple', { size: 13 })),
          h('button', { class: 'px-dock-btn', title: 'Close this panel', onClick: () => dock(id, null) }, icon('x', { size: 13 }))),
        h('div', { class: 'px-dock-body' }, panelHost(id, S.views[id], compact, side))),
      h('div', { class: 'px-resize px-resize-' + side, title: 'Drag to resize', onMousedown: (e) => startResize(e, side, pane) }));
    return pane;
  }

  function startResize(e, side, pane) {
    e.preventDefault();
    const start = side === 'bottom' ? e.clientY : e.clientX;
    const orig = S.sizes[side];
    const [min, max] = side === 'bottom' ? [140, 560] : [260, 720];
    const move = (ev) => {
      const d = (side === 'bottom' ? ev.clientY : ev.clientX) - start;
      const v = Math.max(min, Math.min(max, side === 'left' ? orig + d : orig - d));
      S.sizes[side] = v;
      if (side === 'bottom') pane.style.height = v + 'px'; else pane.style.width = v + 'px';
    };
    const up = () => { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); render(); };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', up);
  }

  const ZONES = [
    ['left', 'left:12px;top:12px;bottom:12px;width:22%'],
    ['right', 'right:12px;top:12px;bottom:12px;width:22%'],
    ['bottom', 'left:calc(22% + 24px);right:calc(22% + 24px);bottom:12px;height:30%'],
    ['main', 'left:calc(22% + 24px);right:calc(22% + 24px);top:12px;bottom:calc(30% + 24px)']
  ];
  function dropOverlay() {
    const label = labelOf(S.dragging);
    return h('div', { class: 'px-drop', onClick: () => { S.dragging = null; S.dropHover = null; render(); } },
      ZONES.map(([w, pos]) => h('div', {
        class: ['px-drop-zone', S.dropHover === w && 'is-hot'], style: pos,
        onDragover: (e) => { e.preventDefault(); if (S.dropHover !== w) { S.dropHover = w; for (const z of e.currentTarget.parentNode.children) z.classList.toggle('is-hot', z === e.currentTarget); } },
        onDrop: (e) => { e.preventDefault(); dock(S.dragging, w); }
      }, boxGlyph(w, 26, 21, 1.5, 3), h('span', null, w === 'main' ? 'Open ' + label + ' in the main area' : 'Open ' + label + ' ' + SIDES[w]))));
  }

  function dockMenu() {
    const p = RAIL.find((x) => x.id === S.menu);
    const where = whereIs(p.id);
    const top = 6 + Math.max(0, RAIL.findIndex((x) => x.id === p.id)) * 52;
    const close = (e) => { if (e) e.preventDefault(); S.menu = null; render(); };
    return [
      h('div', { class: 'px-menu-catcher', onClick: close, onContextmenu: close }),
      h('div', { class: 'px-dock-menu', style: 'left:74px;top:' + top + 'px' },
        h('div', { class: 'px-dock-menu-head' }, icon(p.icon, { size: 14 }), p.label),
        ['main', 'left', 'right', 'bottom'].map((w) => h('button', { class: ['px-dock-menu-item', where === w && 'is-here'], onClick: () => dock(p.id, w) },
          h('span', { class: 'px-dock-menu-glyph' }, boxGlyph(w, 15, 13, 1.5, 3)),
          h('span', { class: 'px-nowrap' }, w === 'main' ? 'Open in the main area' : 'Open ' + SIDES[w]),
          where === w ? icon('check', { size: 13, color: 'var(--px-accent-text)' }) : h('span'))),
        where && where !== 'main' ? [
          h('div', { class: 'px-dock-menu-sep' }),
          h('button', { class: 'px-dock-menu-item px-dock-menu-close', onClick: () => dock(p.id, null) },
            icon('x', { size: 14, color: 'var(--px-text-muted)', style: 'justify-self:center' }), h('span', null, 'Close this panel'))
        ] : null,
        h('div', { class: 'px-dock-menu-foot' }, 'Or drag the icon onto an edge of the window.'))
    ];
  }

  const UP_FILES = [
    { st: 'M', path: 'app/server/chat.py', open: true, agent: true },
    { st: 'M', path: 'app/server/files.py', agent: true },
    { st: 'A', path: 'tests/server/test_watch.py', agent: true },
    { st: 'M', path: 'README.md', agent: false },
    { st: 'D', path: 'app/web/legacy-tree.js', agent: false }
  ];
  const UP_GIT = [
    ['git-branch', 'Branch switched', 'main → trial/v0.7'],
    ['git-commit', '2 new commits', 'a41f0c2 · 9be33d1'],
    ['tag', 'Tag added', 'v0.6.2'],
    ['pencil-simple', 'Uncommitted changes in 3 files', ''],
    ['arrows-down-up', '2 ahead, 0 behind', 'origin/trial/v0.7']
  ];
  function updatePopover() {
    const stColor = { M: 'var(--px-warning)', A: 'var(--px-success)', D: 'var(--px-danger)' };
    return h('div', { class: 'px-update-pop' },
      h('div', { class: 'px-update-head' },
        h('div', { class: 'px-update-title' }, 'The project changed'),
        h('div', { class: 'px-muted', style: 'font-size:12px' }, 'Since 14:02. Every view still shows the earlier state until you update.')),
      h('div', { class: 'px-update-sec' }, 'Files · 5'),
      h('div', { class: 'px-update-list' }, UP_FILES.map((u) => h('div', { class: 'px-update-file' },
        h('span', { class: 'px-update-st', style: 'color:' + stColor[u.st] }, u.st),
        h('span', { class: 'px-update-path' }, h('span', { class: 'px-mono12 px-nowrap' }, u.path),
          u.open ? h('span', { class: 'px-update-open' }, 'open in Files') : null),
        u.agent ? h('span', { class: 'tag tag-accent px-update-tag' }, "the agent's") : h('span', { class: 'tag tag-neutral px-update-tag' }, 'made outside Praxora')))),
      h('div', { class: 'px-update-sec' }, 'Git'),
      h('div', { class: 'px-update-list', style: 'padding-bottom:10px' }, UP_GIT.map(([ic, text, detail]) => h('div', { class: 'px-update-git' },
        icon(ic, { size: 14, color: 'var(--px-text-muted)', style: 'position:relative;top:2px' }),
        h('span', null, h('span', null, text), ' ', h('span', { class: 'px-mono12 px-muted' }, detail))))),
      h('div', { class: 'px-update-foot' },
        h('span', { class: 'px-muted', style: 'flex:1;font-size:12px' }, 'Nothing in the window moves until then.'),
        h('button', { class: 'btn btn-secondary', style: 'font-size:13px', onClick: () => { S.update = 'shown'; render(); } }, 'Later'),
        h('button', { class: 'btn btn-primary', style: 'font-size:13px', onClick: () => { S.update = 'none'; render(); } }, icon('arrows-clockwise'), 'Update')));
  }

  function bypassDialog() {
    return h('div', { class: 'px-scrim' },
      h('div', { class: 'dialog', style: 'width:500px;gap:12px' },
        h('div', { style: 'display:flex;align-items:center;gap:10px' },
          icon('warning-octagon', { fill: true, size: 22, color: 'var(--px-danger)' }),
          h('span', { class: 'dialog-title', style: 'font-size:17px;white-space:nowrap' }, 'Switch to Bypass permissions?')),
        h('div', { class: 'dialog-body', style: 'font-size:13px;line-height:1.6' },
          'The agent will edit files and run commands without asking you first — no permission prompts at all — until you choose another mode. While it is on, the header shows it on every panel.'),
        h('div', { class: 'dialog-actions' },
          h('button', { class: 'btn btn-secondary', style: 'font-size:13px;white-space:nowrap', onClick: () => go('chat', 'mode') }, 'Keep Default'),
          h('button', { class: 'btn px-btn-danger', style: 'font-size:13px;white-space:nowrap', onClick: () => { S.mode = 'bypass'; go('chat', 'running'); } }, 'Bypass permissions'))));
  }

  function serverGone() {
    return h('div', { class: 'px-gone' },
      h('div', { class: 'px-gone-card' },
        icon('plugs', { size: 26, color: 'var(--px-text-muted)' }),
        h('div', { class: 'px-gone-title' }, 'Praxora is no longer running'),
        h('div', { class: 'px-gone-body' }, 'This tab was opened from the Praxora window for ',
          h('span', { class: 'px-mono12 px-text' }, 'stoa'),
          ', which has since been closed, so nothing is left to answer it. Start Praxora and open the project to carry on; this tab can be closed.')));
  }

  function projectFrame() {
    const railW = 68;
    const winW = window.innerWidth;
    const mainW = winW - railW - (S.docks.left ? S.sizes.left : 0) - (S.docks.right ? S.sizes.right : 0);
    const view = S.views[S.screen];
    return [
      header(),
      S.mode === 'bypass' ? h('div', { class: 'px-bypass-line' }) : null,
      S.conn === 'lost' ? reconnectBanner(true) : null,
      h('div', { class: 'px-body' },
        rail(),
        h('div', { class: 'px-area' },
          S.docks.left ? dockPane('left') : null,
          h('div', { class: 'px-center' },
            h('div', { class: 'px-main' }, panelHost(S.screen, view, mainW < 760, 'main')),
            S.docks.bottom ? dockPane('bottom') : null),
          S.docks.right ? dockPane('right') : null,
          S.dragging ? dropOverlay() : null),
        S.menu ? dockMenu() : null),
      S.update === 'open' ? updatePopover() : null,
      S.views.chat === 'bypass' ? bypassDialog() : null
    ];
  }

  /* ── The static page's state switcher (v0.1 only; v0.5 drops it) ───────────────────────────────── */

  function mockSwitcher() {
    const btn = h('button', { class: 'px-mock-toggle', title: 'Screens and states of the static page (`)', onClick: () => { S.index = !S.index; render(); } },
      icon(S.index ? 'x' : 'list-checks', { size: 15 }), S.index ? 'Close' : 'States');
    if (!S.index) return btn;
    const screens = [{ id: 'projects', name: 'Projects' }].concat(RAIL.map((r) => ({ id: r.id, name: r.label })));
    return h('div', { class: 'px-mock' },
      btn,
      h('div', { class: 'px-mock-panel px-scroll' },
        h('div', { class: 'px-mock-title' }, 'Praxora v0 — static page'),
        h('div', { class: 'px-mock-sub' }, 'Every screen and state, on sample data. The rail, the header chips and the links work too.'),
        GLOBALS.map((g) => h('div', { class: 'px-mock-group' },
          h('div', { class: 'px-mock-glabel' }, g.label),
          h('div', { class: 'seg', style: 'display:flex' }, g.opts.map(([v, l]) => h('label', { class: 'seg-opt px-mock-opt' },
            h('input', { type: 'radio', name: 'mock-' + g.key, checked: S[g.key] === v, onChange: () => { S[g.key] = v; render(); } }), l))))),
        screens.map((sc) => {
          const def = PX.panels[sc.id];
          const states = def ? def.states : [];
          return h('div', { class: 'px-mock-sec' },
            h('div', { class: 'px-mock-seclabel' }, sc.name),
            states.map(([v, l]) => h('button', {
              class: ['px-mock-state', S.screen === sc.id && S.views[sc.id] === v && !Object.values(S.docks).includes(sc.id) && 'is-on'],
              onClick: () => { for (const k of Object.keys(S.docks)) if (S.docks[k] === sc.id) S.docks[k] = null; syncChat(sc.id, v); go(sc.id, v); }
            }, l)));
        }),
        h('div', { class: 'px-mock-sec' },
          h('div', { class: 'px-mock-seclabel' }, 'Docked panels'),
          LAYOUTS.map(([id, l]) => h('button', { class: ['px-mock-state', S.layout === id && 'is-on'], onClick: () => pickLayout(id) }, l)))));
  }

  /* ── Start ─────────────────────────────────────────────────────────────────────────────────────── */

  PX.start = function () {
    root = document.getElementById('app');
    readQuery();
    if (window.matchMedia) window.matchMedia('(prefers-color-scheme: light)').addEventListener('change', () => { if (S.theme === 'system') applyTheme(); });
    window.addEventListener('keydown', (e) => {
      if (e.key === '`' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { S.index = !S.index; render(); }
      if (e.key === 'Escape' && (S.menu || S.themeMenu)) { S.menu = null; S.themeMenu = false; render(); }
    });
    let t;
    window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(render, 120); });
    render();
  };
})();

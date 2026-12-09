/* Praxora — the page's shell: the window frame (header, rail, docks, overlays) and the panel host.
 *
 * v0.1 made the page from the design handoff (specification/design/): every screen and state on sample
 * data. From v0.5 the server serves it (app/server/app.py) at `/#<token>`: the shell takes the launch token
 * from the URL fragment, talks to the server through `PX.api` alone, keeps the theme in the server's
 * settings, and shows when the server stops answering. The window opens on the project list from the server
 * (panels/projects.js), or straight on the project the server has open; Chat, Files, Commits and Terminal
 * open on their empty state (PRAX-020). From v0.6 the Chat panel is the server's chat, on its socket
 * (panels/chat.js, PX.socket), and a socket that drops shows the connection lost as an unanswered request
 * does (PRAX-023). Each phase replaces the sample data of its panel; until then the query string
 * (`?screen=chat&view=running&conn=lost…`) still picks a panel's sample state, for the tests and the design
 * checks.
 *
 * Rules: plain JavaScript, no framework, no build step, no CDN. Content goes into the page as text nodes
 * (PX.h), never as HTML; `h` refuses what would run script (code review v0.1, finding 2), and the server's
 * Content-Security-Policy refuses any inline script (finding 3). The window is built once and patched part
 * by part (finding 1).
 */
'use strict';

(function () {
  const PX = (window.PX = window.PX || {});

  /* ── DOM helpers ───────────────────────────────────────────────────────────────────────────────── */

  // The schemes a link or a source may use; a relative URL or a `#` fragment has none.
  const SAFE_SCHEMES = /^(https?|vscode|mailto):/i;
  const ANY_SCHEME = /^[a-z][a-z0-9+.-]*:/i;
  const URL_ATTRS = new Set(['href', 'src', 'action', 'formaction', 'xlink:href', 'poster']);
  // Whether `value` is a URL `h` may put in a link or a source. Browsers drop spaces and control characters
  // inside a URL's scheme (`java\tscript:`), so the check drops them too before it reads the scheme.
  function safeUrl(value) {
    const s = String(value).replace(/[\u0000- \u007f-\u009f]/g, '');
    return !ANY_SCHEME.test(s) || SAFE_SCHEMES.test(s);
  }
  PX.safeUrl = safeUrl;

  // h(tag, props, ...children): children are nodes, strings (added as text), arrays, or null/false.
  // props: class (string or array), style (string, or object; "--x" keys allowed), on: {event: fn},
  // onClick-style keys, dataset, and any attribute (true → empty attribute, false/null → none).
  // Refused, with an Error: an `on…` key whose value is not a function (it would become an inline handler),
  // a URL in `href` or `src` with a scheme other than http, https, vscode or mailto, and `srcdoc`.
  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    if (props) {
      for (const k of Object.keys(props)) {
        const v = props[k];
        if (v == null || v === false) continue;
        const name = k.toLowerCase();
        if (k === 'class') el.className = Array.isArray(v) ? v.filter(Boolean).join(' ') : v;
        else if (k === 'style') {
          if (typeof v === 'string') el.style.cssText = v;
          else for (const p of Object.keys(v)) if (v[p] != null) el.style.setProperty(p.startsWith('--') ? p : kebab(p), v[p]);
        } else if (k === 'on') {
          for (const ev of Object.keys(v)) {
            if (typeof v[ev] !== 'function') throw new TypeError('h(): the handler of "' + ev + '" is not a function');
            el.addEventListener(ev, v[ev]);
          }
        } else if (name.startsWith('on')) {
          if (typeof v !== 'function') throw new TypeError('h(): "' + k + '" takes a function, never a string');
          el.addEventListener(name.slice(2), v);
        } else if (k === 'dataset') Object.assign(el.dataset, v);
        else if (name === 'srcdoc') throw new TypeError('h(): srcdoc is never set');
        else if (URL_ATTRS.has(name) && v !== true && !safeUrl(v)) throw new TypeError('h(): "' + k + '" refuses the URL ' + JSON.stringify(String(v)));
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
  // errorBlock(noun, reason, compact, retry): Try again calls `retry`, when the panel gives one.
  function errorBlock(noun, reason, compact, retry) {
    return h('div', { class: 'px-error px-scroll', style: 'padding:' + (compact ? '28px 20px' : '40px 48px') },
      h('div', { class: 'px-error-in' },
        icon('warning-circle', { size: 24, color: 'var(--px-danger)' }),
        h('div', { class: 'px-error-title' }, "Couldn't load " + noun),
        h('div', { class: 'px-muted' }, 'The server answered:'),
        h('div', { class: 'px-error-reason' }, reason),
        h('div', { class: 'px-muted' }, 'Other panels keep working.'),
        h('div', null, h('button', { class: 'btn btn-secondary', style: 'font-size:13px', onClick: retry || null }, 'Try again'))));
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
  // A folder in a home folder, as the owner writes it in a sentence: `/Users/<name>/…` or `/home/<name>/…`
  // becomes `~/…`. The server sends absolute paths (CONTRACTS.md §Conventions); a path box shows them so.
  const tilde = (path) => String(path).replace(/^\/(?:Users|home)\/[^/]+(?=\/|$)/, '~');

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

  Object.assign(PX, { h, add, icon, boxGlyph, loading, errorBlock, empty, sectionLabel, steps, tilde, FILL });

  /* ── Panels ────────────────────────────────────────────────────────────────────────────────────── */

  // registerPanel({id, label, icon, noun, error, states: [[view, label]…], render(view, ctx) → Node,
  //   reason() → string|null, retry(), view() → string|null, open(project)}): the Error view shows
  //   `reason()` when the panel has the server's reason, else the sample `error`; its Try again calls `retry`.
  //   A panel on the server's data (the chat, PRAX-023) has `open`, called when a project opens unless the
  //   query chose its view, and `view`, its own view from the server's data: while it gives one, a view
  //   asked of `go` is not taken.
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

  // `project` is the open project (GET /api/project: {name, root, branch, head}) once the server names one
  // (PRAX-020, openProject): the header and the empty panels show it; until then they show the sample
  // project. The window starts on the project list.
  const S = {
    screen: 'projects', theme: 'system', conn: 'ok', mode: 'default', update: 'shown', head: 'main',
    views: Object.assign({}, DEFAULT_VIEWS), docks: Object.assign({}, NO_DOCKS),
    sizes: { left: 300, right: 460, bottom: 250 }, layout: 'one', menu: null, dragging: null, dropHover: null,
    themeMenu: false, project: null
  };
  PX.state = S;
  const SIZE_LIMITS = { left: [260, 720], right: [260, 720], bottom: [140, 560] };
  PX.SIZE_LIMITS = SIZE_LIMITS;

  // The query string sets the state directly, for the tests and the design checks: ?screen=chat
  // &view=permission&theme=light&conn=lost&mode=bypass&update=open&head=detached&layout=full&thememenu=1.
  // A window-level key it sets (`forced`) stays as the query says: the server's theme does not replace a
  // theme the query chose, and a forced `conn` is not the connection's. `PX.query` keeps the query's keys,
  // so a panel connected to the server can tell a sample state the query asked for (`view`) from its own.
  // The panels whose view the query chose (`view`, or a layout's views) are in `sampled`: they show that
  // sample state, never their own.
  const forced = new Set();
  const sampled = new Set();
  PX.query = Object.freeze({});
  PX.sampled = (id) => sampled.has(id);
  function readQuery() {
    const q = new URLSearchParams(location.search);
    PX.query = Object.freeze(Object.fromEntries(q));
    if (q.get('layout')) {
      pickLayout(q.get('layout'), true);
      for (const id of Object.keys((LAYOUTS.find((x) => x[0] === q.get('layout')) || LAYOUTS[0])[2].views || {})) sampled.add(id);
    }
    if (q.get('screen')) S.screen = q.get('screen');
    if (q.get('view')) { S.views[S.screen] = q.get('view'); sampled.add(S.screen); syncChat(S.screen, q.get('view')); }
    for (const g of GLOBALS) if (q.get(g.key)) { S[g.key] = q.get(g.key); forced.add(g.key); }
    if (q.get('thememenu') === '1') S.themeMenu = true;
  }

  function whereIs(id) {
    return Object.keys(S.docks).find((k) => S.docks[k] === id) || (S.screen === id ? 'main' : null);
  }
  // The part that shows panel `id`: `main`, or the dock it is in (`dock-left` …).
  function partOf(id) {
    const where = whereIs(id);
    return where && where !== 'main' ? 'dock-' + where : 'main';
  }
  // Show panel `screen` (in its dock when it is docked), in `view`. The panel is painted again even when its
  // view is the same: a panel may keep state of its own that the click changed. A panel that has a view of
  // its own from the server's data keeps it.
  function go(screen, view) {
    const def = PX.panels[screen];
    if (view && !(def && def.view && def.view())) S.views[screen] = view;
    const docked = Object.values(S.docks).includes(screen);
    if (!docked) S.screen = screen;
    S.menu = null;
    render(partOf(screen));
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

  /* ── The server: the token, the one request function and the connection ────────────────────────── */

  // The launch token reaches the page in the URL fragment (`/#<token>`), which no request carries. The page
  // keeps it in the tab's sessionStorage, so a reload of the tab still has it, clears the fragment from the
  // address bar, and sends it only in the Authorization header of `api`, never in a URL.
  const TOKEN_KEY = 'praxora-token';
  let token = '';
  function takeToken() {
    let fromUrl = location.hash.slice(1);
    try { fromUrl = decodeURIComponent(fromUrl); } catch (_) { /* kept as it is */ }
    if (fromUrl) {
      token = fromUrl;
      try { sessionStorage.setItem(TOKEN_KEY, token); } catch (_) { /* storage refused: the token stays in memory */ }
      history.replaceState(history.state, '', location.pathname + location.search);
    } else {
      try { token = sessionStorage.getItem(TOKEN_KEY) || ''; } catch (_) { token = ''; }
    }
  }

  class ApiError extends Error {
    constructor(status, code, message) {
      super(message);
      this.status = status;
      this.code = code;
    }
  }
  PX.ApiError = ApiError;

  // The one request function: `await PX.api('GET', '/api/settings')` gives the answer's JSON (null when the
  // answer has no body), or throws an ApiError with the error body's code and message (CONTRACTS.md
  // §Conventions); `unreachable` when no answer came. It takes the server's own `/api/` paths only, so the
  // token goes nowhere else.
  async function api(method, path, body) {
    if (!/^\/api\//.test(path)) throw new TypeError('PX.api(): ' + JSON.stringify(path) + ' is not a path of the server\'s /api/');
    const init = { method, headers: { Authorization: 'Bearer ' + token }, cache: 'no-store' };
    if (body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    let res, text;
    try {
      res = await fetch(path, init);
      text = await res.text();
    } catch (_) {
      unreachable();
      throw new ApiError(0, 'unreachable', 'Praxora did not answer.');
    }
    reached(res.status);
    let data = null;
    if (text) { try { data = JSON.parse(text); } catch (_) { data = null; } }
    if (!res.ok) {
      const e = (data && data.error) || {};
      throw new ApiError(res.status, e.code || 'internal', e.message || 'Praxora answered ' + res.status + '.');
    }
    return data;
  }
  PX.api = api;

  // A socket of the server's own: `PX.socket('/ws/chat')` opens it on this page's host. The token goes in its
  // subprotocols, `['praxora', <token>]`, never in its address (CONTRACTS.md §The launch token).
  PX.socket = function (path) {
    if (!/^\/ws\//.test(path)) throw new TypeError('PX.socket(): ' + JSON.stringify(path) + ' is not a socket of the server\'s /ws/');
    return new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + path, ['praxora', token]);
  };

  // The connection (UX.md §States). A request that cannot reach the server, or a socket of the page that
  // drops while it is open (PX.socketDown, the chat's from v0.6), shows Connection lost, keeps the last state
  // on screen, and retries GET /api/settings with a backoff (PX.RETRY_MS); an answer recovers the page by
  // itself once every dropped socket is back (PX.socketUp), and a theme chosen meanwhile is sent then. When
  // the retries have failed for PX.GONE_AFTER_MS, the page shows Server gone; so does a 401, a server that no
  // longer knows this tab's token (a new launch). While the page is visible and connected, GET /api/settings
  // every PX.HEARTBEAT_MS notices a stopped server without a click. A `conn` the query forces stays as the
  // query says (`conn.live` is false).
  // A test may shorten them, before the page loads (an init script that sets `window.PX`) or after.
  const timing = (name, value) => { if (PX[name] === undefined) PX[name] = value; };
  timing('GONE_AFTER_MS', 10000);
  timing('RETRY_MS', [500, 1000, 2000, 4000]);
  timing('HEARTBEAT_MS', 5000);
  const conn = { live: false, lostAt: 0, attempts: 0, timer: 0, beat: 0, lastAnswer: null, goneWhy: null, unsent: null };
  PX.conn = conn;

  // The page's sockets that dropped and are not back yet: the connection stays lost until none is left.
  const down = new Set();
  PX.socketDown = (name) => { down.add(name); unreachable(); };
  PX.socketUp = (name) => {
    down.delete(name);
    if (!down.size && S.conn === 'lost' && conn.live) recover();
  };

  function reached(status) {
    if (status === 401) { gone('token'); return; }
    if (S.conn === 'gone' && conn.live) return;
    conn.lastAnswer = new Date();
    if (S.conn === 'lost' && conn.live && !down.size) recover();
  }
  function recover() {
    clearTimeout(conn.timer);
    conn.timer = 0;
    conn.attempts = 0;
    S.conn = 'ok';
    conn.lastAnswer = new Date();
    render();
    if (conn.unsent) {
      const id = conn.unsent;
      conn.unsent = null;
      api('PUT', '/api/settings', { theme: id }).catch((e) => { if (e.code === 'unreachable') conn.unsent = conn.unsent || id; });
    }
    heartbeat();
  }
  function unreachable() {
    if (!conn.live || S.conn === 'gone') return;
    if (S.conn !== 'lost') {
      S.conn = 'lost';
      conn.lostAt = Date.now();
      conn.attempts = 0;
      clearTimeout(conn.beat);
      render();
    }
    if (!conn.timer) retry();
  }
  function retry() {
    const left = conn.lostAt + PX.GONE_AFTER_MS - Date.now();
    if (left <= 0) { gone('stopped'); return; }
    const wait = Math.min(left, PX.RETRY_MS[Math.min(conn.attempts, PX.RETRY_MS.length - 1)]);
    conn.timer = setTimeout(() => {
      conn.timer = 0;
      if (S.conn !== 'lost') return;
      conn.attempts += 1;
      render();
      api('GET', '/api/settings').catch(() => { /* unreachable() scheduled the next attempt */ });
    }, wait);
  }
  function gone(why) {
    if (!conn.live) return;
    clearTimeout(conn.timer);
    clearTimeout(conn.beat);
    conn.timer = 0;
    conn.goneWhy = why;
    if (S.conn === 'gone') return;
    S.conn = 'gone';
    render();
  }
  function heartbeat() {
    clearTimeout(conn.beat);
    conn.beat = setTimeout(() => {
      if (S.conn !== 'ok') return;
      if (document.visibilityState !== 'visible') { heartbeat(); return; }
      api('GET', '/api/settings').then(heartbeat, (e) => { if (e.code !== 'unreachable') heartbeat(); });
    }, PX.HEARTBEAT_MS);
  }

  // The kept theme: the page starts in the theme GET /api/settings gives, unless the query chose one. An
  // answer that takes longer than a moment does not hold up the first paint: the page starts in System and
  // switches when the answer comes.
  async function loadSettings() {
    try {
      const got = await api('GET', '/api/settings');
      if (got && THEMES.some((t) => t[0] === got.theme) && !forced.has('theme') && !themeChosen) {
        S.theme = got.theme;
        render();
      }
    } catch (_) { /* Connection lost shows it, or the page keeps its default theme */ }
  }
  let themeChosen = false;

  /* ── Rendering ─────────────────────────────────────────────────────────────────────────────────── */

  // The window is built once for its frame (the project list, or a project's window) and then patched: each
  // part — the header, the banner, the rail, a dock, the main panel, a menu or an overlay — is built again
  // only when the data it shows (its key) changed, and replaces its old node in place. Nothing else moves, so
  // the text typed in a field, the focus and every scroll position outside the part stay as they were; inside
  // a part built again for the same panel and view, they are carried over (code review v0.1, finding 1). A
  // part that shows nothing is a comment node, which keeps its place.
  let root = null;
  let painted = false;  // the first paint waits for the kept theme (PX.start); a render before it does nothing
  let frameKind = null;
  let parts = {};

  function applyTheme() {
    const sys = window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', S.theme === 'system' ? sys : S.theme);
  }

  // render(): patch the parts whose data changed. render('main') or render(['main', 'dock-right']) also
  // builds those parts again; render(true) builds every part again.
  function render(force) {
    if (!root || !painted) return;
    applyTheme();
    const again = force === true ? true : new Set(force ? [].concat(force) : []);
    const kind = S.screen === 'projects' ? 'projects' : 'project';
    if (kind !== frameKind) {
      parts = {};
      frameKind = kind;
      root.replaceChildren((kind === 'projects' ? projectsFrame : projectFrame)(again, true));
    } else (kind === 'projects' ? projectsFrame : projectFrame)(again, false);
  }
  PX.rerender = render;
  // Build again the part that shows panel `id`, if one does, and patch the others: a panel whose content
  // changed without a change of its view (the chat's conversation, PRAX-023).
  PX.refresh = (id) => { render(whereIs(id) ? [partOf(id)] : undefined); };

  // One part: built when it is new, built again and put in place of the old node when its key changed or
  // the render asks for it. `identity` says when the new part shows the same thing (a panel in the same
  // view), so the typed text, the focus and the scroll positions are carried over.
  function part(name, key, build, again, identity) {
    const k = JSON.stringify(key);
    const old = parts[name];
    if (old && old.key === k && !(again === true || again.has(name))) return old.node;
    const node = build() || document.createComment(name);
    const id = JSON.stringify(identity === undefined ? name : identity);
    if (old) swap(old.node, node, old.id === id);
    parts[name] = { key: k, node, id };
    return node;
  }
  PX.partNode = (name) => (parts[name] ? parts[name].node : null);

  const FIELDS = 'textarea, input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=submit])';
  // Every element of a part, each with a name that finds the same element in the part built again: its
  // `data-keep`, or its tag and first class with its place among the elements of the same tag and class.
  function named(top) {
    const out = [];
    if (!(top instanceof Element)) return out;
    const seen = {};
    for (const el of [top, ...top.querySelectorAll('*')]) {
      const sig = el.dataset && el.dataset.keep ? 'keep:' + el.dataset.keep : el.tagName + '.' + (el.classList[0] || '');
      seen[sig] = (seen[sig] || 0) + 1;
      out.push([sig + '#' + seen[sig], el]);
    }
    return out;
  }
  function swap(old, node, same) {
    const kept = { values: {}, scroll: {}, focus: null };
    if (same) {
      const active = document.activeElement;
      for (const [id, el] of named(old)) {
        if (el.matches(FIELDS)) kept.values[id] = [el.value, el.selectionStart, el.selectionEnd];
        if (el.scrollTop || el.scrollLeft) kept.scroll[id] = [el.scrollTop, el.scrollLeft];
        if (el === active) kept.focus = id;
      }
    }
    old.replaceWith(node);
    if (!same) return;
    for (const [id, el] of named(node)) {
      const v = kept.values[id];
      if (v && el.matches(FIELDS) && el.value !== v[0]) {
        el.value = v[0];
        try { el.setSelectionRange(v[1], v[2]); } catch (_) { /* a field without a selection */ }
      }
      const s = kept.scroll[id];
      if (s) { el.scrollTop = s[0]; el.scrollLeft = s[1]; }
      if (kept.focus === id && typeof el.focus === 'function') el.focus({ preventScroll: true });
    }
  }

  function ctxFor(id, where, compact) {
    const own = where === 'main' ? 'main' : 'dock-' + where;
    return { compact, where, mode: S.mode, go, pickMode, rerender: () => render(own), dock, app: S, chatBusy: CHAT_BUSY.includes(S.views.chat) };
  }

  function panelHost(id, view, compact, where) {
    const def = PX.panels[id];
    let body;
    if (!def) body = h('div', { class: 'px-missing' }, 'Panel "' + id + '" is not built yet.');
    else if (view === 'loading') body = loading(def.noun);
    else if (view === 'error') body = errorBlock(def.noun, (def.reason && def.reason()) || def.error, compact, def.retry);
    else body = def.render(view, ctxFor(id, where, compact));
    return h('div', { class: 'px-panel-host' + (compact ? ' px-compact' : ''), dataset: { panel: id, view } }, body);
  }

  // The banner's words: the connection's own attempt and the time of the server's last answer, or, when the
  // query forces the state, the handoff's sample.
  function bannerWords() {
    if (!conn.live) return ['3', '14:06:12'];
    const t = conn.lastAnswer;
    const two = (n) => String(n).padStart(2, '0');
    return [String(Math.max(1, conn.attempts)), t ? two(t.getHours()) + ':' + two(t.getMinutes()) + ':' + two(t.getSeconds()) : '—'];
  }
  function reconnectBanner(withReply) {
    const [attempt, at] = bannerWords();
    return h('div', { class: 'px-banner', role: 'status' },
      icon('arrows-clockwise', { cls: 'px-spin' }),
      h('span', { class: 'px-text' }, 'Connection to Praxora lost — reconnecting (attempt ' + attempt + ').'),
      h('span', { class: 'px-muted' }, "You're seeing the last state it sent, at " + at + '.' + (withReply ? ' A running reply resumes where it left off.' : '')));
  }

  function projectsHeader() {
    return h('div', { class: 'px-header' },
      h('span', { class: 'px-header-name' }, 'Praxora'),
      h('span', { class: 'px-faint' }, '/'),
      h('span', { class: 'px-muted' }, 'Projects'),
      h('span', { style: 'flex:1' }),
      S.conn === 'lost' ? h('span', { class: 'px-conn' }, icon('wifi-slash'), 'Reconnecting') : null,
      themeButton());
  }

  function projectsFrame(again, building) {
    const P = (name, key, build, identity) => part(name, key, build, again, identity);
    const view = S.views.projects;
    const hdr = P('header', ['projects', S.conn === 'lost', S.theme, S.themeMenu], projectsHeader);
    const banner = P('banner', [S.conn === 'lost', bannerWords()], () => (S.conn === 'lost' ? reconnectBanner(false) : null));
    const main = P('main', ['projects', view], () => panelHost('projects', view, false, 'main'), ['main', 'projects', view]);
    const overlays = windowOverlays(P);
    if (!building) return null;
    return h('div', { class: 'px-window' }, hdr, banner, h('div', { class: 'px-body-projects' }, main), overlays);
  }

  // The theme menu and the Server gone card, over either frame.
  function windowOverlays(P) {
    return [
      P('theme-menu', [S.themeMenu, S.theme], () => (S.themeMenu ? themeMenu() : null)),
      P('gone', [S.conn === 'gone', conn.goneWhy, projectName()], () => (S.conn === 'gone' ? serverGone() : null))
    ];
  }

  // The open project's name: the server's (PRAX-020), or the sample project's.
  const projectName = () => (S.project && S.project.name) || 'stoa';
  // A project's branch for the header: its icon and its words; a detached HEAD names its commit.
  function branchOf(p) {
    if (p.branch) return ['git-branch', p.branch];
    return ['git-commit', p.head ? 'detached at ' + String(p.head).slice(0, 7) : 'detached HEAD'];
  }

  function header() {
    const sample = { main: ['git-branch', 'main'], trial: ['git-branch', 'trial/v0.7'], v018: ['git-branch', 'trial/v0.18'], detached: ['git-commit', 'detached at 4f2a9c1'] }[S.head] || ['git-branch', 'main'];
    const head = S.project && !forced.has('head') ? branchOf(S.project) : sample;
    const m = MODES[S.mode] || MODES.default;
    // The server's chat (PRAX-026) opens its own mode menu; the sample page shows its Mode selector state.
    const chat = PX.panels.chat;
    const openModeMenu = () => {
      if (chat && chat.openMode && chat.view && chat.view()) { go('chat'); chat.openMode(); } else go('chat', 'mode');
    };
    return h('div', { class: 'px-header' },
      h('div', { class: 'px-header-left' },
        h('span', { class: 'px-header-name' }, projectName()),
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

  // The theme button (UC-35): System follows the system's appearance; Light and Dark override it. A choice
  // applies at once and the server keeps it (PUT /api/settings) for the next launch; the page starts in the
  // theme GET /api/settings gives.
  const THEMES = [['system', 'circle-half', 'System', 'Follows the system'], ['light', 'sun', 'Light', ''], ['dark', 'moon', 'Dark', '']];
  function themeButton() {
    const t = THEMES.find((x) => x[0] === S.theme) || THEMES[0];
    return h('button', { class: ['px-theme-btn', S.themeMenu && 'is-open'], title: 'Theme: ' + t[2],
      'aria-label': 'Theme: ' + t[2], 'aria-haspopup': 'menu', 'aria-expanded': S.themeMenu ? 'true' : 'false',
      onClick: () => { S.themeMenu = !S.themeMenu; if (S.update === 'open') S.update = 'shown'; render(); } },
      icon(t[1], { size: 16 }));
  }
  function themeMenu() {
    const close = (e) => { if (e) e.preventDefault(); S.themeMenu = false; render(); };
    return h('div', { style: 'display:contents' },
      h('div', { class: 'px-menu-catcher', onClick: close, onContextmenu: close }),
      h('div', { class: 'px-dock-menu px-theme-menu', role: 'menu', 'aria-label': 'Theme' },
        h('div', { class: 'px-dock-menu-head' }, 'Theme'),
        THEMES.map(([id, ic, label, sub]) => h('button', { class: ['px-dock-menu-item', S.theme === id && 'is-here'],
          role: 'menuitemradio', 'aria-checked': S.theme === id ? 'true' : 'false', dataset: { theme: id },
          onClick: () => setTheme(id) },
          icon(ic, { size: 15, style: 'justify-self:center' }),
          h('span', { class: 'px-theme-label' }, h('span', null, label), sub ? h('span', { class: 'px-theme-sub' }, sub) : null),
          S.theme === id ? icon('check', { size: 13, color: 'var(--px-accent-text)' }) : h('span'))),
        h('div', { class: 'px-dock-menu-foot' }, 'Praxora keeps the choice for the next launch.')));
  }
  // Choose a theme: it applies at once, and is sent to the server; a choice the server could not take while
  // it did not answer is sent again when it answers.
  function setTheme(id) {
    S.theme = id;
    S.themeMenu = false;
    themeChosen = true;
    render();
    conn.unsent = null;
    api('PUT', '/api/settings', { theme: id }).catch((e) => { if (e.code === 'unreachable') conn.unsent = id; });
  }
  PX.setTheme = setTheme;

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

  // The panels whose view the rail shows (a count or a running dot): the rail is built again only when one
  // of them changes.
  const RAIL_VIEWS = ['chat', 'spec', 'decisions', 'run', 'pipeline'];
  function rail() {
    return h('div', { class: 'px-rail' },
      RAIL.map(railItem),
      h('div', { class: 'px-rail-sep' }),
      FUTURE.map((f) => h('div', { class: 'px-rail-future', title: f.title }, icon(f.icon, { size: 20 }), h('span', { class: 'px-rail-label' }, f.label))),
      h('span', { style: 'flex:1' }),
      h('div', { class: 'px-rail-future', title: 'Project switcher — later version' }, icon('squares-four', { size: 20 }), h('span', { class: 'px-rail-label' }, 'Projects')));
  }

  // A dock: its header (the panel's name, Move to each place, Open in the main area, Close), the panel, and
  // the boundary that resizes it, by dragging or by the arrow keys, within SIZE_LIMITS. A side dock is
  // narrower than 760 px at every size it may take, so it always shows the compact layout. The bottom dock
  // keeps the full layout, as the handoff draws it under a narrow main area (10-docked-03).
  function dockPane(side) {
    const id = S.docks[side];
    const p = RAIL.find((x) => x.id === id);
    const moves = ['left', 'right', 'bottom'].map((w) => h('button', {
      class: ['px-dock-btn', w === side && 'is-here'],
      title: w === side ? 'Open ' + SIDES[w] + ' — here now' : 'Move ' + SIDES[w],
      'aria-label': w === side ? p.label + ' is open ' + SIDES[w] : 'Move ' + p.label + ' ' + SIDES[w],
      'aria-pressed': w === side ? 'true' : 'false',
      onClick: () => { if (w !== side) dock(id, w); }
    }, boxGlyph(w, 14, 12, 1.5, 3)));
    const compact = side !== 'bottom';
    const size = S.sizes[side];
    const [min, max] = SIZE_LIMITS[side];
    const resizeKey = (e) => {
      const grow = { left: 'ArrowRight', right: 'ArrowLeft', bottom: 'ArrowUp' }[side];
      const shrink = { left: 'ArrowLeft', right: 'ArrowRight', bottom: 'ArrowDown' }[side];
      const step = e.shiftKey ? 40 : 10;
      let v = null;
      if (e.key === grow) v = S.sizes[side] + step;
      else if (e.key === shrink) v = S.sizes[side] - step;
      else if (e.key === 'Home') v = min;
      else if (e.key === 'End') v = max;
      if (v === null) return;
      e.preventDefault();
      setSize(side, v);
      e.currentTarget.setAttribute('aria-valuenow', String(S.sizes[side]));
      render();
    };
    const pane = h('div', { class: 'px-dock px-dock-' + side, dataset: { side }, style: side === 'bottom' ? 'height:' + size + 'px' : 'width:' + size + 'px' },
      h('div', { class: 'px-dock-inner' },
        h('div', { class: 'px-dock-head' },
          icon(p.icon, { size: 14, color: 'var(--px-text-muted)' }),
          h('span', { class: 'px-dock-label' }, p.label),
          h('span', { style: 'flex:1' }),
          moves,
          h('span', { class: 'px-dock-div' }),
          h('button', { class: 'px-dock-btn', title: 'Open in the main area', 'aria-label': 'Open ' + p.label + ' in the main area', onClick: () => dock(id, 'main') }, icon('arrows-out-simple', { size: 13 })),
          h('button', { class: 'px-dock-btn', title: 'Close this panel', 'aria-label': 'Close ' + p.label, onClick: () => dock(id, null) }, icon('x', { size: 13 }))),
        h('div', { class: 'px-dock-body' }, panelHost(id, S.views[id], compact, side))),
      h('div', {
        class: 'px-resize px-resize-' + side, title: 'Drag to resize', role: 'separator', tabindex: '0',
        'aria-label': 'Resize the ' + p.label + ' panel', 'aria-orientation': side === 'bottom' ? 'horizontal' : 'vertical',
        'aria-valuemin': String(min), 'aria-valuemax': String(max), 'aria-valuenow': String(size),
        onMousedown: (e) => startResize(e, side), onKeydown: resizeKey
      }));
    return pane;
  }

  // A dock's size, kept within its limits. It changes the dock's own style and nothing else: no part is built
  // again, so the panels keep their state; the main panel's layout follows at the end of a drag (render()).
  function setSize(side, v) {
    const [min, max] = SIZE_LIMITS[side];
    S.sizes[side] = Math.max(min, Math.min(max, Math.round(v)));
    sizeDock(side);
  }
  function sizeDock(side) {
    const node = parts['dock-' + side] && parts['dock-' + side].node;
    if (!(node instanceof Element)) return;
    if (side === 'bottom') node.style.height = S.sizes[side] + 'px'; else node.style.width = S.sizes[side] + 'px';
  }
  PX.setSize = setSize;

  function startResize(e, side) {
    e.preventDefault();
    const start = side === 'bottom' ? e.clientY : e.clientX;
    const orig = S.sizes[side];
    const move = (ev) => {
      const d = (side === 'bottom' ? ev.clientY : ev.clientX) - start;
      setSize(side, side === 'left' ? orig + d : orig - d);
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
        class: ['px-drop-zone', S.dropHover === w && 'is-hot'], style: pos, dataset: { place: w },
        onDragover: (e) => { e.preventDefault(); if (S.dropHover !== w) { S.dropHover = w; for (const z of e.currentTarget.parentNode.children) z.classList.toggle('is-hot', z === e.currentTarget); } },
        onDrop: (e) => { e.preventDefault(); dock(S.dragging, w); }
      }, boxGlyph(w, 26, 21, 1.5, 3), h('span', null, w === 'main' ? 'Open ' + label + ' in the main area' : 'Open ' + label + ' ' + SIDES[w]))));
  }

  function dockMenu() {
    const p = RAIL.find((x) => x.id === S.menu);
    const where = whereIs(p.id);
    const top = 6 + Math.max(0, RAIL.findIndex((x) => x.id === p.id)) * 52;
    const close = (e) => { if (e) e.preventDefault(); S.menu = null; render(); };
    return h('div', { style: 'display:contents' },
      h('div', { class: 'px-menu-catcher', onClick: close, onContextmenu: close }),
      h('div', { class: 'px-dock-menu', role: 'menu', 'aria-label': 'Open ' + p.label, style: 'left:74px;top:' + top + 'px' },
        h('div', { class: 'px-dock-menu-head' }, icon(p.icon, { size: 14 }), p.label),
        ['main', 'left', 'right', 'bottom'].map((w) => h('button', { class: ['px-dock-menu-item', where === w && 'is-here'], role: 'menuitem', dataset: { place: w }, onClick: () => dock(p.id, w) },
          h('span', { class: 'px-dock-menu-glyph' }, boxGlyph(w, 15, 13, 1.5, 3)),
          h('span', { class: 'px-nowrap' }, w === 'main' ? 'Open in the main area' : 'Open ' + SIDES[w]),
          where === w ? icon('check', { size: 13, color: 'var(--px-accent-text)' }) : h('span'))),
        where && where !== 'main' ? [
          h('div', { class: 'px-dock-menu-sep' }),
          h('button', { class: 'px-dock-menu-item px-dock-menu-close', role: 'menuitem', dataset: { place: 'close' }, onClick: () => dock(p.id, null) },
            icon('x', { size: 14, color: 'var(--px-text-muted)', style: 'justify-self:center' }), h('span', null, 'Close this panel'))
        ] : null,
        h('div', { class: 'px-dock-menu-foot' }, 'Or drag the icon onto an edge of the window.')));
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

  // The confirmation of Bypass permissions (UC-07): asked by the server's chat (PRAX-026), whose answer it
  // gets (Keep sends nothing and the mode stays; Bypass permissions sends the mode, confirmed), or the sample
  // page's Bypass confirmation state.
  const bypassAsked = () => { const c = PX.panels.chat; return !!(c && c.bypass && c.bypass.asked()); };
  function bypassDialog() {
    const asked = bypassAsked();
    const chat = PX.panels.chat;
    const keep = asked ? () => chat.bypass.answer(false) : () => go('chat', 'mode');
    const bypass = asked ? () => chat.bypass.answer(true) : () => { S.mode = 'bypass'; go('chat', 'running'); };
    return h('div', { class: 'px-scrim' },
      h('div', { class: 'dialog', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Switch to Bypass permissions?', style: 'width:500px;gap:12px' },
        h('div', { style: 'display:flex;align-items:center;gap:10px' },
          icon('warning-octagon', { fill: true, size: 22, color: 'var(--px-danger)' }),
          h('span', { class: 'dialog-title', style: 'font-size:17px;white-space:nowrap' }, 'Switch to Bypass permissions?')),
        h('div', { class: 'dialog-body', style: 'font-size:13px;line-height:1.6' },
          'The agent will edit files and run commands without asking you first — no permission prompts at all — until you choose another mode. While it is on, the header shows it on every panel.'),
        h('div', { class: 'dialog-actions' },
          h('button', { class: 'btn btn-secondary px-bypass-keep', style: 'font-size:13px;white-space:nowrap', onClick: keep }, 'Keep ' + (asked ? (MODES[S.mode] || MODES.default)[0] : 'Default')),
          h('button', { class: 'btn px-btn-danger', style: 'font-size:13px;white-space:nowrap', onClick: bypass }, 'Bypass permissions'))));
  }
  // Escape keeps the mode, as Keep does, and goes no further: the mode menu under it stays open.
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || !bypassAsked()) return;
    e.stopImmediatePropagation();
    PX.panels.chat.bypass.answer(false);
  });

  // Server gone: the server stopped answering (`stopped`), or answered that it no longer knows this tab's
  // token (`token`, a new launch). The query's `conn=gone` shows the handoff's sample.
  function serverGone() {
    const name = S.screen === 'projects' ? null : projectName();
    const body = conn.goneWhy === 'token'
      ? ['Praxora was started again since this tab was opened, so this tab can no longer reach it. Open the project from the new Praxora window; this tab can be closed.']
      : name
        ? ['This tab was opened from the Praxora window for ', h('span', { class: 'px-mono12 px-text' }, name),
            ', which has since been closed, so nothing is left to answer it. Start Praxora and open the project to carry on; this tab can be closed.']
        : ['This tab was opened from the Praxora window, which has since been closed, so nothing is left to answer it. Start Praxora to carry on; this tab can be closed.'];
    return h('div', { class: 'px-gone' },
      h('div', { class: 'px-gone-card', role: 'alert' },
        icon('plugs', { size: 26, color: 'var(--px-text-muted)' }),
        h('div', { class: 'px-gone-title' }, 'Praxora is no longer running'),
        h('div', { class: 'px-gone-body' }, body)));
  }

  // The main area is narrower than 760 px (the rail is 68 px): its panel shows the compact layout.
  function mainCompact() {
    return window.innerWidth - 68 - (S.docks.left ? S.sizes.left : 0) - (S.docks.right ? S.sizes.right : 0) < 760;
  }

  // The project's window: the header, the bypass line, the banner, the rail, the three docks, the main panel,
  // the drop places, the dock menu, the update notice, the bypass dialog and the window's overlays, each a
  // part.
  // What a panel shows besides its own view: the permission mode (the chat's prompt box) and whether the chat
  // runs a turn (the Spec and Pipeline panels' Start); a panel is built again when one it reads changes.
  const READS = { chat: ['mode'], spec: ['busy'], pipeline: ['busy'] };
  function panelKey(id, busy) {
    const reads = READS[id] || [];
    return [id, S.views[id], reads.includes('mode') && S.mode, reads.includes('busy') && busy];
  }
  function projectFrame(again, building) {
    const P = (name, key, build, identity) => part(name, key, build, again, identity);
    const view = S.views[S.screen];
    const busy = CHAT_BUSY.includes(S.views.chat);
    const compact = mainCompact();
    const hdr = P('header', ['project', S.project, S.head, S.mode, S.update, S.conn === 'lost', S.theme, S.themeMenu], header);
    const line = P('bypass-line', [S.mode === 'bypass'], () => (S.mode === 'bypass' ? h('div', { class: 'px-bypass-line' }) : null));
    const banner = P('banner', [S.conn === 'lost', bannerWords()], () => (S.conn === 'lost' ? reconnectBanner(true) : null));
    const railNode = P('rail', [S.screen, S.docks, RAIL_VIEWS.map((id) => S.views[id])], rail);
    const docks = {};
    for (const side of ['left', 'right', 'bottom']) {
      const id = S.docks[side];
      docks[side] = P('dock-' + side, id ? panelKey(id, busy) : null,
        () => (id ? dockPane(side) : null), [side, id, id && S.views[id]]);
      sizeDock(side);
    }
    const main = P('main', [...panelKey(S.screen, busy), compact], () => panelHost(S.screen, view, compact, 'main'), ['main', S.screen, view]);
    const drop = P('drop', [S.dragging, S.dropHover], () => (S.dragging ? dropOverlay() : null));
    const menu = P('dock-menu', [S.menu, S.docks, S.screen], () => (S.menu ? dockMenu() : null));
    const update = P('update', [S.update === 'open'], () => (S.update === 'open' ? updatePopover() : null));
    const confirming = S.views.chat === 'bypass' || bypassAsked();
    const bypass = P('bypass', [confirming, confirming && S.mode], () => (confirming ? bypassDialog() : null));
    const overlays = windowOverlays(P);
    if (!building) return null;
    return h('div', { class: 'px-window' }, hdr, line, banner,
      h('div', { class: 'px-body' },
        railNode,
        h('div', { class: 'px-area' },
          docks.left,
          h('div', { class: 'px-center' }, h('div', { class: 'px-main' }, main), docks.bottom),
          docks.right,
          drop),
        menu),
      update, bypass, overlays);
  }

  /* ── The open project ──────────────────────────────────────────────────────────────────────────── */

  // The panels of this version that have no data of their own yet: they open on their empty state.
  const OPEN_EMPTY = ['chat', 'files', 'commits', 'terminal'];

  // Open the window on `project` (the object of GET /api/project or POST /api/projects/open): the header
  // shows its name and branch, and Chat, Files, Commits and Terminal open on their empty state, except a
  // view the query chose; a panel on the server's data (the chat, PRAX-023) opens on it. `show`: the project
  // list gives way to the window, with Chat shown, and without the sample page's update notice, which no
  // server sends before change detection (v0.8); otherwise the screen stays (one the query chose), with the
  // notice the sample shows.
  function openProject(project, show) {
    S.project = { name: project.name, root: project.root, branch: project.branch, head: project.head };
    for (const id of OPEN_EMPTY) if (!sampled.has(id)) S.views[id] = 'empty';
    for (const def of Object.values(PX.panels)) if (def.open && !sampled.has(def.id)) def.open(S.project);
    if (show && !forced.has('update')) S.update = 'none';
    if (show) S.screen = 'chat';
    render(true);
  }
  PX.openProject = openProject;

  // The server has a project open (GET /api/projects named it): GET /api/project, then openProject.
  PX.enterProject = async function (show) {
    openProject(await api('GET', '/api/project'), show);
  };

  // On a screen the query chose, the project the server has open, if any, fills the header.
  async function learnProject() {
    try {
      const got = await api('GET', '/api/projects');
      if (got && got.open) await PX.enterProject(false);
    } catch (_) { /* the header keeps the sample project; Connection lost shows a server that is gone */ }
  }

  /* ── Start ─────────────────────────────────────────────────────────────────────────────────────── */

  // Runs once the page's scripts have loaded (no inline script: the CSP refuses one): take the token, read
  // the query, ask for the project list (or, on a screen the query chose, for the open project), start in the
  // kept theme (waiting PX.SETTINGS_WAIT_MS for it at most), paint, and watch the connection.
  timing('SETTINGS_WAIT_MS', 1500);
  PX.start = async function () {
    if (root) return;
    root = document.getElementById('app');
    takeToken();
    readQuery();
    conn.live = !forced.has('conn');
    if (window.matchMedia) window.matchMedia('(prefers-color-scheme: light)').addEventListener('change', () => { if (S.theme === 'system') applyTheme(); });
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && (S.menu || S.themeMenu)) { S.menu = null; S.themeMenu = false; render(); }
    });
    // A resize lays the window out again without building it again: only a part whose data changed (the main
    // panel's compact layout) is built again.
    let frame = 0;
    window.addEventListener('resize', () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(() => render()); });
    if (S.screen === 'projects' && !sampled.has('projects')) PX.projectList.load();
    else learnProject();
    await Promise.race([loadSettings(), new Promise((r) => setTimeout(r, PX.SETTINGS_WAIT_MS))]);
    painted = true;
    render();
    heartbeat();
  };
  document.addEventListener('DOMContentLoaded', () => PX.start());
})();

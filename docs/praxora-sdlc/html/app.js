/* The interactive version of PRAXORA-SDLC.md: the contents with the section in view, the search, the parts
   with one status (built, partly, planned, not planned), the cards of the gates, loops and roles, the station
   explorer, the clickable diagrams and their viewer, the table filters. Everything it shows comes from
   index.html and its #doc-data; it loads nothing else and needs no server. */
(() => {
  "use strict";

  const DATA = JSON.parse(document.getElementById("doc-data").textContent);
  const main = document.querySelector("main.doc");
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const store = {
    get(key) {
      try { return localStorage.getItem(key); } catch { return null; }
    },
    set(key, value) {
      try { localStorage.setItem(key, value); } catch { /* a private window: keep it for this visit only */ }
    },
  };
  const el = (tag, attrs = {}, html) => {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (key === "class") node.className = value;
      else node.setAttribute(key, value);
    }
    if (html !== undefined) node.innerHTML = html;
    return node;
  };
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

  /* ------------------------------------------------------------ light or dark */

  const root = document.documentElement;
  const savedTheme = store.get("praxora-sdlc-theme");
  if (savedTheme) root.dataset.theme = savedTheme;
  $("#theme").addEventListener("click", () => {
    const current = root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    root.dataset.theme = current === "dark" ? "light" : "dark";
    store.set("praxora-sdlc-theme", root.dataset.theme);
  });

  const tips = $("#tips");
  if (store.get("praxora-sdlc-tips") === "hidden") tips.hidden = true;
  $(".tips-close").addEventListener("click", () => {
    tips.hidden = true;
    store.set("praxora-sdlc-tips", "hidden");
  });

  /* ------------------------------------------------------------ going to a place in the page */

  function flash(node) {
    node.classList.remove("flash");
    void node.offsetWidth; // restart the animation
    node.classList.add("flash");
    setTimeout(() => node.classList.remove("flash"), 2100);
  }

  function goTo(hash, push = true) {
    const id = decodeURIComponent(hash.replace(/^#/, ""));
    if (id.startsWith("station-")) {
      explorer.select(id.slice(8), true);
      if (push) history.pushState(null, "", "#" + id);
      return true;
    }
    const target = id === "top" ? main : document.getElementById(id);
    if (!target) return false;
    const row = target.closest("tr");
    const filter = row && row.closest(".table-wrap").previousElementSibling;
    if (filter && filter.classList.contains("tfilter")) {
      const input = $("input", filter);
      if (input.value) { input.value = ""; input.dispatchEvent(new Event("input")); }
    }
    target.scrollIntoView({ behavior: "smooth", block: row ? "center" : "start" });
    if (row || target.tagName === "SECTION") flash(row || target);
    if (push) history.pushState(null, "", "#" + id);
    closeNav();
    return true;
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
    if (link.classList.contains("hlink")) {
      const url = location.href.split("#")[0] + link.getAttribute("href");
      copyText(url);
    }
    if (goTo(link.getAttribute("href"))) {
      event.preventDefault();
      hideTip(true);
    }
  });
  window.addEventListener("popstate", () => location.hash && goTo(location.hash, false));

  /* ------------------------------------------------------------ the contents, the progress, back to top */

  const toc = $("#toc");
  const headings = $$("h2[id], h3[id]", main);
  const tocLinks = new Map();
  for (const h of headings) {
    const a = el("a", { href: "#" + h.id, class: "toc-" + h.tagName.toLowerCase() });
    a.append(el("span", {}, $(".htext", h).innerHTML));
    toc.append(a);
    tocLinks.set(h.id, a);
  }
  const progress = $("#progress");
  const toTop = $("#to-top");
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  let ticking = false;
  function onScroll() {
    ticking = false;
    const max = document.documentElement.scrollHeight - innerHeight;
    progress.style.width = (max > 0 ? (100 * scrollY) / max : 0) + "%";
    toTop.hidden = scrollY < 900;
    let current = headings[0];
    const line = Math.min(280, innerHeight * 0.35);
    for (const h of headings) {
      if (h.getBoundingClientRect().top < line) current = h;
      else break;
    }
    for (const a of tocLinks.values()) a.classList.remove("active");
    const active = current && tocLinks.get(current.id);
    if (active) {
      active.classList.add("active");
      const box = toc.parentElement;
      const top = active.offsetTop - box.offsetTop;
      if (top < box.scrollTop + 40 || top > box.scrollTop + box.clientHeight - 60) {
        box.scrollTo({ top: top - box.clientHeight / 3 });
      }
    }
  }
  window.addEventListener("scroll", () => {
    if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
  }, { passive: true });

  const navToggle = $("#nav-toggle");
  function closeNav() {
    if (!document.body.classList.contains("nav-open")) return;
    document.body.classList.remove("nav-open");
    navToggle.setAttribute("aria-expanded", "false");
  }
  const narrow = matchMedia("(max-width: 980px)");
  if (store.get("praxora-sdlc-nav") === "hidden") document.body.classList.add("nav-hidden");
  navToggle.setAttribute("aria-expanded", String(!document.body.classList.contains("nav-hidden")));
  navToggle.addEventListener("click", () => {
    if (narrow.matches) {
      const open = document.body.classList.toggle("nav-open");
      navToggle.setAttribute("aria-expanded", String(open));
      return;
    }
    const hidden = document.body.classList.toggle("nav-hidden");
    navToggle.setAttribute("aria-expanded", String(!hidden));
    store.set("praxora-sdlc-nav", hidden ? "hidden" : "shown");
  });

  /* ------------------------------------------------------------ copying */

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).catch(() => {});
    const area = el("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.append(area);
    area.select();
    try { document.execCommand("copy"); } catch { /* nothing to copy with */ }
    area.remove();
    return Promise.resolve();
  }
  for (const button of $$(".code .copy")) {
    button.addEventListener("click", () => {
      copyText($("pre", button.parentElement).textContent).then(() => {
        button.textContent = "Copied";
        setTimeout(() => (button.textContent = "Copy"), 1400);
      });
    });
  }

  /* ------------------------------------------------------------ the cards of the gates, loops and roles */

  const tip = el("div", { class: "tip", role: "tooltip", id: "tip" });
  document.body.append(tip);
  let tipFor = null;
  let pinned = false;
  let hideTimer = 0;

  function rows(pairs) {
    return "<dl>" + pairs.filter(([, v]) => v).map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("") + "</dl>";
  }
  function tipHtml(term) {
    if (DATA.gates[term]) {
      const g = DATA.gates[term];
      return `<div class="tip-h">Quality gate ${g.title}</div>` + rows([
        ["Station", g.station], ["Who approves", g.who], ["Status", g.status], ["In Praxora", g.today],
        ["Planned in", g.planned],
      ]) + `<a class="tip-go" href="#gate-${term}">The gate in the table of gates →</a>`;
    }
    if (DATA.loops[term]) {
      const l = DATA.loops[term];
      return `<div class="tip-h">Feedback loop ${l.title}</div>` + rows([
        ["From → to", l.path], ["Status", l.status], ["In Praxora", l.today],
      ]) + `<a class="tip-go" href="#loop-${term}">The loop in the table of loops →</a>`;
    }
    if (DATA.roles[term]) {
      const r = DATA.roles[term];
      return `<div class="tip-h">${r.title}: a role of the flow</div>` + rows([
        ["Approves", r.approves], ["Where it acts", r.where], ["Status", r.status], ["In Praxora", r.today],
      ]) + `<a class="tip-go" href="#role-${term}">The role in the table of roles →</a>`;
    }
    return "";
  }
  function placeTip(target) {
    const r = target.getBoundingClientRect();
    tip.style.left = "0px";
    tip.style.top = "0px";
    const w = tip.offsetWidth;
    const h = tip.offsetHeight;
    const left = clamp(r.left, 8, innerWidth - w - 8);
    const below = r.bottom + 8;
    const top = below + h > innerHeight - 8 && r.top - h - 8 > 8 ? r.top - h - 8 : below;
    tip.style.left = left + "px";
    tip.style.top = clamp(top, 8, innerHeight - h - 8) + "px";
  }
  function showTip(target, pin = false) {
    const html = tipHtml(target.dataset.term);
    if (!html) return;
    clearTimeout(hideTimer);
    if (tipFor !== target) {
      tip.innerHTML = html;
      tipFor = target;
    }
    pinned = pin;
    tip.classList.add("on");
    tip.classList.toggle("pinned", pin);
    target.setAttribute("aria-describedby", "tip");
    placeTip(target);
  }
  function hideTip(force = false) {
    if (pinned && !force) return;
    pinned = false;
    tip.classList.remove("on", "pinned");
    if (tipFor) tipFor.removeAttribute("aria-describedby");
    tipFor = null;
  }
  function hideSoon() {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => { if (!tip.matches(":hover")) hideTip(); }, 180);
  }
  document.addEventListener("mouseover", (event) => {
    const term = event.target.closest(".term");
    if (term && !pinned) showTip(term);
    else if (event.target.closest(".tip")) clearTimeout(hideTimer);
  });
  document.addEventListener("mouseout", (event) => {
    if (event.target.closest(".term, .tip") && !pinned) hideSoon();
  });
  document.addEventListener("focusin", (event) => {
    const term = event.target.closest(".term");
    if (term && !pinned) showTip(term);
  });
  document.addEventListener("focusout", (event) => {
    if (event.target.closest(".term") && !pinned) hideSoon();
  });
  document.addEventListener("click", (event) => {
    const term = event.target.closest(".term");
    if (term) {
      if (pinned && tipFor === term) hideTip(true);
      else showTip(term, true);
      return;
    }
    if (!event.target.closest(".tip")) hideTip(true);
  });
  document.addEventListener("keydown", (event) => {
    const term = event.target.closest && event.target.closest(".term");
    if (term && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      showTip(term, !(pinned && tipFor === term));
    }
  });
  window.addEventListener("scroll", () => { if (tipFor && tip.classList.contains("on")) placeTip(tipFor); }, {
    passive: true,
  });

  /* ------------------------------------------------------------ the station explorer */

  const explorer = (() => {
    const box = $("#explorer");
    const stations = DATA.stations;
    const byKey = new Map(stations.map((s) => [s.key, s]));
    const keys = stations.map((s) => s.key);
    let current = null;

    const bands = el("div", { class: "ex-bands" });
    for (const band of DATA.bands) {
      const members = stations.filter((s) => s.band === band.id);
      if (!members.length) continue;
      const group = el("div", { class: "ex-band", "data-band": band.id });
      group.append(el("div", { class: "ex-band-name" }, band.name));
      const chips = el("div", { class: "ex-chips" });
      for (const s of members) {
        const chip = el("button", { type: "button", class: "ex-chip", "data-key": s.key, "aria-pressed": "false" });
        chip.innerHTML = `<b>${s.label || "•"}</b>${s.name}` +
          (s.statusKey ? `<span class="st-dot" data-status="${s.statusKey}" aria-hidden="true"></span>` : "");
        chip.addEventListener("click", () => select(s.key, false));
        chips.append(chip);
      }
      group.append(chips);
      bands.append(group);
    }
    const panel = el("div", { class: "ex-panel", "aria-live": "polite" });
    box.append(bands, panel);

    function gateCard(g) {
      const key = (g.status.match(/data-status="(\w+)"/) || [])[1] || "";
      return `<div class="ex-gate" data-status="${key}"><div class="ex-gate-head">` +
        `<b><span class="term gate" data-term="${g.id}" tabindex="0">${g.id}</span> ${g.title.split(" · ")[1]}</b>` +
        `${g.status}</div>${g.today}</div>`;
    }

    function render(s) {
      const i = keys.indexOf(s.key);
      const prev = stations[i - 1];
      const next = stations[i + 1];
      const gates = s.gates.map((g) => `<span class="term gate" data-term="${g.id}" tabindex="0">${g.id}</span>`).join("");
      const steps = s.steps.length ? `<ol class="ex-steps">` + s.steps.map((st) =>
        `<li><div class="ex-step-head"><a href="#step-${st.n}"><b>${st.n}</b> ${st.name}</a>${st.status}</div>` +
        `<div>${st.runs}</div><div class="ex-step-roles">${st.roles}</div></li>`).join("") + `</ol>` : "";
      const cell = (title, html, wide = false) =>
        html ? `<div class="ex-cell${wide ? " wide" : ""}"><h5>${title}</h5>${html}</div>` : "";
      panel.dataset.band = s.band;
      panel.innerHTML = `
        <div class="ex-head">
          <div class="ex-num">${s.label || "•"}</div>
          <div class="ex-title"><div class="ex-tag">${s.bandName}</div><h4>${s.name}</h4>
            <div class="ex-status">${s.status}</div></div>
          <div class="ex-gates">${gates}</div>
        </div>
        <div class="ex-grid">
          ${cell("The skills that run it", s.skills, true)}
          ${cell("Writes", s.writes)}
          ${cell("The roles that approve it", s.roles)}
          ${cell("The steps of a run here", steps, true)}
        </div>
        ${s.gates.length ? `<div class="ex-gatecards"><h5>The quality gates here</h5><div class="ex-gatelist">` +
          s.gates.map(gateCard).join("") + `</div></div>` : ""}
        <div class="ex-nav">
          <button type="button" data-go="prev" ${prev ? "" : "disabled"}>← ${prev ? prev.name : ""}</button>
          <a href="#st-${s.key}">The row in the table of stations</a>
          <button type="button" data-go="next" ${next ? "" : "disabled"}>${next ? next.name : ""} →</button>
        </div>`;
      $('[data-go="prev"]', panel).addEventListener("click", () => prev && select(prev.key, false));
      $('[data-go="next"]', panel).addEventListener("click", () => next && select(next.key, false));
      if (document.body.dataset.status) statuses.refresh();
    }

    function select(key, scroll) {
      const s = byKey.get(key);
      if (!s) return;
      current = key;
      for (const chip of $$(".ex-chip", box)) chip.setAttribute("aria-pressed", String(chip.dataset.key === key));
      render(s);
      if (scroll) {
        $("#explore-the-stations").scrollIntoView({ behavior: "smooth", block: "start" });
        flash(box);
      }
    }

    box.addEventListener("keydown", (event) => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key) || event.target.closest("input")) return;
      const i = keys.indexOf(current) + (event.key === "ArrowRight" ? 1 : -1);
      if (i < 0 || i >= keys.length) return;
      event.preventDefault();
      select(keys[i], false);
      const chip = $(`.ex-chip[data-key="${CSS.escape(keys[i])}"]`, box);
      if (chip) chip.focus();
    });

    select(keys.includes("1") ? "1" : keys[0], false);
    return { select };
  })();

  /* ------------------------------------------------------------ the search */

  const search = $("#search");
  const count = $("#search-count");
  let hits = [];
  let hit = -1;
  let searchTimer = 0;

  function clearHits() {
    for (const mark of $$("mark.hit", main)) {
      const parent = mark.parentNode;
      parent.replaceChild(document.createTextNode(mark.textContent), mark);
      parent.normalize();
    }
    hits = [];
    hit = -1;
    for (const a of tocLinks.values()) {
      a.classList.remove("dim");
      const badge = $(".cnt", a);
      if (badge) badge.remove();
    }
  }
  function runSearch() {
    clearHits();
    const query = search.value.trim().toLowerCase();
    if (query.length < 2) { count.textContent = ""; return; }
    const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        const parent = node.parentElement;
        if (!parent || parent.closest(".hlink, button, .hotspots, .tips, script, style")) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const text = node.nodeValue;
      const lower = text.toLowerCase();
      let at = lower.indexOf(query);
      if (at < 0) continue;
      const frag = document.createDocumentFragment();
      let last = 0;
      while (at >= 0) {
        frag.append(text.slice(last, at));
        const mark = el("mark", { class: "hit" });
        mark.textContent = text.slice(at, at + query.length);
        frag.append(mark);
        hits.push(mark);
        last = at + query.length;
        at = lower.indexOf(query, last);
      }
      frag.append(text.slice(last));
      node.parentNode.replaceChild(frag, node);
    }
    const perHeading = new Map();
    for (const mark of hits) {
      let owner = null;
      for (const h of headings) {
        if (h.compareDocumentPosition(mark) & Node.DOCUMENT_POSITION_FOLLOWING) owner = h;
        else break;
      }
      if (owner) perHeading.set(owner.id, (perHeading.get(owner.id) || 0) + 1);
    }
    for (const [id, a] of tocLinks) {
      const n = perHeading.get(id);
      if (n) a.append(el("span", { class: "cnt" }, String(n)));
      else a.classList.add("dim");
    }
    if (hits.length) step(0);
    else count.textContent = "no match";
  }
  function step(i) {
    if (!hits.length) return;
    if (hit >= 0) hits[hit].classList.remove("cur");
    hit = (i + hits.length) % hits.length;
    const mark = hits[hit];
    mark.classList.add("cur");
    count.textContent = `${hit + 1} of ${hits.length}`;
    const row = mark.closest("tr");
    if (row && row.hidden) row.hidden = false;
    mark.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  search.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(runSearch, 180);
  });
  search.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      clearTimeout(searchTimer);
      if (!hits.length && search.value.trim().length >= 2) runSearch();
      else step(hit + (event.shiftKey ? -1 : 1));
    } else if (event.key === "Escape") {
      search.value = "";
      clearHits();
      count.textContent = "";
      search.blur();
    }
  });
  $("#search-next").addEventListener("click", () => step(hit + 1));
  $("#search-prev").addEventListener("click", () => step(hit - 1));
  document.addEventListener("keydown", (event) => {
    const typing = event.target.closest && event.target.closest("input, textarea");
    if (typing || viewer.isOpen()) return;
    if (event.key === "/" || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k")) {
      event.preventDefault();
      search.focus();
      search.select();
    } else if (event.key === "Escape") {
      hideTip(true);
      closeNav();
    }
  });

  /* ------------------------------------------------------------ the parts with one status */

  const statuses = (() => {
    const panel = $("#status-panel");
    const NAMES = {
      done: ["✓", "Built", "works today, in the delivery pipeline or in Praxora"],
      part: ["◐", "Partly", "works in a narrower form; the row names what is missing"],
      plan: ["→", "Planned", "a phase of the roadmap names it"],
      none: ["✕", "Not planned", "no phase of the roadmap covers it"],
    };
    let marks = [];
    let at = -1;

    function clear() {
      for (const node of $$(".status-hit, .status-miss, .status-cur", main)) {
        node.classList.remove("status-hit", "status-miss", "status-cur");
      }
    }
    function visible(node) {
      return node.offsetParent !== null || node.getClientRects().length > 0;
    }
    function apply(status) {
      clear();
      for (const table of $$("table", main)) {
        const bodyRows = $$("tbody tr", table);
        if (!bodyRows.some((tr) => tr.querySelector(".st"))) continue;
        for (const tr of bodyRows) {
          tr.classList.add(tr.querySelector(`.st[data-status="${status}"]`) ? "status-hit" : "status-miss");
        }
      }
      for (const list of $$(".doc-list", main)) {
        const items = $$(":scope > li", list);
        if (!items.some((li) => li.querySelector(".st"))) continue;
        for (const li of items) {
          li.classList.add(li.querySelector(`.st[data-status="${status}"]`) ? "status-hit" : "status-miss");
        }
      }
      marks = $$(`.st[data-status="${status}"]`, main).filter((n) => visible(n) && !n.closest(".legend"));
      at = -1;
    }
    function show(status) {
      const [sign, name, what] = NAMES[status];
      panel.dataset.status = status;
      panel.innerHTML = `
        <div class="av">${sign}</div>
        <div class="rp-body">
          <div class="rp-title">${name}</div>
          <div class="rp-line">${what}. The rows and the points with this status are marked; the rest are dimmed.</div>
        </div>
        <div class="rp-nav">
          <span class="rp-count">${marks.length} marks</span>
          <button type="button" class="icon-btn" data-rp="prev" aria-label="Previous mark">↑</button>
          <button type="button" class="icon-btn" data-rp="next" aria-label="Next mark">↓</button>
          <button type="button" class="icon-btn" data-rp="close" aria-label="Show every status">×</button>
        </div>`;
      panel.hidden = false;
      $('[data-rp="prev"]', panel).addEventListener("click", () => move(-1));
      $('[data-rp="next"]', panel).addEventListener("click", () => move(1));
      $('[data-rp="close"]', panel).addEventListener("click", () => set(null));
    }
    function move(delta) {
      if (!marks.length) return;
      if (at >= 0) marks[at].classList.remove("status-cur");
      if (at < 0 && delta > 0) {
        at = marks.findIndex((n) => n.getBoundingClientRect().top > 160);
        if (at < 0) at = 0;
      } else {
        at = (at + delta + marks.length) % marks.length;
      }
      marks[at].classList.add("status-cur");
      marks[at].scrollIntoView({ behavior: "smooth", block: "center" });
      $(".rp-count", panel).textContent = `${at + 1} of ${marks.length}`;
    }
    function set(status) {
      for (const button of $$(".st-btn")) button.setAttribute("aria-pressed", String(button.dataset.status === status));
      if (!status) {
        delete document.body.dataset.status;
        document.body.classList.remove("with-role");
        panel.hidden = true;
        clear();
        return;
      }
      document.body.dataset.status = status;
      document.body.classList.add("with-role");
      apply(status);
      show(status);
    }
    for (const button of $$(".st-btn")) {
      button.addEventListener("click", () =>
        set(document.body.dataset.status === button.dataset.status ? null : button.dataset.status));
    }
    return {
      refresh() {
        const status = document.body.dataset.status;
        if (status) {
          apply(status);
          const counter = $(".rp-count", panel);
          if (counter) counter.textContent = `${marks.length} marks`;
        }
      },
    };
  })();

  /* ------------------------------------------------------------ the table filters */

  for (const wrap of $$(".table-wrap", main)) {
    const bodyRows = $$("tbody tr", wrap);
    if (bodyRows.length < 8) continue;
    const bar = el("div", { class: "tfilter" });
    const input = el("input", {
      type: "search",
      placeholder: `Filter the ${bodyRows.length} rows…`,
      "aria-label": "Filter the rows of this table",
    });
    const info = el("span", { class: "tinfo", "aria-live": "polite" });
    bar.append(input, info);
    wrap.before(bar);
    input.addEventListener("input", () => {
      const query = input.value.trim().toLowerCase();
      let shown = 0;
      for (const tr of bodyRows) {
        const keep = !query || tr.textContent.toLowerCase().includes(query);
        tr.hidden = !keep;
        shown += keep ? 1 : 0;
      }
      info.textContent = query ? `${shown} of ${bodyRows.length} rows` : "";
    });
  }

  /* ------------------------------------------------------------ the diagrams and their viewer */

  const viewer = (() => {
    const box = $("#viewer");
    const stage = $("#viewer-stage");
    const img = $("#viewer-img");
    const caption = $("#viewer-cap");
    const zoomLabel = $("#viewer-zoom");
    const openLink = $("#viewer-open");
    const figures = $$("figure.fig", main);
    let index = 0;
    let scale = 1;
    let tx = 0;
    let ty = 0;
    let natural = [1, 1];
    let returnFocus = null;

    function apply() {
      img.style.transform = `translate(${tx}px, ${ty}px) scale(${scale})`;
      zoomLabel.textContent = Math.round(scale * 100) + "%";
    }
    function fit() {
      const [w, h] = natural;
      scale = Math.min(stage.clientWidth / w, stage.clientHeight / h) * 0.97;
      tx = (stage.clientWidth - w * scale) / 2;
      ty = Math.max(0, (stage.clientHeight - h * scale) / 2);
      apply();
    }
    function zoomAt(x, y, factor) {
      const next = clamp(scale * factor, 0.05, 6);
      const k = next / scale;
      tx = x - (x - tx) * k;
      ty = y - (y - ty) * k;
      scale = next;
      apply();
    }
    function actualSize() {
      const cx = stage.clientWidth / 2;
      const cy = stage.clientHeight / 2;
      zoomAt(cx, cy, 1 / scale);
    }
    function show(i) {
      index = (i + figures.length) % figures.length;
      const fig = figures[index];
      const source = $("img", fig);
      natural = [Number(fig.dataset.w), Number(fig.dataset.h)];
      img.src = source.getAttribute("src");
      img.alt = source.alt;
      img.style.width = natural[0] + "px";
      img.style.height = natural[1] + "px";
      caption.textContent = `${index + 1} of ${figures.length} · ${source.alt}`;
      caption.title = source.alt;
      openLink.href = source.getAttribute("src");
      fit();
    }
    function open(i) {
      returnFocus = document.activeElement;
      box.hidden = false;
      document.body.classList.add("noscroll");
      hideTip(true);
      show(i);
      $('[data-v="close"]', box).focus();
    }
    function close() {
      box.hidden = true;
      document.body.classList.remove("noscroll");
      if (returnFocus) returnFocus.focus();
    }

    for (const [i, fig] of figures.entries()) {
      $(".fig-frame", fig).addEventListener("click", (event) => {
        if (!event.target.closest(".hot")) open(i);
      });
      for (const button of $$(".fig-btn", fig)) {
        button.addEventListener("click", () => {
          if (button.dataset.act === "zoom") open(i);
          else {
            const on = fig.classList.toggle("show-hot");
            button.setAttribute("aria-pressed", String(on));
          }
        });
      }
    }
    box.addEventListener("click", (event) => {
      const button = event.target.closest("[data-v]");
      if (!button) return;
      const cx = stage.clientWidth / 2;
      const cy = stage.clientHeight / 2;
      ({
        prev: () => show(index - 1),
        next: () => show(index + 1),
        in: () => zoomAt(cx, cy, 1.4),
        out: () => zoomAt(cx, cy, 1 / 1.4),
        fit,
        one: actualSize,
        close,
      })[button.dataset.v]();
    });
    stage.addEventListener("wheel", (event) => {
      event.preventDefault();
      const r = stage.getBoundingClientRect();
      const speed = event.deltaMode === 1 ? 0.05 : 0.0022;
      zoomAt(event.clientX - r.left, event.clientY - r.top, Math.exp(-event.deltaY * speed));
    }, { passive: false });
    stage.addEventListener("dblclick", (event) => {
      const r = stage.getBoundingClientRect();
      zoomAt(event.clientX - r.left, event.clientY - r.top, 2);
    });
    const pointers = new Map();
    let pinch = null;
    stage.addEventListener("pointerdown", (event) => {
      stage.setPointerCapture(event.pointerId);
      pointers.set(event.pointerId, [event.clientX, event.clientY]);
      stage.classList.add("dragging");
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = Math.hypot(a[0] - b[0], a[1] - b[1]);
      }
    });
    stage.addEventListener("pointermove", (event) => {
      if (!pointers.has(event.pointerId)) return;
      const [px, py] = pointers.get(event.pointerId);
      pointers.set(event.pointerId, [event.clientX, event.clientY]);
      if (pointers.size === 2 && pinch) {
        const [a, b] = [...pointers.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        const r = stage.getBoundingClientRect();
        zoomAt((a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top, d / pinch);
        pinch = d;
        return;
      }
      tx += event.clientX - px;
      ty += event.clientY - py;
      apply();
    });
    const release = (event) => {
      pointers.delete(event.pointerId);
      if (pointers.size < 2) pinch = null;
      if (!pointers.size) stage.classList.remove("dragging");
    };
    stage.addEventListener("pointerup", release);
    stage.addEventListener("pointercancel", release);
    document.addEventListener("keydown", (event) => {
      if (box.hidden) return;
      const cx = stage.clientWidth / 2;
      const cy = stage.clientHeight / 2;
      const keys = {
        Escape: close,
        ArrowLeft: () => show(index - 1),
        ArrowRight: () => show(index + 1),
        "+": () => zoomAt(cx, cy, 1.4),
        "=": () => zoomAt(cx, cy, 1.4),
        "-": () => zoomAt(cx, cy, 1 / 1.4),
        "0": fit,
        "1": actualSize,
      };
      if (keys[event.key]) {
        event.preventDefault();
        keys[event.key]();
      } else if (event.key === "Tab") {
        const focusable = $$("button, a[href]", box);
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
      }
    });
    window.addEventListener("resize", () => { if (!box.hidden) fit(); });
    return { isOpen: () => !box.hidden };
  })();

  /* ------------------------------------------------------------ start */

  onScroll();
  if (location.hash) setTimeout(() => goTo(location.hash, false), 60);
})();

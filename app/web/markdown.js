/* Praxora — Markdown for the agent's replies (PRAX-022): `PX.markdown(text)` turns Markdown into DOM nodes.
 *
 * markdown-it (vendor/markdown-it/) parses the text into tokens, with raw HTML off, and this module builds the
 * nodes from the tokens with PX.h and text nodes, so nothing of the text is ever parsed as HTML:
 * - raw HTML in the text stays text (markdown-it's `html: false`);
 * - a link is an element only for an absolute http, https or mailto address that PX.safeUrl accepts; any
 *   other link is its text, in `span.px-md-a-off`: `javascript:`, a relative path, a fragment, and `vscode:`,
 *   which would run VS Code's URL handler on one click with an address the agent may have read from a file
 *   (the page's own "open in VS Code" links are built by the server, never from a reply);
 * - an image is its alt text: the page loads nothing outside the server;
 * - fenced code is highlighted by highlight.js (vendor/highlight/) when its fence names a language it knows,
 *   built from highlight.js's token tree as spans with its `hljs-*` classes and text nodes, and is plain text
 *   otherwise. The colours of those classes are the design tokens' (`--hl-*`, in style.css); no theme sheet.
 */
'use strict';

(function () {
  const { h } = PX;

  const md = typeof window.markdownit === 'function'
    ? window.markdownit({ html: false, linkify: false, typographer: false })
    : null;
  const hljs = window.hljs || null;

  // The elements a token may open: [tag, class]. A heading's tag comes from the token (h1 … h6).
  const OPENS = {
    paragraph_open: ['p', 'px-md-p'],
    heading_open: [null, 'px-md-h'],
    bullet_list_open: ['ul', 'px-md-ul'],
    ordered_list_open: ['ol', 'px-md-ol'],
    list_item_open: ['li', 'px-md-li'],
    blockquote_open: ['blockquote', 'px-md-quote'],
    table_open: ['table', 'px-md-table'],
    thead_open: ['thead', null],
    tbody_open: ['tbody', null],
    tr_open: ['tr', null],
    th_open: ['th', 'px-md-th'],
    td_open: ['td', 'px-md-td'],
    em_open: ['em', 'px-md-em'],
    strong_open: ['strong', 'px-md-strong'],
    s_open: ['s', 'px-md-s'],
  };
  const HEADING = /^h[1-6]$/;
  const ALIGN = /^text-align:(left|center|right)$/;
  const LINK = /^(https?|mailto):/i;

  // The element a token opens; `null` when it opens none (a hidden paragraph of a tight list), so its
  // children go to the element around it.
  function open(t) {
    if (t.type === 'link_open') {
      const href = t.attrGet('href') || '';
      if (!LINK.test(href) || !PX.safeUrl(href)) return h('span', { class: 'px-md-a-off' });
      return h('a', { class: 'px-md-a', href, title: t.attrGet('title') || null, target: '_blank', rel: 'noopener noreferrer' });
    }
    const known = OPENS[t.type];
    if (!known) return h('span', null);
    if (t.hidden) return null;
    const tag = known[0] || (HEADING.test(t.tag) ? t.tag : 'p');
    const props = { class: known[0] ? known[1] : [known[1], 'px-md-' + tag] };
    const style = t.attrGet('style');
    if (style && ALIGN.test(style)) props.style = { textAlign: ALIGN.exec(style)[1] };
    const start = t.attrGet('start');
    if (t.type === 'ordered_list_open' && start && /^\d{1,9}$/.test(start)) props.start = start;
    return h(tag, props);
  }

  // One token that opens and closes nothing.
  function leaf(t, into) {
    switch (t.type) {
      case 'inline': build(t.children || [], into); break;
      case 'softbreak': into.appendChild(document.createTextNode('\n')); break;
      case 'hardbreak': into.appendChild(h('br')); break;
      case 'code_inline': into.appendChild(h('code', { class: 'px-md-icode' }, t.content)); break;
      case 'image': into.appendChild(document.createTextNode(t.content || '')); break;
      case 'fence': into.appendChild(codeBlock(t.info, t.content)); break;
      case 'code_block': into.appendChild(codeBlock('', t.content)); break;
      case 'hr': into.appendChild(h('hr', { class: 'px-md-hr' })); break;
      default: if (t.content) into.appendChild(document.createTextNode(t.content));
    }
  }

  function build(tokens, root) {
    const stack = [root];
    for (const t of tokens) {
      const top = stack[stack.length - 1];
      if (t.nesting === 1) {
        const el = open(t);
        if (el) top.appendChild(el);
        stack.push(el || top);
      } else if (t.nesting === -1) {
        if (stack.length > 1) stack.pop();
      } else {
        leaf(t, top);
      }
    }
    return root;
  }

  // highlight.js's class for a scope, as its own HTML renderer writes it: `title.function` → `hljs-title
  // function_`, `language:xml` → `language-xml`.
  function scopeClass(scope) {
    if (scope.startsWith('language:')) return 'language-' + scope.slice(9).replace(/[^\w-]/g, '');
    const [first, ...rest] = scope.split('.');
    return ['hljs-' + first, ...rest.map((x, i) => x + '_'.repeat(i + 1))].join(' ');
  }

  // The token tree of highlight.js's result into `into`: strings as text nodes, scopes as spans.
  function addTree(into, node) {
    if (typeof node === 'string') {
      into.appendChild(document.createTextNode(node));
      return;
    }
    const el = node.scope ? h('span', { class: scopeClass(node.scope) }) : into;
    for (const child of node.children || []) addTree(el, child);
    if (el !== into) into.appendChild(el);
  }

  function highlighted(code, lang, text) {
    let tree = null;
    try {
      const result = hljs.highlight(text, { language: lang, ignoreIllegals: true });
      tree = result && result._emitter && result._emitter.root;
    } catch (_) { tree = null; }
    if (tree) addTree(code, tree);
    else code.appendChild(document.createTextNode(text));
  }

  // A fenced or indented code block: its language as the fence names it, and the code, highlighted when
  // highlight.js knows the language.
  function codeBlock(info, content) {
    const lang = String(info || '').trim().split(/\s+/)[0] || '';
    const known = lang && hljs && hljs.getLanguage(lang) ? lang : '';
    const text = content.endsWith('\n') ? content.slice(0, -1) : content;
    const code = h('code', { class: ['px-md-code', 'hljs', known && 'language-' + known.toLowerCase().replace(/[^\w-]/g, '')] });
    if (known) highlighted(code, known, text);
    else code.appendChild(document.createTextNode(text));
    return h('div', { class: 'px-md-codeblock', dataset: lang ? { lang } : null },
      h('div', { class: 'px-md-codehead' }, h('span', { class: 'px-md-lang' }, lang || 'text')),
      h('pre', { class: 'px-md-codebody px-scroll' }, code));
  }

  // PX.markdown(text) → a DocumentFragment of the rendered Markdown. Without the vendored parser it is the
  // text, as one text node.
  PX.markdown = function markdown(text) {
    const src = text == null ? '' : String(text);
    const frag = document.createDocumentFragment();
    if (!md) {
      frag.appendChild(document.createTextNode(src));
      return frag;
    }
    return build(md.parse(src, {}), frag);
  };
})();

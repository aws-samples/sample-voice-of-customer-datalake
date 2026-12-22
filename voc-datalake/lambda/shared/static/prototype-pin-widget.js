/*
 * VoC prototype pin widget (docs/feedback-forms.md) — injected into generated
 * prototype HTML by shared/prototype_pins.py::inject_pin_widget.
 *
 * Self-contained, no third-party code. Two ways a pin leaves the page:
 *  - FRAMED (inside the VoC prototype viewer): handed to the HOST FRAME with
 *    postMessage; the host submits it through the public
 *    POST /feedback-forms/{form_id}/submit route.
 *  - STANDALONE (no parent frame) with a `submitUrl`: POSTed straight to that
 *    same public route of THIS form — the one URL the prototype CSP allows in
 *    connect-src (lib/utils/prototype-csp.ts). No credentials, no Authorization
 *    header, no referrer (a signed prototype URL carries its signature in the
 *    query); the route's own rate limit applies.
 * Standalone without a submitUrl (local dev, an older prototype) the widget says
 * where to open the prototype instead.
 *
 * The validation card (7.68.00, lambda/shared/prototype_validation.py). Once
 * mounted, the widget asks its form for the Validate step's questions with an
 * empty version 2 response ({answers: {}}) on that same route (framed: through
 * the host). A form that asks some answers with the card; the widget then shows
 * "Tell us how it went" beside Feedback, and the tester's answers go the same
 * way as {answers, form_revision, language}. No other URL is ever contacted, so
 * the prototype CSP keeps its single connect-src. A form that asks none, a host
 * that predates the card, or no network: no card, and pins work as before. A
 * failed send keeps the card open with the answers given.
 *
 * Messages. widget → host go to window.parent, targeted at the host's origin
 * (`location.origin` is the URL origin even in this opaque-origin, sandboxed
 * document). The ready message transfers a private MessageChannel port and
 * host → widget messages arrive on it: the host cannot target an opaque window
 * by origin (lib/utils/prototype-csp.ts). A window message from the host's
 * origin is still accepted, for a host that predates the port:
 *   widget → host  {source:'voc-pin-widget', type:'submit', formId, requestId, body}
 *                  {source:'voc-pin-widget', type:'ready', formId, review}
 *                  {source:'voc-pin-widget', type:'escape'}
 *                  {source:'voc-pin-widget', type:'size', height}   (7.627.00: the page's height, framed only)
 *                  {source:'voc-pin-widget', type:'card' | 'answer', formId, requestId, body}
 *   host → widget  {source:'voc-pin-host', type:'result', requestId, ok}
 *                  {source:'voc-pin-host', type:'card', requestId, ok, card}
 *                  {source:'voc-pin-host', type:'answer', requestId, ok}
 *                  {source:'voc-pin-host', type:'show', pins:[{pin_id, number, selector, bbox, status}]}
 *                  {source:'voc-pin-host', type:'hide'}
 *
 * Escape. A key pressed in this frame never reaches the host page, and the host
 * cannot listen inside an opaque-origin document, so the widget forwards an Escape
 * it does not use itself (no pin being picked, no widget panel open) as the escape
 * message: the host's overlay (ModalShell, the Enlarge dialog) closes on it (#386).
 * `document.open()` erases every listener on this window and document; a
 * MutationObserver (which it keeps) sees the document's children replaced and
 * re-attaches the key and message listeners, so a prototype that rewrites itself
 * stays closable.
 *
 * Console errors and unhandled rejections are captured by this widget's own
 * listener (last 20, each ≤500 chars) and redacted here AND on the server.
 */
(function () {
  'use strict';

  var MAX_CONSOLE = 20;
  var MAX_CONSOLE_CHARS = 500;
  var MAX_SNIPPET = 200;
  var MAX_SELECTOR = 512;
  var MAX_COMMENT = 2000;
  var MAX_ROUTE = 300;
  var MAX_UA = 300;
  var MAX_DEPTH = 6;
  var PREFIX = 'voc-pin-';

  // ---- Redaction (mirrors shared/prototype_pins.py::redact) -----------------
  function redact(text) {
    var out = String(text == null ? '' : text);
    out = out.replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, '[email]');
    out = out.replace(/\beyJ[\w-]+\.[\w-]+\.[\w-]+/g, '[token]');
    out = out.replace(/\bbearer\s+[^\s&,;]+/gi, 'Bearer [redacted]');
    out = out.replace(
      /\b(token|access_token|id_token|api[_-]?key|key|secret|password|passwd|signature|sig)\s*[=:]\s*("[^"]*"|'[^']*'|[^\s&,;]+)/gi,
      '$1=[redacted]');
    out = out.replace(/[A-Za-z0-9_\-+/=]{24,}/g, function (m) {
      return (/\d/.test(m) && /[A-Za-z]/.test(m)) ? '[token]' : m;
    });
    return out.replace(/\d(?:[\s-]?\d){4,}/g, '[number]');
  }

  function clip(text, limit) {
    var s = String(text == null ? '' : text);
    return s.length > limit ? s.slice(0, limit) : s;
  }

  // ---- Console capture -------------------------------------------------------
  var consoleLog = [];
  function record(level, parts) {
    var message = '';
    for (var i = 0; i < parts.length; i += 1) {
      var p = parts[i];
      var piece;
      if (p && p.message) piece = p.name ? p.name + ': ' + p.message : p.message;
      else if (typeof p === 'string') piece = p;
      else { try { piece = JSON.stringify(p); } catch (e) { piece = String(p); } }
      message += (i ? ' ' : '') + clip(piece, MAX_CONSOLE_CHARS * 2);
    }
    message = clip(redact(message.trim()), MAX_CONSOLE_CHARS);
    if (!message) return;
    consoleLog.push({ level: level, message: message });
    if (consoleLog.length > MAX_CONSOLE) consoleLog.splice(0, consoleLog.length - MAX_CONSOLE);
  }

  function installConsoleCapture(win) {
    var original = win.console && win.console.error;
    if (original && !original.__vocPin) {
      var wrapped = function () {
        record('error', Array.prototype.slice.call(arguments));
        return original.apply(this, arguments);
      };
      wrapped.__vocPin = true;
      win.console.error = wrapped;
    }
    win.addEventListener('error', function (e) {
      if (e && e.target && e.target !== win) return; // resource load errors
      record('error', [e && (e.error || e.message) || 'Script error']);
    });
    win.addEventListener('unhandledrejection', function (e) {
      record('rejection', [e && e.reason !== undefined ? e.reason : 'Unhandled rejection']);
    });
  }

  // ---- Stable selector ---------------------------------------------------------
  function cssEscape(value) {
    if (typeof CSS !== 'undefined' && CSS.escape) return CSS.escape(value);
    return String(value).replace(/[^a-zA-Z0-9_\u00A0-\uFFFF-]/g, function (c) { return '\\' + c; });
  }

  function isOwn(el) {
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) {
      if (n.id && n.id.indexOf(PREFIX) === 0) return true;
    }
    return false;
  }

  function uniqueId(el, doc) {
    if (!el.id || el.id.indexOf(PREFIX) === 0) return '';
    var sel = '#' + cssEscape(el.id);
    try { return doc.querySelectorAll(sel).length === 1 ? sel : ''; } catch (e) { return ''; }
  }

  function segment(el) {
    var tag = el.tagName.toLowerCase();
    var parent = el.parentElement;
    if (!parent) return tag;
    var index = 0;
    var count = 0;
    for (var c = parent.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName === el.tagName) {
        count += 1;
        if (c === el) index = count;
      }
    }
    return count > 1 ? tag + ':nth-of-type(' + index + ')' : tag;
  }

  function buildSelector(target, doc) {
    var d = doc || document;
    if (!target || target.nodeType !== 1) return '';
    var parts = [];
    for (var n = target, depth = 0; n && n.nodeType === 1 && depth < MAX_DEPTH; n = n.parentElement, depth += 1) {
      var id = uniqueId(n, d);
      if (id) { parts.unshift(id); break; }
      if (n === d.body || n === d.documentElement) { parts.unshift(n.tagName.toLowerCase()); break; }
      parts.unshift(segment(n));
    }
    return clip(parts.join(' > '), MAX_SELECTOR);
  }

  // ---- Payload -------------------------------------------------------------------
  function pct(value, total) {
    if (!total) return 0;
    var p = (value / total) * 100;
    return Math.round(Math.min(Math.max(p, 0), 100) * 100) / 100;
  }

  function currentRoute(loc) {
    // Path + hash only: a signed prototype URL carries its credentials in the query.
    var path = loc && loc.pathname ? loc.pathname.split('/').pop() : '';
    return clip(redact(path + (loc && loc.hash ? loc.hash : '')), MAX_ROUTE);
  }

  function buildPayload(target, comment, win) {
    var w = win || window;
    var rect = target.getBoundingClientRect();
    var vw = w.innerWidth || 0;
    var vh = w.innerHeight || 0;
    return {
      text: clip(String(comment || '').trim(), MAX_COMMENT),
      pin: {
        selector: buildSelector(target, w.document),
        text_snippet: clip(redact((target.innerText || target.textContent || '').replace(/\s+/g, ' ').trim()), MAX_SNIPPET),
        bbox: { x: pct(rect.left, vw), y: pct(rect.top, vh), w: pct(rect.width, vw), h: pct(rect.height, vh) },
        viewport: { w: Math.round(vw), h: Math.round(vh) },
        scroll: { x: Math.round(w.scrollX || 0), y: Math.round(w.scrollY || 0) },
        route: currentRoute(w.location),
        user_agent: clip(w.navigator ? w.navigator.userAgent : '', MAX_UA),
        console: consoleLog.slice(-MAX_CONSOLE)
      }
    };
  }

  // ---- UI ------------------------------------------------------------------------------
  var state = { formId: '', submitUrl: '', seq: 0, pending: {}, markers: [], picking: false,
    cardSeq: 0, cardPending: {}, card: null, cardAsked: false, cardDone: false };

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) node.setAttribute(k, attrs[k]);
    if (text) node.textContent = text;
    return node;
  }

  var BASE = 'font:14px/1.4 system-ui,-apple-system,sans-serif;box-sizing:border-box;';
  var BUTTON = BASE + 'position:fixed;right:16px;bottom:16px;z-index:2147483646;padding:10px 16px;' +
    'border:0;border-radius:999px;background:#1f2937;color:#fff;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,.25);';
  var SECONDARY = BASE + 'padding:6px 12px;border:1px solid #d1d5db;border-radius:8px;background:#fff;cursor:pointer;';
  var PRIMARY = BASE + 'padding:6px 12px;border:0;border-radius:8px;background:#1f2937;color:#fff;cursor:pointer;';
  var PANEL = BASE + 'position:fixed;right:16px;bottom:64px;z-index:2147483647;width:300px;max-width:calc(100vw - 32px);' +
    'padding:12px;border-radius:12px;background:#fff;color:#111827;box-shadow:0 8px 24px rgba(0,0,0,.25);';

  function hasParentFrame() {
    try { return window.parent && window.parent !== window; } catch (e) { return false; }
  }

  function closePanel() {
    var panel = document.getElementById(PREFIX + 'panel');
    if (panel) panel.parentNode.removeChild(panel);
    clearHighlight();
  }

  function showPanel(children) {
    closePanel();
    var panel = el('div', { id: PREFIX + 'panel', role: 'dialog', 'aria-label': 'Prototype feedback', style: PANEL });
    for (var i = 0; i < children.length; i += 1) panel.appendChild(children[i]);
    document.body.appendChild(panel);
    return panel;
  }

  function notice(text) {
    var panel = showPanel([el('p', { style: 'margin:0 0 8px;' }, text)]);
    var ok = el('button', { type: 'button', style: SECONDARY }, 'Close');
    ok.addEventListener('click', closePanel);
    panel.appendChild(ok);
  }

  var highlight = null;
  function clearHighlight() {
    if (highlight && highlight.parentNode) highlight.parentNode.removeChild(highlight);
    highlight = null;
  }

  function outline(target) {
    clearHighlight();
    var r = target.getBoundingClientRect();
    highlight = el('div', { id: PREFIX + 'highlight', style: 'position:fixed;pointer-events:none;z-index:2147483645;' +
      'border:2px solid #f59e0b;border-radius:4px;left:' + r.left + 'px;top:' + r.top + 'px;width:' + r.width + 'px;height:' + r.height + 'px;' });
    document.body.appendChild(highlight);
  }

  // 'host' (postMessage to the viewer), 'direct' (own submit route) or 'none'.
  function transport() {
    if (hasParentFrame()) return 'host';
    return state.submitUrl ? 'direct' : 'none';
  }

  // POST `body` to this form's own submit route (the one connect-src): {ok, data} (data: its JSON, or null).
  function postDirect(body) {
    var failed = { ok: false, data: null };
    try {
      return window.fetch(state.submitUrl, {
        method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer',
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
      }).then(function (response) {
        if (!response || !response.ok) return failed;
        if (typeof response.json !== 'function') return { ok: true, data: null };
        return response.json().then(function (data) { return { ok: true, data: data }; },
          function () { return { ok: true, data: null }; });
      }, function () { return failed; });
    } catch (e) {
      return Promise.resolve(failed);
    }
  }

  function submitDirect(body) {
    return postDirect(body).then(function (result) {
      notice(result.ok ? 'Thanks — your pin was saved.' : 'Your pin could not be saved. Please try again.');
    });
  }

  function send(body) {
    if (transport() === 'direct') return submitDirect(body);
    state.seq += 1;
    var requestId = 'r' + state.seq;
    state.pending[requestId] = true;
    window.parent.postMessage({ source: 'voc-pin-widget', type: 'submit', formId: state.formId, requestId: requestId, body: body },
      window.location.origin);
    return requestId;
  }

  function composer(target) {
    var area = el('textarea', { id: PREFIX + 'comment', rows: '4', maxlength: String(MAX_COMMENT),
      'aria-label': 'Your comment', placeholder: 'What should change here?',
      style: BASE + 'width:100%;padding:8px;border:1px solid #d1d5db;border-radius:8px;resize:vertical;' });
    var row = el('div', { style: 'display:flex;gap:8px;justify-content:flex-end;margin-top:8px;' });
    var cancel = el('button', { type: 'button', style: SECONDARY }, 'Cancel');
    var submit = el('button', { type: 'button', style: PRIMARY }, 'Send');
    cancel.addEventListener('click', closePanel);
    submit.addEventListener('click', function () {
      var text = area.value.trim();
      if (!text) { area.focus(); return; }
      submit.disabled = true;
      send(buildPayload(target, text, window));
    });
    row.appendChild(cancel);
    row.appendChild(submit);
    showPanel([el('p', { style: 'margin:0 0 8px;font-weight:600;' }, 'Comment on this element'), area, row]);
    outline(target);
    area.focus();
  }

  function stopPicking() {
    state.picking = false;
    document.documentElement.style.cursor = '';
    document.removeEventListener('click', onPick, true);
    document.removeEventListener('keydown', onKey, true);
  }

  function onPick(e) {
    var target = e.target;
    if (!target || target.nodeType !== 1 || isOwn(target)) return;
    e.preventDefault();
    e.stopPropagation();
    stopPicking();
    composer(target);
  }

  function onKey(e) {
    if (e.key === 'Escape') { stopPicking(); closePanel(); }
  }

  // Escape the widget does not use itself goes to the host (see "Escape" above).
  function onWindowKey(e) {
    if (e.key !== 'Escape' || !hasParentFrame()) return;
    if (state.picking || document.getElementById(PREFIX + 'panel')) return;
    window.parent.postMessage({ source: 'voc-pin-widget', type: 'escape' }, window.location.origin);
  }

  // Idempotent: adding the same function again is a no-op while it is attached.
  function armWindowListeners() {
    window.addEventListener('message', onMessage);
    window.addEventListener('keydown', onWindowKey, true);
  }

  // document.open() replaces the document's children and erases its listeners.
  function rearmOnRewrite() {
    if (typeof window.MutationObserver !== 'function') return;
    new window.MutationObserver(armWindowListeners).observe(document, { childList: true });
  }

  function startPicking() {
    if (transport() === 'none') {
      notice('Open this prototype from the VoC app (Projects → Documents) to leave feedback.');
      return;
    }
    closePanel();
    state.picking = true;
    document.documentElement.style.cursor = 'crosshair';
    document.addEventListener('click', onPick, true);
    document.addEventListener('keydown', onKey, true);
    notice('Click the element you want to comment on. Press Esc to cancel.');
  }

  // ---- Review markers --------------------------------------------------------------------
  function clearMarkers() {
    for (var i = 0; i < state.markers.length; i += 1) {
      var m = state.markers[i];
      if (m.parentNode) m.parentNode.removeChild(m);
    }
    state.markers = [];
  }

  function markerPosition(pin) {
    var target = null;
    try { target = pin.selector ? document.querySelector(pin.selector) : null; } catch (e) { target = null; }
    if (target) {
      var r = target.getBoundingClientRect();
      return { left: r.left + window.scrollX, top: r.top + window.scrollY };
    }
    // Selector drift: fall back to the recorded position.
    var b = pin.bbox || {};
    return { left: (Number(b.x) || 0) / 100 * window.innerWidth, top: (Number(b.y) || 0) / 100 * window.innerHeight };
  }

  function showMarkers(pins) {
    clearMarkers();
    if (!pins || !pins.length) return;
    for (var i = 0; i < pins.length && i < 200; i += 1) {
      var pin = pins[i] || {};
      var pos = markerPosition(pin);
      var colour = pin.status === 'resolved' ? '#16a34a' : (pin.status === 'addressed' ? '#2563eb' : '#f59e0b');
      var marker = el('div', { id: PREFIX + 'marker-' + i, title: 'Pin ' + (pin.number || i + 1),
        style: BASE + 'position:absolute;z-index:2147483644;left:' + Math.max(pos.left - 10, 0) + 'px;top:' + Math.max(pos.top - 10, 0) + 'px;' +
          'width:22px;height:22px;border-radius:50%;background:' + colour + ';color:#fff;font-size:12px;font-weight:700;' +
          'display:flex;align-items:center;justify-content:center;pointer-events:none;box-shadow:0 1px 4px rgba(0,0,0,.4);' },
        String(pin.number || i + 1));
      document.body.appendChild(marker);
      state.markers.push(marker);
    }
  }

  function onHostMessage(data) {
    if (!data || data.source !== 'voc-pin-host') return;
    if (data.type === 'result' && state.pending[data.requestId]) {
      delete state.pending[data.requestId];
      notice(data.ok ? 'Thanks — your pin was saved.' : 'Your pin could not be saved. Please try again.');
    } else if ((data.type === 'card' || data.type === 'answer') && state.cardPending[data.requestId]) {
      var settle = state.cardPending[data.requestId];
      delete state.cardPending[data.requestId];
      settle({ ok: Boolean(data.ok), data: data.type === 'card' ? { card: data.card } : null });
    } else if (data.type === 'show') {
      showMarkers(data.pins);
    } else if (data.type === 'hide') {
      clearMarkers();
    }
  }

  // (7.627.00) The page's own height, told to the viewer, which shows the whole page at its designed length (the
  // viewer's page scrolls, never the frame). A height that grew exactly as much as the frame did is the page following
  // the frame (a 100vh section), not its design: it is not told, so the two never grow each other. At most
  // MAX_SIZE_REPORTS a page load.
  var MAX_SIZE_REPORTS = 50;
  var size = { sent: null, inner: null, reports: 0 };

  function pageHeight() {
    var root = document.documentElement;
    return Math.ceil(Math.max(root ? root.scrollHeight : 0, document.body ? document.body.scrollHeight : 0));
  }

  function reportSize() {
    if (size.reports >= MAX_SIZE_REPORTS) return;
    var height = pageHeight();
    var inner = window.innerHeight;
    if (!(height > 0) || height === size.sent) return;
    var followsFrame = size.sent !== null && inner !== size.inner &&
      Math.abs((height - size.sent) - (inner - size.inner)) <= 1;
    size.sent = height;
    size.inner = inner;
    if (followsFrame) return;
    size.reports += 1;
    window.parent.postMessage({ source: 'voc-pin-widget', type: 'size', height: height }, window.location.origin);
  }

  function watchSize() {
    size.inner = window.innerHeight;
    reportSize();
    window.addEventListener('load', reportSize);
    window.addEventListener('resize', reportSize);
    if (typeof window.ResizeObserver === 'function' && document.documentElement) {
      new window.ResizeObserver(reportSize).observe(document.documentElement);
    }
  }

  // A host that still posts on the window (same origin only).
  function onMessage(e) {
    if (e.origin !== window.location.origin || e.source !== window.parent) return;
    onHostMessage(e.data);
  }

  // The host's way back in. This document is sandboxed to an OPAQUE origin
  // (lib/utils/prototype-csp.ts), which no window postMessage targetOrigin but
  // '*' can reach, so the widget hands its host a private MessageChannel port
  // with the ready message — sent ONLY to the host's origin — and the host
  // answers on it. Returns the port to transfer, or [] without MessageChannel.
  function hostChannel() {
    if (typeof window.MessageChannel !== 'function') return [];
    var channel = new window.MessageChannel();
    channel.port1.onmessage = function (e) { onHostMessage(e.data); };
    state.hostPort = channel.port1;
    return [channel.port2];
  }

  // ---- The validation card (7.68.00) ---------------------------------------------------------------------
  var MAX_ANSWER_CHARS = 5000;
  var CARD_BUTTON = BASE + 'position:fixed;right:132px;bottom:16px;z-index:2147483646;padding:10px 16px;' +
    'border:1px solid #1f2937;border-radius:999px;background:#fff;color:#1f2937;cursor:pointer;' +
    'box-shadow:0 4px 12px rgba(0,0,0,.25);';
  var CHOICE = SECONDARY + 'min-width:36px;';
  var CHOSEN = PRIMARY + 'min-width:36px;';

  // A card or an answer through this widget's transport: {ok, data}. A host that predates the card never
  // answers, so its promise never settles and no card shows.
  function cardRequest(kind, body) {
    if (transport() === 'direct') return postDirect(body);
    return new Promise(function (resolve) {
      state.cardSeq += 1;
      var requestId = 'v' + state.cardSeq;
      state.cardPending[requestId] = resolve;
      window.parent.postMessage({ source: 'voc-pin-widget', type: kind, formId: state.formId, requestId: requestId,
        body: body }, window.location.origin);
    });
  }

  function isCard(card) {
    return Boolean(card) && typeof card === 'object' && typeof card.revision === 'number' &&
      Array.isArray(card.questions) && card.questions.length > 0;
  }

  // The response the server checks: what the tester answered, the revision the card showed, its language.
  function cardBody(card, answers) {
    var given = {};
    var count = 0;
    for (var id in answers) {
      if (Object.prototype.hasOwnProperty.call(answers, id)) { given[id] = answers[id]; count += 1; }
    }
    return count ? { answers: given, form_revision: card.revision, language: card.language } : null;
  }

  function label(card, key, fallback) {
    return card.labels && typeof card.labels[key] === 'string' && card.labels[key] ? card.labels[key] : fallback;
  }

  function choices(question) {
    if (question.options) {
      return question.options.map(function (o) { return { value: { code: o.code }, text: o.label, key: o.code }; });
    }
    var out = [];
    var range = question.range || [1, 5];
    for (var n = range[0]; n <= range[1]; n += 1) out.push({ value: n, text: String(n), key: String(n) });
    return out;
  }

  function choiceGroup(question, answers, labelId) {
    var group = el('div', { role: 'group', 'aria-labelledby': labelId, style: 'display:flex;flex-wrap:wrap;gap:4px;' });
    var buttons = [];
    choices(question).forEach(function (choice) {
      var button = el('button', { type: 'button', 'aria-pressed': 'false', style: CHOICE, 'data-choice': choice.key },
        choice.text);
      button.addEventListener('click', function () {
        var on = button.getAttribute('aria-pressed') !== 'true';
        buttons.forEach(function (other) { other.setAttribute('aria-pressed', 'false'); other.setAttribute('style', CHOICE); });
        if (on) {
          button.setAttribute('aria-pressed', 'true');
          button.setAttribute('style', CHOSEN);
          answers[question.id] = choice.value;
        } else {
          delete answers[question.id];
        }
      });
      buttons.push(button);
      group.appendChild(button);
    });
    return group;
  }

  function questionBlock(question, answers) {
    var labelId = PREFIX + 'q-' + question.id;
    var wrap = el('div', { style: 'margin:0 0 10px;' });
    wrap.appendChild(el('p', { id: labelId, style: 'margin:0 0 4px;font-weight:600;' }, question.headline));
    if (question.subheader) wrap.appendChild(el('p', { style: 'margin:0 0 4px;color:#4b5563;' }, question.subheader));
    if (question.type === 'open_text') {
      var area = el('textarea', { rows: '3', maxlength: String(MAX_ANSWER_CHARS), 'aria-labelledby': labelId,
        style: BASE + 'width:100%;padding:8px;border:1px solid #d1d5db;border-radius:8px;resize:vertical;' });
      area.addEventListener('input', function () {
        var text = area.value.trim();
        if (text) answers[question.id] = text; else delete answers[question.id];
      });
      wrap.appendChild(area);
      return wrap;
    }
    wrap.appendChild(choiceGroup(question, answers, labelId));
    if (question.lower_label || question.upper_label) {
      var ends = el('div', { style: 'display:flex;justify-content:space-between;color:#6b7280;font-size:12px;' });
      ends.appendChild(el('span', {}, question.lower_label || ''));
      ends.appendChild(el('span', {}, question.upper_label || ''));
      wrap.appendChild(ends);
    }
    return wrap;
  }

  function removeCardButton() {
    var button = document.getElementById(PREFIX + 'card-button');
    if (button) button.parentNode.removeChild(button);
  }

  function openCard() {
    var card = state.card;
    var answers = {};
    var children = [el('p', { style: 'margin:0 0 4px;font-weight:600;' }, card.title || 'Tell us how it went')];
    if (card.description) children.push(el('p', { style: 'margin:0 0 8px;color:#4b5563;' }, card.description));
    card.questions.forEach(function (question) { children.push(questionBlock(question, answers)); });
    var status = el('p', { id: PREFIX + 'card-status', role: 'status', style: 'margin:0 0 8px;color:#b91c1c;' });
    var row = el('div', { style: 'display:flex;gap:8px;justify-content:flex-end;' });
    var cancel = el('button', { type: 'button', style: SECONDARY }, label(card, 'cancel', 'Cancel'));
    var send = el('button', { type: 'button', style: PRIMARY }, label(card, 'send', 'Send'));
    cancel.addEventListener('click', closePanel);
    send.addEventListener('click', function () {
      var body = cardBody(card, answers);
      if (!body) { status.textContent = label(card, 'empty', 'Answer at least one question.'); return; }
      send.disabled = true;
      status.textContent = '';
      cardRequest('answer', body).then(function (result) {
        if (result.ok) {
          state.cardDone = true;
          removeCardButton();
          notice(card.thanks || 'Thank you!');
          return;
        }
        send.disabled = false;
        status.textContent = label(card, 'failed', 'Your answers could not be sent. Please try again.');
      });
    });
    row.appendChild(cancel);
    row.appendChild(send);
    children.push(status, row);
    var panel = showPanel(children);
    panel.setAttribute('aria-label', card.title || 'Tell us how it went');
    panel.style.maxHeight = 'calc(100vh - 96px)';
    panel.style.overflowY = 'auto';
  }

  function mountCardButton() {
    if (state.cardDone || document.getElementById(PREFIX + 'card-button')) return;
    var button = el('button', { id: PREFIX + 'card-button', type: 'button', style: CARD_BUTTON },
      state.card.title || 'Tell us how it went');
    button.addEventListener('click', openCard);
    document.body.appendChild(button);
  }

  // Ask once a page load: an empty response asks for the card (the server never takes it as an answer).
  function askCard() {
    if (state.cardAsked || transport() === 'none') return;
    state.cardAsked = true;
    cardRequest('card', { answers: {} }).then(function (result) {
      var card = result.ok && result.data ? result.data.card : null;
      if (!isCard(card)) return;
      state.card = card;
      mountCardButton();
    });
  }

  // Only THIS form's public submit route, over https (http only for a local mock).
  function validSubmitUrl(value, formId) {
    var url = String(value || '');
    var origin = /^(?:https:\/\/[A-Za-z0-9.-]+|http:\/\/(?:localhost|127\.0\.0\.1)(?::\d+)?)\//.exec(url);
    var suffix = '/feedback-forms/' + formId + '/submit';
    return origin && url.slice(-suffix.length) === suffix && url.indexOf('?') === -1 && url.indexOf('#') === -1 ? url : '';
  }

  function init(options) {
    var formId = options && options.formId;
    if (!/^pf_[0-9a-f]{16}$/.test(String(formId || '')) || state.formId) return;
    state.formId = formId;
    state.submitUrl = validSubmitUrl(options.submitUrl, formId);
    installConsoleCapture(window);
    armWindowListeners();
    rearmOnRewrite();
    var mount = function () {
      if (document.getElementById(PREFIX + 'button')) return;
      var button = el('button', { id: PREFIX + 'button', type: 'button', 'aria-label': 'Leave feedback on this prototype', style: BUTTON }, 'Feedback');
      button.addEventListener('click', startPicking);
      document.body.appendChild(button);
      if (hasParentFrame()) {
        var review = /(?:^|[?&#])review=1(?:&|$)/.test(window.location.search + '&' + window.location.hash);
        window.parent.postMessage({ source: 'voc-pin-widget', type: 'ready', formId: formId, review: review },
          window.location.origin, hostChannel());
        watchSize();
      }
      askCard();
    };
    if (document.body) mount();
    else document.addEventListener('DOMContentLoaded', mount);
  }

  window.VoCPinWidget = Object.freeze({
    init: init,
    redact: redact,
    clip: clip,
    buildSelector: buildSelector,
    buildPayload: buildPayload,
    currentRoute: currentRoute,
    record: record,
    transport: transport,
    send: send,
    // The host may rely on the escape message (5.35); an older widget never sends it.
    forwardsEscape: true,
    // The validation card (7.68.00): this widget draws it (the projects API reads this line in a version's HTML), the
    // body an answer sends, and the card this page load was given.
    validationCard: true,
    cardBody: cardBody,
    card: function () { return state.card; },
    consoleEntries: function () { return consoleLog.slice(); }
  });
})();

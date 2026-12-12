// LibreTexts (MindTouch) page helpers for Claude in Chrome.
// Paste this whole file into javascript_tool once, in a tab on the library
// (e.g. https://phys.libretexts.org) where the person is signed in. Anonymous
// API calls get 403. Everything is defined on window.lt and returns plain data.
//
//   await lt.info(pathOrUrlOrId)          -> {id, path, title, edited, subpages}
//   await lt.read(id)                     -> source HTML of the page (editor form)
//   await lt.source(pathOrUrlOrId)        -> {id, path, body, via}: follows
//        contentreuse widgets and bare wiki.page("...") to the page that
//        really holds the text (Homework_Exercises/... for exercise pages)
//   await lt.edit(id, [[old, new, count]], comment, {dry})
//        re-reads the page, requires each old text to occur exactly `count`
//        times (default 1), refuses to add "{{", saves with abort=modified,
//        reads back and compares. Returns {id, rev, readBack} or {fail}.
//   await lt.summary(id) / lt.setSummary(id, text)   page summary property
//        (chapter landing pages show these, so math in them shows there too)
//   await lt.subpages(id)                 -> [{id, title, path}]
//   await lt.renderCheck(url)             -> {errs, residue} from the live,
//        signed-in rendering in a hidden iframe (MathJax errors and raw TeX)
//   (speech: the live page does not expose its speech engine; use
//    scripts/audit.mjs --tex locally, it matches the site's ClearSpeak)
//
// Notes learned the hard way:
//  * The editor source stores some characters as entities (&quot; &nbsp; &#39;).
//    lt.edit matches against the source with only "safe" entities decoded,
//    so write old text with &quot; where the source has it.
//  * Never write "{{" except a real template call ({{template.X()}}): MindTouch
//    runs it as DekiScript and the page shows "ParseError: EOF expected".
//  * Anonymous readers may get a cached old page for a while after a save;
//    signed-in readers and Conductor PDF builds see the new version.
(() => {
  const J = '?dream.out.format=json';
  const get = async (u) => {
    const r = await fetch(u, {credentials: 'include'});
    if (!r.ok) throw new Error(`${r.status} ${u}`);
    return r.json();
  };
  const ta = document.createElement('textarea');
  const KEEP = new Set(['amp', 'lt', 'gt', 'quot', 'nbsp', '#39', 'apos', '#160', '#38', '#60', '#62']);
  const dec = (s) => s.replace(/&([a-zA-Z][a-zA-Z0-9]*|#\d+|#x[0-9a-fA-F]+);/g,
    (m, n) => KEEP.has(n) ? m : (ta.innerHTML = m, ta.value));
  const cnt = (s, x) => x ? s.split(x).length - 1 : 0;
  const z = (n) => String(n).padStart(2, '0');
  const ref = (p) => {
    if (/^\d+$/.test(String(p))) return `/@api/deki/pages/${p}`;
    let path = String(p);
    if (/^https?:/.test(path)) path = decodeURIComponent(new URL(path).pathname.slice(1));
    return `/@api/deki/pages/=${encodeURIComponent(encodeURIComponent(path.replace(/^\//, '')))}`;
  };
  const lt = {};
  lt.info = async (p) => {
    const i = await get(ref(p) + J);
    return {id: i['@id'], path: i.path?.['#text'] ?? i.path, title: i.title, edited: i['date.edited'],
      revision: i['@revision']};
  };
  lt.read = async (id) => (await get(`/@api/deki/pages/${id}/contents${J}&mode=edit&format=html`)).body;
  lt.source = async (p) => {
    let info = await lt.info(p), body = await lt.read(info.id), via = null;
    const m = body.match(/mt-contentreuse-widget"[^>]*data-page="([^"]+)"/) ||
      body.match(/wiki\.page\((?:&quot;|")([^"&]+)(?:&quot;|")/);
    if (m && body.replace(/<[^>]+>/g, '').trim().length < 400) {
      via = info.path;
      info = await lt.info(decodeURIComponent(m[1]));
      body = await lt.read(info.id);
    }
    return {id: info.id, path: info.path, title: info.title, body, via};
  };
  lt.subpages = async (id) => {
    const s = await get(`/@api/deki/pages/${id}/subpages${J}&limit=all`);
    let a = s['page.subpage'] || [];
    a = Array.isArray(a) ? a : [a];
    return a.map((x) => ({id: x['@id'], title: x.title, path: x.path?.['#text'] ?? x.path, url: x['uri.ui']}));
  };
  lt.edit = async (id, edits, comment, opts = {}) => {
    const info = await get(`/@api/deki/pages/${id}${J}`);
    const orig = dec(await lt.read(id));
    let body = orig;
    const counts = [];
    for (const [o, n, want = 1] of edits) {
      const c = cnt(body, o);
      counts.push(c);
      if (c !== want) return {id, fail: 'count', counts, which: o.slice(0, 80)};
      body = body.split(o).join(n);
    }
    if (cnt(body, '{{') > cnt(orig, '{{') && !edits.some(([, n]) => /\{\{\s*template\./.test(n)))
      return {id, fail: 'would add {{ (DekiScript)'};
    if (opts.dry) return {id, ok: 'dry', counts};
    const d = new Date(info['date.edited']);
    const et = `${d.getUTCFullYear()}${z(d.getUTCMonth() + 1)}${z(d.getUTCDate())}${z(d.getUTCHours())}${z(d.getUTCMinutes())}${z(d.getUTCSeconds())}`;
    const r = await fetch(`/@api/deki/pages/${id}/contents?edittime=${et}&abort=modified&comment=${encodeURIComponent(comment)}${J.replace('?', '&')}`,
      {method: 'POST', credentials: 'include', headers: {'Content-Type': 'text/plain; charset=utf-8'}, body});
    if (!r.ok) return {id, fail: 'save', status: r.status, text: (await r.text()).slice(0, 300)};
    const after = await get(`/@api/deki/pages/${id}${J}`);
    const back = dec(await lt.read(id));
    return {id, status: r.status, rev: `${info['@revision']} -> ${after['@revision']}`, readBack: back === body};
  };
  // Page summary: read via the property list (GET on the property itself returns
  // raw text, not JSON); write with PUT on the property and its current ETag.
  lt.summary = async (id) => {
    const j = await get(`/@api/deki/pages/${id}/properties${J}&names=mindtouch.page%23overview`);
    let p = j.property;
    p = Array.isArray(p) ? p[0] : p;
    return p ? {text: p.contents?.['#text'] ?? '', etag: p['@etag']} : null;
  };
  lt.setSummary = async (id, text) => {
    const cur = await lt.summary(id);
    const r = await fetch(`/@api/deki/pages/${id}/properties/${encodeURIComponent('mindtouch.page#overview')}`, {
      method: 'PUT', credentials: 'include',
      headers: {'Content-Type': 'text/plain; charset=utf-8', ...(cur?.etag ? {ETag: cur.etag} : {})}, body: text});
    if (!r.ok) return {id, fail: 'save', status: r.status, text: (await r.text()).slice(0, 200)};
    return {id, status: r.status, readBack: (await lt.summary(id))?.text === text};
  };
  lt.renderCheck = (url, wait = 15000) => new Promise((resolve) => {
    const f = document.createElement('iframe');
    f.style.cssText = 'position:absolute;width:1200px;height:800px;left:-5000px';
    f.src = url + (url.includes('?') ? '&' : '?') + 'nocache=' + Date.now();
    document.body.appendChild(f);
    const done = () => {
      const d = f.contentDocument;
      const root = d.querySelector('#pageText, .mt-content-container') || d.body;
      const errs = [...root.querySelectorAll('mjx-merror, [data-mjx-error], .mjx-merror')].map((e) =>
        (e.getAttribute('data-mjx-error') || e.textContent).slice(0, 120));
      const clone = root.cloneNode(true);
      clone.querySelectorAll('mjx-container, script, style, pre, code').forEach((e) => e.remove());
      const text = clone.textContent;
      const residue = [...text.matchAll(/.{0,40}(?:\\[()[\]]|\$\$|\\[a-zA-Z]{2,}|[\^_]\{|ParseError|size \d+\s*\{).{0,40}/g)].map((m) => m[0].trim());
      f.remove();
      resolve({url, errs, residue, containers: root.querySelectorAll('mjx-container').length});
    };
    f.onload = () => setTimeout(done, wait);
  });
  lt.dec = dec;
  window.lt = lt;
  return Object.keys(lt);
})();

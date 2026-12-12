#!/usr/bin/env node
/**
 * LibreTexts math render audit.
 *
 * Runs the same engine the live pages use (MathJax 4, tex-mml config) over
 * cached page HTML and reports math that will NOT display:
 *
 *   - tex_error        TeX MathJax found but cannot parse (shows a red error box)
 *   - undefined_macro  TeX that uses a command MathJax does not know (shows red text)
 *   - mathml_error     <math> markup MathJax cannot parse
 *   - unrendered_tex   TeX left in the page as plain text because a delimiter is
 *                      missing/broken or the math is split across HTML tags
 *
 * It only checks whether math displays, not whether it is correct.
 *
 * Usage:
 *   node audit.mjs page.html [more.html ...]        one JSON line per file
 *   node audit.mjs --speech page.html               also gives each equation's spoken text
 *   node audit.mjs --tex '\\(2850°\\textrm{C}\\)'   check and speak TeX given inline
 *   (no file args) stdin JSON lines {"url": "...", "path": "/abs/page.html[.gz]"}
 * Speech uses Speech Rule Engine ClearSpeak, as the LibreTexts reader does.
 * A file may be a whole page or just the edited body; the content root is
 * #pageText / .mt-content-container when present, else <body>.
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
import zlib from 'node:zlib';
import readline from 'node:readline';

const NM = process.env.LT_MATH_NODE_MODULES
  || path.join(os.homedir(), '.cache', 'libretexts-math-cleanup', 'node_modules');
if (!fs.existsSync(path.join(NM, '@mathjax', 'src'))) {
  console.error(`MathJax not found in ${NM}. Run scripts/setup.sh first.`);
  process.exit(2);
}
const M = path.join(NM, '@mathjax', 'src', 'mjs') + '/';
const {mathjax} = await import(M + 'mathjax.js');
const {TeX} = await import(M + 'input/tex.js');
const {MathML} = await import(M + 'input/mathml.js');
const {liteAdaptor} = await import(M + 'adaptors/liteAdaptor.js');
const {RegisterHTMLHandler} = await import(M + 'handlers/html.js');
const {STATE} = await import(M + 'core/MathItem.js');
const {SerializedMmlVisitor} = await import(M + 'core/MmlTree/SerializedMmlVisitor.js');
mathjax.asyncLoad = (name) => import(name.startsWith('/') ? name : path.join(NM, name) + (name.endsWith('.js') ? '' : '.js'));

// Packages: MathJax 4 tex-mml-svg defaults (base, ams, newcommand, textmacros,
// configmacros, autoload targets) plus the LibreTexts config additions
// (mhchem, color, cancel, tagformat). `noundefined` is deliberately left out
// so unknown commands surface as errors we can report.
const PACKAGES = [
  'base', 'ams', 'newcommand', 'textmacros', 'configmacros',
  'action', 'amscd', 'bbox', 'boldsymbol', 'braket', 'cancel',
  'cases', 'centernot', 'color', 'colortbl', 'empheq', 'enclose', 'extpfeil',
  'gensymb', 'html', 'mathtools', 'mhchem', 'textcomp', 'unicode', 'upgreek',
  'verb', 'tagformat',
];
const PACKAGE_MODULES = {
  base: 'base/BaseConfiguration.js', ams: 'ams/AmsConfiguration.js',
  newcommand: 'newcommand/NewcommandConfiguration.js',
  textmacros: 'textmacros/TextMacrosConfiguration.js',
  configmacros: 'configmacros/ConfigMacrosConfiguration.js',
  action: 'action/ActionConfiguration.js', amscd: 'amscd/AmsCdConfiguration.js',
  bbox: 'bbox/BboxConfiguration.js', boldsymbol: 'boldsymbol/BoldsymbolConfiguration.js',
  braket: 'braket/BraketConfiguration.js', bussproofs: 'bussproofs/BussproofsConfiguration.js',
  cancel: 'cancel/CancelConfiguration.js', cases: 'cases/CasesConfiguration.js',
  centernot: 'centernot/CenternotConfiguration.js', color: 'color/ColorConfiguration.js',
  colortbl: 'colortbl/ColortblConfiguration.js', empheq: 'empheq/EmpheqConfiguration.js',
  enclose: 'enclose/EncloseConfiguration.js', extpfeil: 'extpfeil/ExtpfeilConfiguration.js',
  gensymb: 'gensymb/GensymbConfiguration.js', html: 'html/HtmlConfiguration.js',
  mathtools: 'mathtools/MathtoolsConfiguration.js', mhchem: 'mhchem/MhchemConfiguration.js',
  textcomp: 'textcomp/TextcompConfiguration.js', unicode: 'unicode/UnicodeConfiguration.js',
  upgreek: 'upgreek/UpgreekConfiguration.js', verb: 'verb/VerbConfiguration.js',
  tagformat: 'tagformat/TagFormatConfiguration.js',
};
for (const name of PACKAGES) {
  await import(M + `input/tex/${PACKAGE_MODULES[name]}`);
}

// Macros defined in the LibreTexts MathJax config (front-matter numbering helpers).
const MACROS = {
  eatSpaces: ['#1', 2, ['', ' ', '\\endSpaces']],
  PageIndex: ['{#1}', 1],
  test: ['{#1}', 1],
  mhchemrightleftharpoons: '{\\unicode{x21CC}\\,}',
  xrightleftharpoons: ['\\mhchemxrightleftharpoons[#1]{#2}', 2, ''],
  // \require{...} would load extensions at runtime; treat as a no-op here.
  require: ['', 1],
};

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);

const SKIP_TAGS = new Set(['script', 'noscript', 'style', 'textarea', 'pre', 'code',
  'math', 'select', 'option', 'mjx-container']);
const BLOCK_TAGS = new Set(['p', 'li', 'td', 'th', 'dd', 'dt', 'div', 'h1', 'h2', 'h3',
  'h4', 'h5', 'h6', 'blockquote', 'figcaption', 'caption', 'section', 'body']);

// Text patterns that only make sense as TeX source.
const RESIDUE = [
  {kind: 'delimiter', re: /\\[()[\]]|\$\$/},
  {kind: 'command', re: /\\(?:[a-zA-Z]{2,}|[,;!:])(?![a-zA-Z])/},
  {kind: 'script', re: /[\^_]\{[^}]*\}/},
];

function readHtml(path) {
  const buf = fs.readFileSync(path);
  return path.endsWith('.gz') ? zlib.gunzipSync(buf).toString('utf8') : buf.toString('utf8');
}

function findContentRoot(doc) {
  const body = adaptor.body(doc.document);
  // MindTouch article body; fall back to <body>.
  const want = (n) => {
    const id = adaptor.getAttribute(n, 'id') || '';
    const cls = adaptor.getAttribute(n, 'class') || '';
    return id === 'pageText' || /\bmt-content-container\b/.test(cls);
  };
  const stack = [body];
  while (stack.length) {
    const n = stack.pop();
    if (adaptor.kind(n) === '#text' || adaptor.kind(n) === '#comment') continue;
    if (want(n)) return n;
    const kids = adaptor.childNodes(n) || [];
    for (let i = kids.length - 1; i >= 0; i--) stack.push(kids[i]);
  }
  return body;
}

function textOf(node) {
  return adaptor.textContent(node).replace(/\s+/g, ' ').trim();
}

function collectErrors(item) {
  const errors = [];
  if (!item.root) return errors;
  item.root.walkTree((node) => {
    if (node.isKind && node.isKind('merror')) {
      const msg = node.attributes.get('data-mjx-error') || textOf2(node);
      errors.push(String(msg));
    }
  });
  return errors;
}

function textOf2(node) {
  let s = '';
  node.walkTree((n) => { if (n.isToken) s += n.getText(); });
  return s;
}

function classify(item, message) {
  if (item.inputJax.name === 'MathML') return 'mathml_error';
  if (/^Undefined control sequence|^Unknown environment/i.test(message)) return 'undefined_macro';
  return 'tex_error';
}

function nearestBlock(node) {
  let n = adaptor.parent(node);
  while (n && !BLOCK_TAGS.has(adaptor.kind(n))) n = adaptor.parent(n);
  return n;
}

/** Walk text that MathJax did not turn into math and flag TeX residue. */
function findResidue(root) {
  const hits = new Map(); // block node -> {snippet, patterns}
  const walk = (node, ignore) => {
    for (const child of adaptor.childNodes(node) || []) {
      const kind = adaptor.kind(child);
      if (kind === '#text') {
        if (ignore) continue;
        const text = adaptor.value(child);
        const kinds = RESIDUE.filter((r) => r.re.test(text)).map((r) => r.kind);
        if (!kinds.length) continue;
        const block = nearestBlock(child) || child;
        const entry = hits.get(block) || {patterns: new Set(), fragments: []};
        kinds.forEach((k) => entry.patterns.add(k));
        entry.fragments.push(text.trim());
        hits.set(block, entry);
      } else if (kind !== '#comment') {
        if (SKIP_TAGS.has(kind)) continue;
        const cls = adaptor.getAttribute(child, 'class') || '';
        const process = /\btex2jax_process\b/.test(cls);
        walk(child, (ignore || /\btex2jax_ignore\b/.test(cls)) && !process);
      }
    }
  };
  walk(root, false);
  const out = [];
  for (const [block, entry] of hits) {
    const context = adaptor.textContent(block).replace(/\s+/g, ' ').trim();
    const frag = entry.fragments.join(' … ').replace(/\s+/g, ' ');
    out.push({
      kind: 'unrendered_tex',
      patterns: [...entry.patterns],
      tex: frag.slice(0, 300),
      context: context.slice(0, 400),
      element_class: adaptor.getAttribute(block, 'class') || '',
    });
  }
  return out;
}

function auditPage(html) {
  const tex = new TeX({
    packages: PACKAGES,
    macros: MACROS,
    tags: 'all',
    // Keep going after an error; errors are read back from the merror nodes.
    formatError: (jax, err) => jax.formatError(err),
  });
  const mml = new MathML();
  const doc = mathjax.document(html, {
    InputJax: [tex, mml],
    ignoreHtmlClass: 'tex2jax_ignore',
    processHtmlClass: 'tex2jax_process',
  });
  const root = findContentRoot(doc);
  doc.findMath({elements: [root]});
  doc.compile();

  const findings = [];
  let texCount = 0;
  let mmlCount = 0;
  const speech = [];
  for (const item of doc.math) {
    if (item.inputJax.name === 'MathML') mmlCount++; else texCount++;
    if ((SPEECH || globalThis.__forceSpeech) && item.root) speech.push({tex: String(item.math).slice(0, 300), speech: speak(item.root)});
    for (const message of collectErrors(item)) {
      findings.push({
        kind: classify(item, message),
        message,
        tex: item.inputJax.name === 'MathML'
          ? adaptor.outerHTML(item.start.node).slice(0, 300)
          : String(item.math).slice(0, 300),
        display: !!item.display,
      });
    }
  }
  // Swap each found math item for an empty placeholder so only text MathJax
  // left alone remains, then scan that text for TeX residue.
  for (const item of doc.math.reversed()) {
    item.typesetRoot = adaptor.node('mjx-container', {});
    item.state(STATE.TYPESET);
    item.updateDocument(doc);
  }
  findings.push(...findResidue(root));
  return {tex_count: texCount, mathml_count: mmlCount, findings, ...((SPEECH || globalThis.__forceSpeech) ? {speech} : {})};
}

const args = process.argv.slice(2);
const SPEECH = args.includes('--speech');
let SRE = null;
const vis = new SerializedMmlVisitor();
if (SPEECH || args.includes('--tex')) {
  SRE = createRequire(import.meta.url)(path.join(NM, 'speech-rule-engine', 'index.js'));
  await SRE.setupEngine({domain: 'clearspeak', modality: 'speech', locale: 'en', style: 'default'});
  await SRE.engineReady();
}
function speak(root) {
  try { return SRE.toSpeech(vis.visitTree(root)); } catch (e) { return 'SPEECH ERROR ' + String(e.message || e).slice(0, 80); }
}
const files = args.filter((x) => !x.startsWith('--'));
if (args.includes('--tex')) {
  const html = `<html><body>${files.map((t) => `<p>${t.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</p>`).join('')}</body></html>`;
  const r = (SPEECH_ON(), auditPage(html));
  process.stdout.write(JSON.stringify({ok: true, ...r}, null, 1) + '\n');
  process.exit(0);
}
function SPEECH_ON() { globalThis.__forceSpeech = true; }
if (files.length) {
  for (const f of files) {
    try {
      process.stdout.write(JSON.stringify({url: f, ok: true, ...auditPage(readHtml(f))}) + '\n');
    } catch (err) {
      process.stdout.write(JSON.stringify({url: f, ok: false, error: String(err?.stack || err)}) + '\n');
    }
  }
  process.exit(0);
}
const rl = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
for await (const line of rl) {
  if (!line.trim()) continue;
  let job;
  try {
    job = JSON.parse(line);
    const result = auditPage(readHtml(job.path));
    process.stdout.write(JSON.stringify({url: job.url, ok: true, ...result}) + '\n');
  } catch (err) {
    process.stdout.write(JSON.stringify({url: job?.url, ok: false, error: String(err?.stack || err)}) + '\n');
  }
}

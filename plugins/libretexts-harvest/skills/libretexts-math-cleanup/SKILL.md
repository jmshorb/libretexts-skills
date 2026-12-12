---
name: "libretexts-math-cleanup"
description: "Clean up LaTeX/MathJax on LibreTexts pages: find math that does not render or reads badly aloud, fix it in context with the accessible house conventions (units, degrees, temperatures), save safely through the MindTouch API, and verify on the live page and in a Conductor PDF. Used by libretexts-harvest-page for every page with math, and on its own for existing books."
---

# Cleaning up math on LibreTexts pages

Use this skill to **make every equation on a LibreTexts page render and read correctly aloud**. It works on a page being harvested (called from `libretexts-harvest-page`) and on existing live books (a chapter, a book, several books). It came from cleaning up College Physics 1e and University Physics 1–3 (OpenStax) in December 2026, so each rule below comes from a real failure.

**Accessibility comes first.** A screen reader speaks the MathJax, so the goal is math that is *spoken* right, not only math that looks right. `2850^{\circ}C` looks fine but is read "2850 to the circ power C"; `{2850°\textrm{C}}` is read "2850 degrees cap C".

## Scripts (in `scripts/`, run with `python3` / `node`)

| Script | What it does |
|---|---|
| `setup.sh` | One-time: installs MathJax 4.1.3 + Speech Rule Engine (the versions LibreTexts serves) in `~/.cache/libretexts-math-cleanup`. |
| `audit.mjs page.html` | Runs the site's MathJax config over HTML. Reports `tex_error`, `undefined_macro`, `mathml_error`, and `unrendered_tex` (raw TeX left as text). `--speech` adds the spoken form of every equation; `--tex '\(…\)'` checks and speaks one snippet. |
| `scan.py page.html` | Static scan of the **source** for damage that still renders: pasted MathJax spans, `size 12{…}` annotations, bare decimals (`.67`), lost variables (`the vs. graph`), new `{{`, `^{\circ}` degrees, `50.0x10^9`, TeX outside delimiters, unbalanced delimiters. |
| `repair.py page.html -o fixed.html --report r.json` | Rule-based delimiter/markup repair, block by block, each proved by re-running MathJax. Verdicts `auto` / `review` / `stuck`. Only `auto` is written unless `--include-review`. |
| `conventions.py page.html -o fixed.html` | Rewrites degrees and temperatures inside math to the house forms. `--test` runs its self-test. Never adds `{{`. |
| `mindtouch.js` | Paste into Claude in Chrome (`javascript_tool`) on the library. Defines `window.lt`: `info`, `read`, `source` (follows reuse), `edit` (safe save + read-back), `summary`/`setSummary`, `subpages`, `renderCheck`. (Speech is checked locally with `audit.mjs --tex`; the live page does not expose its speech engine.) |

Run `scripts/setup.sh` once before `audit.mjs` or `repair.py`.

## House conventions (write math this way)

- **Delimiters:** inline `\( … \)`, display `\[ … \]`. Not `$…$`; convert `$$…$$` to `\[ … \]` when editing a block anyway.
- **A number and its unit go in one math pair**, the unit upright with a thin space: `\(24.0\mathrm{\,m/s}\)`, `\(1.67\mathrm{\,m/s^2}\)`, `\(50.0 \times 10^{9}\mathrm{\,W}\)`. Never `50.0x10^9 W` or `\(24.0\) m/s`.
- **The whole expression in one pair**: `\(a = g = 9.80\mathrm{\,m/s^2}\)`, not three fragments.
- **Angles:** `{30°}`, `\cos({-90°})` (the brace keeps the sign with the number). Not `30^{\circ}` / `30^o`.
- **Temperatures:** `{2850°\textrm{C}}`, `{20°\textrm{C}}`; a bare unit `J/kg \cdot {°\textrm{C}}`; reading-off forms `T(°\textrm{C})`.
- **Words inside math:** `\textrm{ or }`, `\textrm{ and }` with the spaces inside.
- **Chemistry and nuclear notation:** `\mathrm{He}`, prescripts as `{}^{4}_{2}\mathrm{He}`, `{}^{A-4}_{Z-2}Y`; antineutrino `\bar{\nu}_e`.
- **Never write `{{` in page source.** MindTouch reads it as DekiScript and the whole page shows "ParseError: EOF expected". `{{2850°\textrm{C}}}` must be `{2850°\textrm{C}}`; `\frac{T}{{273°\textrm{C}}}` must be `\frac{T}{273°\textrm{C}}`. The only legitimate `{{` is a real template call such as `{{template.ContribOpenStaxCollege()}}`.
- Function names escaped (`\sin`, `\ln`), `\displaystyle` for inline sums/integrals/limits, `\, dx` before differentials, `\(\PageIndex{n}\)` numbering (see the harvest-page skill).

## Workflow

### 1. Get the source of each page
- **Harvesting:** the page HTML you are about to place is the source; save it to a file.
- **Live pages:** in the person's signed-in Chrome, paste `mindtouch.js` once, then `await lt.source(url)`. It returns the page that really holds the text:
  - Exercise and answer pages often only contain `mt-contentreuse-widget data-page="…"` or a bare `wiki.page("…")` script; the text lives on a `Homework_Exercises/…` page. **Edit that source page**, and check every page that reuses it.
  - Chapter landing pages list subpage **summaries** (the `mindtouch.page#overview` property). Math broken there is fixed with `lt.setSummary`, not in a page body.
- For a whole book, walk `lt.subpages(id)` recursively, or start from the crawler's math report (`reports/<lib>/…_math.json`, which lists pages with findings).
- Save each body to a local file (`<id>.html`) so the scripts can read it. Keep JavaScript calls under ~40 s: run long loops detached (`window.__job = (async()=>{…})()`) and poll a window variable.

### 2. Find the problems
Run both checks; they catch different things.
```bash
node scripts/audit.mjs 1486.html          # does it render?
python3 scripts/scan.py 1486.html         # quiet damage and conventions
```
For a book, put the files in one folder and pass them all; summarize counts by kind.

### 3. Fix, in this order
1. **Mechanical delimiter repairs:** `repair.py`. Accept `auto` results. Read every `review` result in context before accepting it; `stuck` blocks go to step 4.
2. **Conventions:** `conventions.py` for degrees/temperatures. Units and whole-expression grouping are done by hand in context (they need judgment about where the quantity ends).
3. **`size 12{…} {}` annotations** (old OpenStax equation editor): read each one. When the same value appears just before it (almost always, e.g. `\(15.0 m/s\) size 12{"15" "." 0`"m/s"} {}`), delete the annotation. If it holds the only copy of a value, rebuild the value as math from it first.
4. **Context repairs — read, don't apply rules.** Pasted MathJax output (`<span class="mtext">`, `msup`, `mn`…) and anything `stuck`: reconstruct the intended text from the page itself:
   - recompute from the page's own equations (the 2.7 table came back from `y = 13.0t − 4.90t²`, `v = 13.0 − 9.80t`);
   - use the worked solution, the figure caption, the glossary, neighbouring sentences, units that must come out right;
   - check the physics: `r = \omega/2` that should be `r = w/2`, `A = w` that should be `A = lw`;
   - when a value cannot be confirmed from the page, write **"needs the OpenStax original"** (or the source book) and ask — never invent it.
5. Plain-text math outside delimiters (`50.0x10^9 W`, `x10^{-3}`): wrap as math with the conventions.

Keep the author's words. These are math repairs, not rewrites; typos found along the way ("velovity") are fixed only when they sit inside the damaged text, and listed in the report.

### 4. Show the person before changing live pages
Live edits need the person's approval. Show the proposed changes grouped by confidence (auto / review / context), with page links, before saving. A review page (artifact) with accept/reject per item and a JSON export works well for more than ~20 items; apply exactly the decisions it exports. For a harvest, the fixes go into the page being built and are listed in the harvest report.

### 5. Save safely (live pages)
Use `lt.edit(id, [[old, new, count]], comment)`:
- each `old` must be unique within one block, never span `</p>\n<p>` boundaries, and match the source exactly — the source keeps `&quot;`, `&nbsp;` and `&#39;` as entities;
- it re-reads the page, saves with `edittime` + `abort=modified` (so a concurrent edit is never overwritten), refuses any new `{{`, and reads back; anything but `readBack: true` is a failure to report;
- edit comment: what changed, e.g. `Math: temperatures as {N°\textrm{C}} for screen readers`.
Log every save (page id, revision before → after, edits) to a JSON file in the working folder.

### 6. Verify
1. **Live render, signed in:** `await lt.renderCheck(url)` for every changed page *and every page that reuses a changed source*: `errs` and `residue` must be empty. Search the rendered text for `ParseError` after any edit near braces.
2. **Speech:** `node scripts/audit.mjs --tex '\(…\)'` on a sample of rewritten expressions; it should read naturally ("2850 degrees cap C", "50.0 times 10 to the ninth power watts").
3. **PDF (whole books):** in Conductor, open the book's project → **View Export Options** → **Recompile Exports** (≈5–10 min per book; several run in sequence). Download the Full PDF (`https://storage.downloads.libretexts.org/pdf/<lib>-<bookID>/Full.pdf?v=<timestamp>`; the Conductor button opens it inline), `pdftotext -layout`, and grep for `\\[A-Za-z]{2,}`, `\\(`, `\^\{`, `_\{`, `$$`, `{{`, `ParseError`, `size 12`. Compare with the PDF from before the cleanup: no new lines, and old ones gone. A PDF text scan cannot see math that renders but is wrong (lost digits) — say so in the report.
4. Anonymous visitors can see a cached old page for a while after saving; that is not a failed edit.

### 7. Report
- Pages changed (with links) and what changed, grouped: rule-based (count only) vs context fixes (each listed — these deserve a human look).
- Values marked "needs the original", blocks still `stuck`, and anything only a person can decide.
- Verification results (render, speech sample, PDF before/after counts) and what they could not cover.

## Known traps
- **Doubled braces from a rule** (`{{100°}\textrm{C}}`) broke 26 pages at once with DekiScript errors. Every script here refuses to add `{{`; keep that check in any new rule.
- **Context windows across blocks:** an edit string that crosses `</p>\n<p` fails to match after the editor re-serialises the page. Keep edits inside one block.
- **Pasted MathJax spans drop text silently.** Seen: `.67` for 1.67, a missing minus on every negative table value, *g* and *x*/*t* missing from sentences, a lost first sentence of a figure caption. When you find one cluster on a page, read the whole page.
- **Exercise pages that look empty** are reuse wrappers; `lt.source` follows both `mt-contentreuse-widget` and bare `wiki.page()`.
- **Attribution templates**: a fix near `{{template.…()}}` must keep both closing braces; check the attribution box still renders.
- Don't auto-delete `size 12{…}` blindly: confirm the value is duplicated first.

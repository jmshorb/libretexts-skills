---
name: "libretexts-harvest-page"
description: "Harvest one page from a website or document into a LibreTexts page using the Construction Guide 3e templates (boxes, figures, Video Block, tables, MathJax, numbering) and end with a harvest report."
---

# Harvesting a page into LibreTexts

Use this skill to **harvest a single page**: take content from a web page (HTML), a .docx (a Google Doc exported as .docx counts) or a Markdown file and rebuild it as one LibreTexts (NICE CXone / MindTouch) page in LibreTexts style. The rules come from the *LibreTexts Construction Guide 3e*, chapters 9–12 (Basic Editing, Advanced Editing, Page Settings, and Styles, Standards and Typesetting): https://socialsci.libretexts.org/Bookshelves/Open_Education/LibreTexts_Construction_Guide_3e. They were checked against the live editor in November 2026.

**PDF and EPUB sources are not supported yet.** If that's all the person has, say so and ask for an HTML, .docx or Markdown version before building anything.

**Core rule: edit as little as possible.** Harvesting keeps the author's work as written. Copy the text, headings, link text, quotes and examples word for word, with the author's capitalization and punctuation. Don't rephrase, "improve", correct grammar or style, or ask the person about wording.
- **Allowed changes** are only structural and mechanical: mapping elements to LibreTexts templates (boxes, figures, tables, MathJax), heading levels, `\PageIndex` numbering, alt text, caption attributions, and dropping site chrome that doesn't belong on a LibreTexts page (navigation, cookie banners, buttons with no content).
- **Spelling variants and inconsistencies** ("Trauma-Informed" vs "Trauma Informed", "&" vs "and"): count each form across the whole source and use the more frequent one, without asking. Report the counts.
- **Clear typos and errors** ("over over", "Long-Term Affects"): leave them as written unless the frequency rule settles them, and list them under "Possible typos" in the report for the person to decide.
- **Text that only makes sense on the source site** ("Use the drop-down menu above", "Click here"): keep the author's words. If a link's target or a reference no longer works on LibreTexts, keep the text, link to the closest equivalent, and report it. Don't rewrite the sentence.
- **Content that looks like placeholder or template filler** (e.g. demo testimonials with stock names): leave it out and report it. Don't invent replacements.

**Scope:** one source page becomes one LibreTexts page that already exists. Breaking a long document into a table of contents (ToC) and creating the chapter and section pages is a **separate skill**. If the source is long enough to need several pages, say so in the summary and suggest the ToC step. Don't create pages yourself.

## Workflow

1. **Read the source.** List every heading, paragraph, list, figure, video, table, equation, callout or sidebar, example, exercise, definition, citation and link. Note the source's license and author.
2. **Map each element** to a pattern in this skill (see the cheat sheet near the end). If an element has no pattern here, **don't guess**: keep its content as plain text or a link, and list it under "Untrained elements" in the harvest report.
3. **Write the page HTML** using only the markup in this skill. Don't add inline colors, fonts or sizes, because the library's CSS styles everything.
4. **Number everything** with `\(\PageIndex{n}\)`, with a separate counter for each type (see "Numbering").
5. **Place it in the editor** (see "Working in the editor"), fill in the edit reason, and save.
6. **Verify the published page.** Boxes should show their colored legend bars. Numbers should resolve, like "Exercise 2.1.3". Videos should play, and figures should be captioned. On pages with math, every equation must render with no red errors or raw TeX: check it with `lt.renderCheck(url)` from the `libretexts-math-cleanup` skill (see "Equations").
7. **Set the page settings on every harvested page:** a **summary** (280 characters or fewer), **tags** (`source@<source URL>` when the source has a URL, plus 3–8 index terms), and the **license** confirmed for the source. This is a standard step, not optional (see "Page settings").
8. **Run the Accessibility Checker on every page** (see "Running the Accessibility Checker"). Fix what can be fixed without changing the author's words, and report the rest.
9. **Write the harvest report** (see the end of this skill) in your reply.

Saving publishes the page. Save only on pages the person told you to build. **License:** use the license the person confirmed for the source. When there's no confirmation yet, recommend the license the source itself states, and ask before setting it. Don't change the author setting without asking.

## Page titles (9.10)

- Pages are titled `XX.YY: Title`, e.g. `3.2: Cell Membranes`. Chapters are `X: Title`.
- A colon inside the title text becomes a dash: `2.1: Carbohydrates- Structure and Diversity`.
- Chapter summary: `XX.S: Chapter Title (Summary)`. Exercises: `XX.E: Chapter Title (Exercises)`. Avoid sub-pages; if you must have them, use a letter suffix: `4.3A`, `4.3B`.
- The number prefix drives `\PageIndex` numbering, so it has to be correct.

## Headings

- H1 is the page title, so never use it in the body.
- Body sections go H2 → H3 → H4 with no skipped levels. Never fake a heading with bold text.
- Heading **text** stays exactly as the author wrote it. Only the heading **level** may change, to fix the order (e.g. topics that sit under an H2 become H3).
- Inside boxes, the legend is H5 and headings within the box are H6.

## Numbering (`\PageIndex`)

- The displayed number is the page prefix plus the argument: on page 2.1, `Exercise \(\PageIndex{3}\)` renders as "Exercise 2.1.3".
- **Each type has its own counter:** figures, tables, videos, examples, exercises, theorems, structures and queries each count 1, 2, 3… on their own. The argument is typed in by hand; nothing counts automatically. When you insert, delete or move an item, renumber every later item of that type, **including in-text mentions** such as "see Figure \(\PageIndex{2}\)".
- Before saving, list every `Type \(\PageIndex{n}\)` in page order. Each type's first appearances must run 1, 2, 3… with no gaps or repeats.
- Display equations number themselves. Use `\label{name}` / `\ref{name}` to refer to them, and `\nonumber` for equations that aren't main results.

## Box templates (Boxes dropdown)

Boxes are `<section>` elements (older pages use `<div>`, which still renders):

```html
<section class="box-CLASS">
<h5 class="box-legend"><span class="lt-icon-default">LEGEND</span></h5>
<p>Body text…</p>
</section>
```

On the published page, the renderer adds `div.mt-section` and the `editable` class. Don't write those yourself. Strip page-specific `lt-chem-#####` classes from harvested HTML.

| Use for | class | Legend | Structure |
|---|---|---|---|
| Learning objectives | `box-objectives` | `Learning Objectives` | `<ul><li>` list |
| Definition of a term | `box-definition` | `Definition: Term` | paragraph(s) |
| Key takeaway / highlight | `box-emphasis` | *(no h5)* | paragraph(s) only |
| Worked example | `box-example` | `Example \(\PageIndex{n}\): Title` | problem, `<h6>Solution</h6>`, solution |
| Exercise (answer hidden) | `box-exercise` | `Exercise \(\PageIndex{n}\)` | question + `<dl><dt><strong class="emphasis bold">Answer</strong></dt><dd><p>…</p></dd></dl>` |
| Interactive embed | `box-interactive` | `Interactive Element` | text + embed; **doesn't print in PDFs**, so add a text description |
| Note / tip / sidebar | `box-note` | `Note` or a short title | paragraph(s) |
| Query assessment | `box-query` | `Query \(\PageIndex{n}\)` | `<p class="mt-script-comment">Embed QUERY Assessment</p><pre class="script">template('query',{'PageID':'NNNNN'});</pre>`. Needs a real PageID (the default 35292 shows a broken embed), so **untrained**: report it, don't insert it |
| Theorem / law | `box-theorem` | `Theorem \(\PageIndex{n}\): Name` | statement + optional `<dl><dt><strong class="emphasis bold">Proof</strong></dt><dd>…</dd></dl>` |
| Caution / common error | `box-warning` | `Caution` | paragraph(s) |

- Colors carry meaning, both for readers and in the screen-reader code, so pick a box by meaning and never recolor it. Definition and theorem are green, example and exercise blue, caution red, note gray, and emphasis is a gray bar.
- **Any `<dl>` collapses** into click-to-reveal: the `<dt>` is the toggle and the `<dd>` is hidden. Use one only for Answer or Proof, never for a visible glossary or term list.
- One idea per box, and don't nest boxes.

### Custom box labels ("Now you try…", "Your Turn", "Check Your Understanding"…)

Sources often give examples and exercises their own names. Choose the box by **what the content does**, then change only the legend text:

- Has a solution the reader sees right away (a worked demonstration) → `box-example`, with the solution under `<h6>Solution</h6>`.
- Asks the reader to do something, and the answer is hidden or given later → `box-exercise`, with the answer in the `<dl>` Answer. If the source has no answer, leave out the `<dl>` and note it in the report.
- Asks the reader to think, with no answer expected ("Reflect", "Think about it") → `box-note`.
- Practice with a live simulation → `box-interactive`.

How to relabel:
- Replace the word inside the legend span and keep the number: `<span class="lt-icon-default">Your Turn \(\PageIndex{1}\)</span>`. It renders as "Your Turn 2.1.1".
- Keep the `box-…` class. It sets the icon and color, and it tells screen readers what kind of box this is.
- The relabeled boxes keep counting with their box type. Renamed exercises still count as exercises, so if a page mixes "Exercise" and "Your Turn" boxes, they share one counter. When the source labels something differently, use the source's label for every box of that type on the page.
- An optional title still goes after a colon: `Your Turn \(\PageIndex{2}\): Balancing Equations`.
- An unnumbered source label ("Now you try…") still gets `\(\PageIndex{n}\)` unless the person says otherwise.
- In-text references use the new label: "see Your Turn \(\PageIndex{2}\)".
- In the harvest report, name the template behind each custom label (see "Relabeled boxes" in the report format).

Verified on the test page: `box-exercise` boxes relabeled "Your Turn" rendered as Your Turn 2.1.1–2.1.3, with the exercise icon, blue color and collapsible Answer unchanged.

## Figures (Elements → Templates)

**Template:AddFigureSingle** inserts one image with one caption:

```html
<figure><img alt="Description, 144 characters or fewer" class="default" src="…uploaded file…" style="width: 300px; height: 237px;" />
<figcaption>Figure \(\PageIndex{n}\): Caption. (License; Author via Source)</figcaption>
</figure>
```

**Template:AddMultiFigureMultiCaption** inserts images side by side, **each with its own caption and figure number**:

```html
<div class="row" role="group">
<figure><img alt="…" class="default" src="…" style="width: 214px; height: 169px;" />
<figcaption>Figure \(\PageIndex{3}\): First caption.</figcaption>
</figure>
<figure><img alt="…" class="default" src="…" style="width: 214px; height: 169px;" />
<figcaption>Figure \(\PageIndex{4}\): Second caption.</figcaption>
</figure>
</div>
```

**Template:AddMultiFigureSingleCaption** inserts panels that share **one caption and one figure number**:

```html
<figure role="group">
<div class="row">
<figure><img alt="Panel a: …" class="default" src="…" style="width: 214px; height: 169px;" /></figure>
<figure><img alt="Panel b: …" class="default" src="…" style="width: 214px; height: 169px;" /></figure>
</div>
<figcaption>Figure \(\PageIndex{5}\): Overall caption: (a) …, (b) ….</figcaption>
</figure>
```

- **Prefer AddMultiFigureSingleCaption** whenever images belong together (a pair, a before-and-after, a logo next to a screenshot). Write one caption that names each image by position: **(left)** / **(right)** for a row of images, **(top)** / **(bottom)** for images stacked vertically. Example: `Figure \(\PageIndex{1}\): The ChemWiki wordmark (left) and the Chemistry Library icon (right). (CC BY-SA 4.0; LibreTexts via Academy@LibreTexts)`. Use (a), (b), (c) only when the source already letters the panels.
- Use AddMultiFigureMultiCaption only when each image really needs its own figure number (for example, the text refers to them separately).
- Check the published page: the position words must match the layout. Images in a SingleCaption row sit side by side; MultiCaption images with long captions can wrap to stacked. If the images stack, change the wording to (top)/(bottom).
- Verified on 19.6.1: Chemistry: two SingleCaption groups rendered side by side, numbered 19.6.1.1 and 19.6.1.2.
- Every template defaults to `\(\PageIndex{1}\)` and to the alt text `fig-ch01_patchfile_01.jpg`. Always replace both.
- **Upload** images to the page. **Never hotlink** them from the source site. If you can't upload, use the placeholder `https://query.libretexts.org/@api/deki/files/1990/Placeholder_Image.jpg` and list each image in the report for the person to upload.
- **How to upload from another site** (verified on 19.6.1, Nov 2026):
  1. A direct `fetch` of the source image from the LibreTexts tab is usually blocked by the browser's cross-site rules.
  2. Instead, from the LibreTexts tab, add a `message` listener and `window.open(sourceURL)`. The popup joins the tab group.
  3. In the popup, `fetch` each image (same site there), draw it on a canvas, convert it to PNG, and `window.opener.postMessage({name, blob, w, h}, 'https://<library>.libretexts.org')`. Convert WebP and SVG to PNG. If `createImageBitmap` fails on a source that is really SVG, draw the page's own `<img>` element onto the canvas instead.
  4. Back in the LibreTexts tab, upload each blob with `fetch('/@api/deki/pages/<PageID>/files/=<name>.png', {method:'PUT', credentials:'include', headers:{'Content-Type':'image/png'}, body: blob})`. The response's `contents['@href']` is the image `src` (`/@api/deki/files/<id>/<name>.png`). The Page ID is on the page under the title.
  5. Close the popup tab when done.
- Use descriptive file names (`adapt-sketcher-student.png`), not the source's hashed names.
- Use PNG or JPG (GIF is fine). No BMP, and avoid TIFF.
- **Alt text:** keep it **under 100 characters**. The Accessibility Checker says 150, but in practice it flagged 102 characters on 19.6.1. Put a longer description in the caption. If the text already fully describes the image, mark it decorative with `alt=" "` (a single space). Never use a filename as alt text.
- **Never leave `alt=""`.** LibreTexts replaces an empty alt with the file name when it displays the page (seen on 6.1: The Mole, Dec 2026). Use a short real alt, or `alt=" "` for a truly decorative image, and check the rendered page, not only the saved source.
- **No double quotes inside alt text.** A `"` inside `alt="…"` ends the attribute early and breaks the image (this happened on 19.6.1). Write taglines without quotes or use single quotes. After saving, check that every `figure img` has `naturalWidth > 0`.
- A table shown as an image must be rebuilt as an HTML table. An equation shown as an image must be rebuilt as MathJax.

### Image licenses

- **An image license covers that image only.** The page license (the badge under the title) covers the page's own text, its structure and anything not credited separately. A page is a collection: images under different licenses can sit on one page with no conflict. An image under CC BY-SA 3.0 on a CC BY 4.0 page changes nothing about the page license and is not a conflict to report.
- **Share-alike (BY-SA) on an image binds only adaptations of that image** (a redrawn or cropped version). Placing it beside text is not an adaptation.
- **Find the real license; never assume the page's.** Images must be openly licensed. LibreTexts content is never "©" or "all rights reserved".
  - LibreTexts-made images (Academy, libretexts.org, Commons, ADAPT, etc.) with no stated license: `(CC BY-SA 4.0; LibreTexts via <Source>)`.
  - US federal works such as NASA: public domain, but still credited: `(Public domain; NASA via NASA Science)`, linking the source to the page the image came from.
  - Otherwise use the license the image's own source states.
  - **No license found:** keep the image and its existing credit, and list it in the report under "Image licenses to check". Don't give it the page's license.
- **Credit every image at the end of its own figcaption:** `(License; Author via Source)`.
  - Link the license name to its deed, and the source name to the image's **own file page**, never to a search result, a gallery or a Wikipedia article.
  - Name the author as the file page names them. "Own work by the original uploader" is not an author: use the uploader's name.
  - Keep the author's caption words; add or replace only the credit. Example: "from Wikipedia." became `(CC BY-SA 3.0; Philip Ronan via Wikimedia Commons)`.
- **Figure markup:** the `<img>` sits inside the `<figure>`, the caption in a `<figcaption>`. Never put the image inside the figcaption, and no `<p>` tags inside a figcaption (the Accessibility Checker flags both).
- **When fixing a figure on an existing page** (not a new harvest), don't add a "Figure n" label the page doesn't already use. Leftover labels from an earlier book (such as "Figure 24.5.1") are left as they are and reported for the person to decide.
- Report every license choice in the harvest report.

### Wikipedia and Wikimedia images

Most "from Wikipedia" images are Wikimedia Commons files, and the file name usually survives in the copy you have. Trace it through the Commons API; it's faster and more reliable than an image search.

1. **Read the file name.** Thumbnails are named `<width>px-<File_name>`: `787px-EM_spectrum.svg.png` comes from `File:EM_spectrum.svg` (drop the width prefix and the `.png` added to SVG renders). A hotlinked URL holds the name in its path: `/wikipedia/commons/thumb/c/cf/Ir_girl.png/250px-Ir_girl.png` is `File:Ir_girl.png`.
2. **Ask the Commons API** for the license, author and file page:
   `https://commons.wikimedia.org/w/api.php?action=query&titles=File:EM_spectrum.svg&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=800&format=json`
   Read `extmetadata` (`Artist`, `LicenseShortName`, `LicenseUrl`, `AttributionRequired`) and `descriptionurl` (the file page to link).
3. **Fetch the `thumburl` the API returns.** Never build thumbnail URLs by hand: the hash folders (`f/f1`) and allowed widths are easy to get wrong, and Wikimedia refuses some widths (Dec 2026: 512px and 800px failed; 500px and 960px loaded).
4. **Compare the two images by eye.** A match on scales, labels and layout confirms the source. The copy you have may be an older version of the file; the file page's license and author cover its earlier versions too, so credit and link the file page.
5. **Write the credit** (above) and link the file page.

No usable file name (a renamed upload, a hashed name): use a reverse image search, or a search restricted to `commons.wikimedia.org` with the caption's words, then confirm by the same comparison. If no source is found, keep the image and its existing credit, and report it under "Image licenses to check".

### Broken, hotlinked and replaced images

- **Never remove a broken image.** Leave it, or the placeholder, in place and report it. Removed content is harder for a person to fix than content they can see is broken.
- **Hotlinked images** (a `src` on another site) are uploaded to the page as its own file, then credited, so the page no longer breaks when the other site moves the file.
- **Fix a malformed URL only when the corrected URL is verified to load the same image.** Example: `http://upload.wikimedia.org/Wikipedia/...` (http, capital W) loaded once corrected to `https://upload.wikimedia.org/wikipedia/...`.
- **Gone for good** (a 404 from the original site): leave it and report it. **The person picks the replacement.**
- **Replacement images** get the same treatment as any harvested image: uploaded with a descriptive name (`nasa-radio-spectrogram.png`), alt text, figure, caption with credit.

## Videos (Template:Video Block)

```html
<section class="box-note">
<h5 class="box-legend"><span class="lt-icon-default">Video \(\PageIndex{n}\): Title</span></h5>
<p>One-line introduction.</p>
<div class="mt-video-widget mt-video-width-60"><img aspectratio="56.25%" class="mt-media" media="https://www.youtube.com/embed/VIDEO_ID" src="" /></div>
<p>Video \(\PageIndex{n}\): Title (https://youtu.be/VIDEO_ID), by Creator, shared with a standard YouTube License.</p>
</section>
```

- In the editor source, a video is an `img.mt-media` whose `media` attribute holds the **embed** URL (`youtube.com/embed/ID`, not `watch?v=`). The page turns it into a responsive iframe. Write this form, not a raw iframe.
- `mt-video-width-NN` sets the width as a percentage (55–60 is typical). Videos have their own counter.
- Videos that aren't on YouTube (Vimeo, Kaltura, institutional players) are **untrained**: report them.

## Tables

```html
<table class="mt-responsive-table">
<caption>Table \(\PageIndex{n}\): Caption.</caption>
<thead><tr><th scope="col">Header</th><th scope="col">Header</th></tr></thead>
<tbody><tr><th scope="row">Row</th><td>…</td></tr></tbody>
</table>
```

Give every table header cells, a caption and the responsive class. Split complex combined tables into separate ones, and never use a table for layout.

## Equations (MathJax)

- Inline math goes in `\( … \)` and display math in `\[ … \]`.
- Escape function names: `\sin x`, `\ln x`, `\lim`.
- Inline sums, integrals and limits start with `\displaystyle`. Use `\dfrac` for large inline fractions.
- Put a thin space before differentials: `\, dx`.
- Never use images of equations.
- **Write math for screen readers too** (the `libretexts-math-cleanup` skill has the full rules and the scripts):
  - a number and its unit in one math pair, unit upright: `\(24.0\mathrm{\,m/s}\)`, `\(50.0 \times 10^{9}\mathrm{\,W}\)`; the whole expression in one pair;
  - angles `{30°}`, temperatures `{2850°\textrm{C}}` (not `^{\circ}`, which is read "to the circ power");
  - words inside math as `\textrm{ or }`; elements `\mathrm{He}`; prescripts `{}^{4}_{2}\mathrm{He}`.
- **Never write `{{` in the page HTML** except a real template call: MindTouch runs it as DekiScript and the page shows "ParseError: EOF expected".
- These are formatting changes, so they are allowed under the core rule. If the source's math is damaged (a value or variable missing, an equation that cannot be right), **don't reconstruct it from memory**: keep what the source has, and list it under "Math to check" in the report.
- **Check the math before placing the page.** Save the page HTML to a file and run `node ../libretexts-math-cleanup/scripts/audit.mjs page.html` and `python3 ../libretexts-math-cleanup/scripts/scan.py page.html` (paths relative to this skill; run `../libretexts-math-cleanup/scripts/setup.sh` once). Fix every render error and convention finding; `../libretexts-math-cleanup/scripts/conventions.py` rewrites degrees and temperatures for you.

## Links

- **Keep the author's link text as written**, including "Click here". Accessibility suggestions about link text go in the report, not into the page. Avoid adding external links the source didn't have.
- To link within the page, add an anchor (`<a id="name" name="name"></a>`) and point to `href="#name"`.

## Working in the editor (through the person's Chrome)

- Pages behind the person's sign-in (Workbench, private pages) must be edited in **their Chrome** (Claude in Chrome).
- Click **Edit** in the black toolbar (`#page-options-menu-edit`). The editor is CKEditor 4 (`CKEDITOR.instances.editarea`).
- Place the page with `editor.setData(html)`. Then check `getData()` for the expected `<section class="box-`, `<figure`, `mt-media`, `<caption` and `PageIndex` sequence.
- Fill in **"Why are you making this edit?"** (e.g. "Harvested from <source URL>") before you click **Save**.
- After saving, confirm that **Last updated** changed. If it didn't, reload the page: the editor's autosave draft brings the content back, and you can check it and save again.
- **Elements → Templates is slow.** The list fills several seconds after the dialog opens. Use the dialog only to re-check a template, one at a time, waiting each time. Opening it repeatedly leaves hidden dialogs behind that silently block Save.
- Placeholder text that the editor or the Boxes dropdown inserts ("Add text here", "Objective 1") must never be left on the page.

## Running the Accessibility Checker

- In the editor, run `editor.execCommand('testDialog')` (the Vitruvian Man button), tick **All accessibility issues**, and click **OK**. The issue panel shows "Issue N of M" with a description and a form. For alt-text issues, the form has an image type (Non-decorative / Decorative / Change alt text to caption) and an alt text field. Edit the field and click **Quick fix**.
- **Avoid the blocking pop-up.** When the last issue is fixed, or when there are none, the checker shows a native browser alert ("no accessibility issues"). A native alert freezes the page for browser tools until a person clicks it. Before you open the checker, run `window.__alertLog = []; window.alert = m => window.__alertLog.push(String(m));` in the page. Afterwards, read `window.__alertLog` to record the result. This affects only that page view; reloading restores normal alerts.
- Save the page after the fixes, and report each issue and its fix in the harvest report.
- **Many pages, scripted, nothing saved** (verified on a 63-page book):
  1. Open the editor on any one page of the book and replace `window.alert` as above.
  2. For each page: fetch its saved content (`/@api/deki/pages/<id>/contents?mode=raw`), load it with `editor.setData(html, {callback})`, then run `editor._.a11ychecker.check({ui:false, callback:(done, list) => …})`. Read `list.count()` and `list.getItem(i)`: `.id` is the issue type, `.testability` (1 = error, 0.5 = warning), and `.element`.
  3. Afterwards, reload the first page's own content, call `editor.resetDirty()`, and leave the editor without saving. Check the page's revision count to confirm nothing was saved.
- **Fix or report:**
  - Fix structural issues: alt text (keep it under 100 characters), heading levels, table headers and captions. Save the fix with the content API.
  - Don't change the author's words to satisfy the checker. Report these instead:
    - `linkMustNotContainHttp`: link text that's a raw URL, such as a DOI in a citation
    - `pNotUsedAsHeader`: bold sentences that aren't really headings (license statements, image notes, story subtitles, italic answers)

## Page settings (standard on every harvested page)

**By API** (fastest for many pages; verified on a 63-page book):
- **Summary:** `PUT /@api/deki/pages/<id>/properties/mindtouch.page%23overview` with the text as `text/plain`.
- **Tags:** `GET /@api/deki/pages/<id>/tags`, keep the existing tags (e.g. `article:topic`), add the new ones, then `PUT /@api/deki/pages/<id>/tags` with `<tags><tag value="…"/></tags>` (`application/xml`). This sets tags on that page only; subpages aren't touched.
- **License:** set it as tags too: `license:ccbync` / `license:ccbysa` / … plus `licenseversion:40`. Remove any other `license:`/`licenseversion:` tags first.
- Verify every page afterwards: the summary property exists, the topic tags and license tags are present, and the footer reads "… is shared under a CC BY-NC 4.0 license …".

**Writing summaries and tags:**
- Base each summary only on what that page actually says. Before setting them, check each distinctive term in the summary and tags against the page text, and rewrite anything the page doesn't support (e.g. don't add a surname or detail the book doesn't give).
- Tags become Back Matter index entries, so use real index terms from the page. Don't use generic labels like "learning objectives".

**By the Page settings panel** (one page at a time):

Open **Page settings** above the title (click the "Page settings" bar).
- **License / License Version:** `select` elements named `live-tag-license-select` (e.g. `license:ccbysa`) and `live-tag-licenseversion-select` (e.g. `licenseversion:40`). Changing one opens an **"Apply new tags to subpages?"** dialog that is **ticked by default**. **Always untick it**: verify with `checkbox.checked === false` before clicking **Update tags**. Never apply to subpages unless the person asks.
- **Summary:** click the pencil icon on the Summary box. The editor is a contenteditable `.mt-overview-editor .mt-editable`: focus it with JS, then type with real keystrokes, and click the Save button inside `.mt-overview-container`. Keep it to 280 characters or fewer. The page can scroll while you type, so verify through the API (`/@api/deki/pages/<PageID>/properties`, property `mindtouch.page#overview`).
- **Tags:** focus the input with placeholder "Add new tag here", type a tag, and press Enter. Repeat for each tag. Free-text tags didn't trigger the subpages dialog. Include `source@<source URL>` and 6–12 index terms. Verify with `/@api/deki/pages/<PageID>/tags`.
- Check the result: the footer should read "… is shared under a CC BY-SA 4.0 license …".

## Untrained elements: report them, don't guess

You have **not** been trained on the following. If the source has something that would need one of them, or anything else not covered above, don't build it. Keep the content as plain text or a link, and list it in the harvest report so the person can handle it or train you on it:

- **Templates:**
  - AddAudio and AddAudioPlayer (audio)
  - AddHiddenText
  - BoxStructure
  - BoxQuery and the Query variants (QueryH5P, QueryIMath, QueryWebWork)
  - Adapt (ADAPT homework)
  - CrossTransclude and content reuse
  - Glossary (`template("glossary/activity")`)
  - PageIndex and FixedSpace / FixedSpaceLines
  - Embed3Dmol, EmbedJSmol, EmbedGLmol and EmbediCn3D (molecule viewers)
  - ChemCollective
- **Source content types:**
  - audio and podcasts
  - non-YouTube video
  - H5P or other quizzes
  - 3D molecules
  - embedded spreadsheets, maps or forms
  - code cells (Jupyter)
  - footnotes that need two-way linking
  - collapsible or accordion content
  - tabs
  - slideshows or carousels
  - downloadable attachments (PDFs, data files)
- **Settings and structure:** article type, author, thumbnail, cover page and print settings, and creating or reordering pages (that's the ToC skill). License, summary and tags are covered above. Set them only when the person asks.

## Harvest report (required at the end of every harvest)

Put this in your reply after the page is saved and verified:

```
Page: XX.YY: Title — saved (Last updated time)
Source: URL/document — license — author
Built: N boxes (by type), N figures, N videos, N tables, N equations
Relabeled boxes: one plain-language line per custom label, naming the template it uses, e.g.
  "Your Turn" boxes use the box-exercise template (3 boxes: Your Turn 2.1.1–2.1.3)
  "Worked Problem" boxes use the box-example template (2 boxes)
Numbering check: Figures 1–N, Tables 1–N, Videos 1–N, Examples 1–N, Exercises 1–N … all sequential
Glossary: yes/no — N terms (term | definition | where)
In-text references: yes/no — style (author-date | numeric | footnote | link-only)
  Citations: N found, N matched, N unmatched (list); reference list: N entries, N never cited (list)
Index candidates: 5–15 terms
Attributions (not citations): figure/video/table credits
License choices: the license used in each caption and why (e.g. "CC BY-SA 4.0: LibreTexts-made image, no license stated"; "CC BY-SA 3.0: Commons file page File:EM_spectrum.svg"); the page license setting
Image licenses to check: images with no license found (kept, with their existing credit), and where each is
Broken images: images that don't load, left in place, with the URL tried and its error
Untrained elements: each item found, where it is on the page, and what was done (kept as text / link / left out)
Wording kept as written: possible typos and grammar issues left in place (quote each, with its location); frequency decisions (form A vs form B, counts, used); text referring to the source site; placeholder content left out
Images to upload: any placeholders still standing in for source images
Page settings set: summary (character count), tags, license (and where it came from: confirmed by the person / stated in the source)
Accessibility Checker: run on every page — pages with no issues; issues fixed; issues left as written, by type, with the reason
Math: N equations; render check (errors / raw TeX: 0); conventions applied (units, degrees, temperatures); math to check (damaged or doubtful in the source, quoted with location)
Next steps: glossary entries, index tags, references and notes set aside, ToC/page creation if the source is longer than one page
```

How to detect each item:
- **Glossary:** a Key Terms or glossary section, a bold term defined in its own sentence, Definition boxes, `<dl>` term lists, tooltips. Don't build a glossary; keep definitions in Definition boxes.
- **References:** keep citation text exactly as written, and put the reference list as an ordered list under an H2 "References" heading at the end. Don't link citations by hand.
- License credits in captions are **attributions**, not citations, so report them separately.

## Cheat sheet: source element → LibreTexts

| Source | LibreTexts |
|---|---|
| Learning goals | `box-objectives` |
| Key term callout | `box-definition` `Definition: Term` |
| Worked problem | `box-example` + `<h6>Solution</h6>` |
| Practice question | `box-exercise` + `dl` Answer |
| "Now you try…", "Your Turn", "Try It", "Check Your Understanding" | the box that fits the content (usually `box-exercise`, or `box-example` if the solution is shown), with the source's label in the legend + `\(\PageIndex{n}\)` |
| Tip / sidebar / "Did you know?" | `box-note` |
| Pull-quote / key takeaway | `box-emphasis` |
| Warning / common mistake | `box-warning` `Caution` |
| Law or theorem (+ proof) | `box-theorem` (+ `dl` Proof) |
| Simulation / applet (iframe) | `box-interactive` + text description |
| Single image | AddFigureSingle |
| Images that belong together (pair, logo + screenshot) | AddMultiFigureSingleCaption, caption with (left)/(right) or (top)/(bottom) |
| Side-by-side images the text refers to separately | AddMultiFigureMultiCaption |
| One figure with parts (a), (b)… | AddMultiFigureSingleCaption |
| YouTube video | Video Block |
| Data table / image of a table | responsive table with headers and caption |
| Equation (image, Word, LaTeX) | MathJax |
| Anything else | **untrained**: keep as text or a link, list in the report |
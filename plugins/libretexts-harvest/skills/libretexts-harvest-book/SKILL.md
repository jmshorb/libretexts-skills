---
name: "libretexts-harvest-book"
description: "Harvest a whole book into LibreTexts: build the ToC (libretexts-build-toc), then run libretexts-harvest-page on every page and finish with one whole-book report."
---

# Harvest Book

Use this when someone gives you a whole book and a Conductor Project ID or URL, and wants the book in LibreTexts.

**Supported sources: .docx (a Google Doc exported as .docx counts), HTML and Markdown.** PDF and EPUB are not supported yet: if that's all the person has, stop before building anything, say so, and ask for a .docx, HTML or Markdown version of the book.

It chains two skills:

1. **libretexts-build-toc**: chapters, sections, front matter and back matter, built in OER Remixer v3. The **person reviews it and clicks Save Changes themselves.** Then **confirm the book's license** with the person (recommend the one the book states) before harvesting any page.
2. **libretexts-harvest-page**, run on **every page** of the saved book.
3. **One whole-book report** (format below).
4. **References and notes are set aside** (see "References and notes").
5. **Finish in Conductor:** upload the report and working folder to the project's **Assets** and create review **Tasks** (see the last section).

All of harvest-page's rules apply: edit as little as possible, use the template markup, give each type its own `\(\PageIndex{n}\)` counter, settle spelling variants by frequency, and report untrained elements instead of guessing.

**Revisions per page, in this order** (so each page's history shows exactly what each step changed): (1) **baseline** — the author's content only, with **no note/citation markers and no glossary work**; save marker positions in the working folder (`pages_with_note_markers/`) for later; (2) **glossary**. Any mechanical fix found later is its own small revision with a clear edit note.

## Streamlined whole-book pipeline (verified on a 79-page, 129k-word book)

Do the whole book in one pass instead of page by page:
1. **One converter script** maps every paragraph range to a page and writes all page HTML drafts, a figure manifest, per-page note maps and a coverage/lint report at once. Inspect chapter 1–2 output (HTML + contact sheet) before trusting the rest.
2. **Deliver to Drive in one step:** zip the drafts and images into `/mnt/user-data/outputs/`, `device_commit_files` the zip (retry once if the first call returns 404 — the file store lags a few seconds), then unzip with `device_bash`. Deletion is blocked in connected folders, so overwrite files by writing contents (python `open(...,'wb')`), not `unzip -o`.
3. **One file pick** into a hidden `<input multiple>` in a *worker tab*, then post all pages in ~35-second batches from page variables. **Never navigate the worker tab** (page variables are lost); open a second tab for viewing and checking.
4. Verify every page by API (figure/box/table/word counts, image URLs, ShowOrg on chapter pages), then page settings for all pages + root in one script. MindTouch normalizes tag case site-wide, so compare tags case-insensitively.
5. Accessibility Checker for all pages in one editor session (harvest-page's scripted method); cancel the editor afterwards and confirm the revision count did not change.

## Before harvesting pages: decisions and the working folder

- **Working folder:** the person provides a local folder named with the **Project ID** (e.g. `.../Harvesting Files/<ProjectID>`). Request access with `device_request_folder_access`. Store all raw files there: `images/` (each resized so its longest side is **1024 px or less**), `pages/` (one HTML draft per page), and any material set aside (e.g. `references_by_chapter.html`).
- **Placement defaults** (confirmed on training book 1; ask only if the book doesn't fit them):
  - **Chapter pages:** the chapter's opening paragraph(s) and Learning Objectives (`box-objectives`). Keep the page's existing `<p><span class="script">template.ShowOrg()</span></p>` listing **below** them.
  - **References** ("References Chapter N"): **leave them off the pages for now.** Save them by chapter in the working folder; they're handled later.
  - **Suggested Further Reading:** put each item on **every section page it relates to**. Duplicates are fine. Keep each item together with its description, link and "Available at" lines, and show it under the chapter's own Further Reading heading and source-group headings (Peer-Reviewed, Government, Books, Online…), in book order. Make sure every section gets at least one relevant item if one exists.
  - **Front matter:** the merged page from the ToC skill (e.g. "Preface and About the Author").

## Converting the .docx (python-docx)

The rules below were trained on .docx books. For **HTML or Markdown** books, take heading levels from the `<h1>`–`<h6>` tags or `#` levels (clamped so none are skipped), lists, links, tables and images from their own markup, and apply the same box, table, image, credit, renumbering, lint and coverage rules. Report any structure the source markup doesn't make clear.

- **Map paragraphs to pages** with the ToC's boundaries (paragraph index ranges). Chapter page = intro + Learning Objectives only.
- **Heading levels:** use run font sizes when styles are unreliable (training book: 20 pt = chapter or references, 18 pt = H2, 16 pt = H3, 14 pt = H4, bold with no size = H4). Clamp levels so none are skipped. Use Heading 1/2/3 styles when present, but treat long "headings" (over 120 characters) as paragraphs. Skip the heading that matches the page title. Keep heading text exactly as written.
- **Boxes:**
  - "Learning Objectives:" → `box-objectives`.
  - "Case Study …" → `box-example`, legend `Case Study \(\PageIndex{n}\): <rest of heading>`.
  - "Scenario: …" that asks the reader to decide, followed by italic reasoning → `box-exercise`, with the italic paragraphs inside the `<dl>` Answer.
  - A box ends at the next heading of the same or a higher level. Headings inside a box become `<h6>`.
- **Lists:** read `w:numPr` and look up `numFmt` in the numbering part: bullet → `<ul>`, others → `<ol>`. Nest by `ilvl`.
- **Links:** read `w:hyperlink` relationship targets and strip whitespace from them. Keep link text as written, including Canvas artifacts like "Links to an external site." (report them).
- **Tables:** real data tables → `mt-responsive-table` with a header row and `Table \(\PageIndex{n}\)` caption. **One-column tables used as boxes** (testimonials, callouts) → `<blockquote>`, text unchanged. Drop empty rows and cells that hold only ".".
- **Word drawing shapes (VML `w:pict` text boxes, banners, call-outs, SmartArt-like composites):** these are not images. Cluster adjacent shape paragraphs into one figure; use the embedded image directly when a cluster is a single image with no text boxes. Otherwise render it: add tiny white marker runs (`QZ<index>S/E`) to every paragraph, convert two copies with LibreOffice (normal, and one with all body text white and borders/shading removed), read marker positions with `pdftotext -bbox`, take the shape components from the white render that fall between the neighbouring text paragraphs, and crop. Merge clusters whose crops overlap (same graphic). LibreOffice approximates Word layering, so list every re-rendered figure for comparison with Word. A single long text-box call-out becomes a block quote.
- **Images:**
  - Extract each `a:blip` image and name it by page (`02.03-fig02.png`). Resize so the longest side is 1024 px or less; keep PNG for images with transparency, JPEG (quality 85) otherwise. Use AddFigureSingle markup with the display width at 500 px or less.
  - **Empty `wps` AutoShapes** (no image) are leftovers from an earlier copy. Report their pages as "possible missing images".
  - Alt text: use the Word alt text (`docPr descr`). If it's missing or just a filename, **look at the image** and write one (under 100 characters, no double quotes).
- **Image credits and provenance:**
  - Credit lines ("… is licensed under CC …", "Image created in Canva") become that image's caption, word for word with their links, whether they sit in the image's own paragraph, the paragraph just before, or the one just after. If a credit is farther away, match it to the image by subject. If one paragraph credits two images, split the credit. If a credit runs into body text (separated by line breaks), split it off and keep the body text.
  - **Don't trust a blanket "all images are AI-generated" statement.** Build a contact sheet of every image and look at it. Caption clearly AI-generated images `(AI-generated image; not copyrighted)`, historical photos `(Historical photograph; source not stated in the original)`, and other photos or graphics with no credit `(Source not stated in the original)`. List every uncredited non-AI image for an attribution check.
- **After conversion:** renumber every box, figure and table counter per page. Lint each page (balanced tags, no h1, no skipped heading levels, no placeholder text). Check coverage: every source paragraph over 25 characters must appear on some page (compare letters only, to ignore curly quotes and non-breaking spaces). Explain every gap.

## Writing the pages (person's Chrome)

1. Open any page of the book's Workbench on its library (e.g. `socialsci.libretexts.org/Workbench/<Book>_<ProjectID>`). Get every page ID from `/@api/deki/pages/=<encoded path>/tree?dream.out.format=json` and map the page numbers (`1`, `1.2`, front matter by title) to IDs.
2. **Getting local files into the browser:** the Chrome upload tool only accepts files shared directly with the chat; a connected Drive folder doesn't count. Add a temporary `<input type=file multiple>` to the page that saves its files in a page variable. Then ask the person to click **Choose Files** and pick everything in `images/`, then in `pages/` (the input keeps both sets). Remove the input afterwards.
3. For each page:
   - Upload its images with `PUT /@api/deki/pages/<id>/files/=<name>` (credentials included) and swap each placeholder `src` for the returned file path.
   - On chapter pages, append the `template.ShowOrg()` listing.
   - `POST /@api/deki/pages/<id>/contents?edittime=now&abort=never&comment=<edit note>` with the HTML.
   - Test on 2 pages first, then do the rest in batches of about 12 (script calls time out at about 45 s).
4. **Verify every page** through the API: each page's figure and box counts and word count match its draft, no placeholder image sources remain, every image URL returns an image, the chapter listing is present, and no alt text is empty. Spot-check a chapter page and a page with boxes on screen.
5. **Page settings on every page, including the book's root page:**
   - Write a summary (280 characters or fewer) and 3–8 index tags for each page from its own content. Check every distinctive term against the page text before setting it.
   - Set them by API, keeping each page's existing tags.
   - Add the confirmed license tags (e.g. `license:ccbync` + `licenseversion:40`).
   - Verify all pages afterwards.
6. **Run the Accessibility Checker on every page:** use the scripted method in harvest-page (one editor session; load each page's content; `check({ui:false})`; suppress `alert`; nothing saved). Fix structural issues, and report the rest by type and page.
7. **Glossary (default: back matter glossary for the whole book)**, in Conductor → project → Co-Authoring Tools → **Glossary Manager** (`commons.libretexts.org/glossary/project/<ProjectID>`):
   - **Find the terms.** Check for a Glossary/Key Terms section and the book's own ToC. If there isn't one, collect only terms the author actually defines: a bold "Term:" lead-in, a term followed by its definition in parentheses, or "is defined as", "refers to", "is called", "occurs when". Search sentence by sentence and normalize non-breaking spaces first. Leave out terms whose names are common words (their highlights would misfire), definitions addressed to one audience ("your lawyer"), text quoted from other sites, trademarked lists, and things that are described but never defined. Report what you left out.
   - **Definitions word for word.** Trim structure only (text after the colon, inside the parentheses, or a clause up to its semicolon). Keep the term as written, and add aliases for acronyms and singular/plural forms.
   - **Abbreviation phrases are aliases.** Whenever the book writes a term with its abbreviation in parentheses ("Adverse Childhood Experiences (ACEs)", "child abuse and neglect (CAN)"), add the **whole phrase exactly as the book writes it** as an alias, plus each variant the book uses (ACEs and ACE, singular and plural like "Court Appointed Special Advocates (CASA)" and "CASAs"). Then the highlighter marks the phrase as one unit instead of splitting it. Search the book for every `Term (…)` form.
   - **Add a frequent central phrase even if the book never defines it** (e.g. "child abuse and neglect"), when the person asks. Use the closest definition the book gives, word for word (here, the "Child Abuse Definition in California" list), and flag the choice for review.
   - **The highlighter ignores case.** Don't add a bare alias that's also a common word ("CAN" would match every "can"). Flag it for the person instead.
   - **If the book has its own Key Terms lists, use them** (every term + definition word for word) instead of mining definitions; keep the first definition when a term repeats and report the variants.
   - **API create/update (verified):** `POST /api/v1/commons/book/<lib>/<coverID>/glossary` FormData `term, definition, glossaryID=<Glossary back-matter page ID>, italic, aliases, link, source, sourceVersion, author` (add `usageID` to update). **Terms and aliases are limited to 50 characters** — shorten to a form the book itself uses and report it. Assign with `PUT …/glossary {pageIds:[one page], usageIds:[all terms for that page]}` per page.
   - **Import** a two-column CSV (`term,definition`, header optional) with **Import CSV**. If the file can't be attached, build it as a `File` in the page and set it on the dialog's file input with `DataTransfer`, then click Import.
   - **Attribution** for every term: author, the book's license and version, and a link to the defining page. Use **Bulk Attributions** (it appears once terms are selected), or the edit dialog. In the edit dialog, Enter adds an alias, but on the license fields Enter submits the form. API: `POST /api/v1/commons/book/<lib>/<coverID>/glossary` with FormData `usageID, term, definition, link, source (e.g. ccbync), sourceVersion (40), glossaryID, author, italic, aliases (comma-separated)`.
   - **Assign pages:** select terms, then click a **page title** in the right-hand ToC to open "Assign Terms to Pages". Assign each term to every page whose text uses the term or an alias **as its own phrase** (whole words, any case). The highlighter marks the longest matching term, so skip pages where a term appears only inside a longer glossary term ("sexual abuse" inside "child sexual abuse", "neglect" inside "child abuse and neglect"). Otherwise the back-link points to an anchor that doesn't exist. Don't add a defining page that doesn't actually contain the term. API: `PUT …/glossary` with `{pageIds, usageIds}`; remove one with `DELETE /api/v1/commons/glossary/usage/<usageID>/page/<pageID>`. Assigning doesn't change the book pages.
   - **Don't click the + next to a ToC page.** It imports that page's glossary and registers it as an external glossary.
   - **Verify:** count of terms, a checksum of each definition against the book, attribution and aliases on every term, and page assignments matching the plan.
   - **Scope: Backmatter glossary.** Open **Glossary Scope** and choose **Backmatter glossary**. It creates one group that "Displays on: Glossary" (Remixer books already have `zz: Back Matter/20: Glossary`). By default the group includes every page. Remove the generated and container pages with each chip's ×: Front Matter, TitlePage, InfoPage, Table of Contents, Licensing, Back Matter, Index, Detailed Licensing, and **the Glossary page itself**, so it isn't scanned for its own terms. They move to "unassigned pages", which is fine. Check that "Displays on: Glossary" is still shown, then click **Save** (toast: "Glossary scope saved successfully"). Reopen the dialog to confirm it was saved. Group names can't be edited; each one shows the title of its first page.
   - **Render on the back matter page:** if the person agrees, replace the Glossary page's contents (the legacy "Example and Directions" table) with `<p>{{template.AddGlossary()}}</p>` via `POST /@api/deki/pages/<glossaryID>/contents`. MindTouch stores it as `<span class="script">template.AddGlossary()</span>`. The old table stays in the previous revision. The page should list every term alphabetically as **Term** | definition with numbered links to its assigned pages; check the term count and each term's link count against the assignments.
   - **How it renders (working since Nov 19, 2026):**
     - Content pages: each occurrence becomes `button.glossary-term` (underlined) with a `data-gt-item` JSON attribute. The first occurrence has `id="gt-anchor-<slug>"`. Clicking opens `.gt-tooltip` with **Definition** and **Attribution** tabs (author, license without version, "Read more").
     - The Glossary page: shows each term with its aliases in parentheses, plus numbered back-links to `@go/page/<id>#gt-anchor-<slug>`.
     - Highlighting happens wherever a term appears, even on unassigned pages (e.g. in a chapter page's section listing). Assignment only drives the back-links.
   - **Verify every back-link:** read all `a[href*=gt-anchor]` from the Glossary page, grouped by page.
     - Load **each page in the tab itself** (hidden iframes give false misses).
     - Wait up to 10 s for that page's expected `gt-anchor` ids. Store the expected list and a checker function in `localStorage` so each page check is one short call.
     - For every miss, find the cause (usually a longer term covering it) and fix the assignment.
     - Re-run after adding terms or aliases, because a new longer term can take over shorter ones.
   - Known issue: terms over 20 characters trigger a harmless "An error occurred" message from term-search.
8. If a tab closes partway through (the person may close one by accident), open a new tab, rebuild the page map from the tree API, and continue from the last confirmed step. Page variables don't survive a closed tab or a navigation.

## References and notes (set aside)

- References and notes are handled separately, later. Don't add citation templates or bibliography templates to pages.
- Keep in-text citation text exactly as written on the page. Leave endnote/footnote markers and chapter reference lists **off** the pages.
- Save everything for later in the working folder: `references_by_chapter.html` (each chapter's list as written), `notes_by_page.json` (each note's text and which page it belongs to) and `pages_with_note_markers/` (page drafts showing where each note marker was).
- In the report and Tasks, record references and notes as **pending** with the counts (references per chapter, notes per page).

## Whole-book report (write it in the reply)

1. **Notes that apply across the book, pulled to the top once:** relabeled box types (e.g. "Case Study" boxes use the box-example template), placement decisions, the image caption rules and counts, spelling/frequency decisions, title changes, recurring source artifacts, untrained elements, empty shapes, license, and items to check (permissions, trademarks, uncredited images).
2. **Then one line per page, in book order:** **[page title](page URL)**, then the summary: words · figures (by caption type) · boxes by label · block quotes and tables · number of further-reading items · empty shapes, then any note unique to that page.
   Each page line also gets its summary status and its Accessibility Checker result (clean, or the issues by type).
3. **Glossary section:** how terms were chosen, which definitions were trimmed and how, attribution, the page-assignment rule and count, the scope (mode, pages removed from the group, display page), whether the glossary page renders and whether highlights and anchors work on content pages, the defined terms left out (with reasons), Glossary Manager issues seen, and a table of term · defining page · aliases · assigned pages. Save the CSV and the term JSON in the working folder.
4. **Follow-ups:** anything still not working in the glossary (e.g. highlights waiting on developers), references and notes set aside (pending), Accessibility Checker issues left as written, attribution checks, and where the working files are.

The person will say where the report is kept permanently after they sign off. Also save it in the working folder as Markdown and Word (.docx).

## Finish in Conductor: Assets and Tasks

On the Conductor project page (`commons.libretexts.org/projects/<ProjectID>`), in the person's Chrome:

1. **Assets layout:** the top level holds only three things: a folder named after the **Project ID** (mirroring the Drive working folder), the **harvest summary as .docx**, and the **original source file** exactly as received (e.g. the author's .docx).
   - Copy the original into the Drive working folder too. If the upload lost its filename, name it from the document's properties, e.g. `<Title>_<edition>_original_<ProjectID>.docx`, and tell the person.
   - Files over 3.8 MB can't go through Chrome's upload tool, so ask the person to pick them with a temporary file input. Everything else goes inside that folder: `images/`, `pages/`, `references_by_chapter.html`, the glossary CSV and JSON, `notes_by_page.json`, `pages_with_note_markers/`, the .md copy of the report, and the zip.
   - **Allowed types:** Word, PowerPoint, Excel, CSV, JSON, text, HTML, Markdown, ODT, PDF, images, video, audio, zip, TeX, VTT and a few others. **.rtf is rejected**, so use .docx for the report.
2. **Get the files into the page:** add a temporary `<input type=file webkitdirectory>` and ask the person to pick the working folder once (Chrome asks them to confirm). Copy the selected files from the page variable, then remove the input.
3. **API** (same origin, credentials included):
   - Create a folder: `POST /api/v1/project/<ID>/files/folder` `{name, parentID}` (root = "").
   - List a folder: `GET /api/v1/project/<ID>/files/content/<folderID>` (returns `fileID`, `storageType`, `access`).
   - Upload: `POST /api/v1/project/<ID>/files` as FormData with `parentID` plus `files` (up to 20 per call).
   - Move: `PUT …/files/<fileID>/move` `{newParent}`.
   - Change access: `PUT …/files/<fileID>/access` `{newAccess}`.
   - Replace a file in place (e.g. after updating the report): `PUT …/files/<fileID>` as FormData with `files`. This keeps its location and access and increments its `version`. Whenever the report changes, update the .md and .docx in the working folder **and** replace both copies in Assets.
   - In the Upload dialog itself, setting the input twice queues duplicates: check the list before clicking Upload Files.
4. **Access stays "Project Team Members" (`team`)**; never make assets public. New **folders default to `public`**: set every new folder to `team` and verify that every file and folder reads `team`.
5. **Tasks** (bottom of the project page): one parent task per chapter that has review items, plus a book-wide parent. Each review item becomes a subtask with a short title and a Markdown description that gives the details.
   - **The book-wide parent's first subtask is always `01 – Review the harvest report (Assets)`.** It names the report file and says it's at the top level of the project's Assets, with a link to the project page. Private (team-only) assets have no permanent link, so don't try to link the file itself.
   - **Report only, no tasks:** alt text Claude wrote, title spelling decisions settled by frequency, box relabeling and placement decisions. These are in the harvest report, which the first task points to. A chapter with only report-level notes gets no chapter task.
   - **Order of the book.** Conductor sorts tasks and subtasks alphabetically, so prefix every title with a two-digit number:
     - Parents: `00 – Harvest review: book-wide follow-ups`, then `01 – Harvest review: Chapter 1`, `02 – Harvest review: Chapter 2` and so on (skip chapters with no items, but keep the chapter's own number).
     - Subtasks, numbered within their parent in book order: `01 – 3: chapter page – heading typo`, `02 – 3.1: attribution check`, and so on. The chapter page comes before its sections.
     - After the report task, book-wide subtasks go in order of where they first apply: front matter first, then the chapters, then back matter (e.g. Preface URL → checker issues → uncredited images → references → glossary). Renumber after adding or deleting any task.
   - **Every task that mentions a page links to it**, so the editor can go straight there. That includes chapter pages, front matter, back matter (Glossary) and every page in a list (e.g. raw-URL pages with their counts). Use permanent links, `https://<library>.libretexts.org/@go/page/<pageID>` (from the tree API). They survive renames and moves and contain no parentheses. Tools get their own link (e.g. the Glossary Manager). Parent descriptions link the chapter page.
   - Get task IDs with `GET /api/v1/project/tasks?projectID=<ID>`. Subtasks are nested in each parent's `subtasks`. Rename or edit with `PUT /api/v1/project/task` `{projectID, taskID, title, description}`; delete with `DELETE /api/v1/project/task` `{taskID}`.
   - **Tasks are for things an editor must check or fix on a page:** uncredited or ND-licensed images, possible missing images (empty shapes), possible typos kept as written, copy artifacts, permissions or trademark checks, checker issues left as written, and pending references/notes or glossary work.
   - API: `POST /api/v1/project/task` `{projectID, title, status: "available", description, parent}`; the response returns `taskID`.
6. Reload the project page and confirm the Assets layout and access levels and the file counts in each folder. Check that the task list reads in book order, and that every task naming a page has a working `@go/page` link (fetch a few to confirm).
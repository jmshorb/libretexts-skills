---
name: "libretexts-build-toc"
description: "Turn a whole-book document into a LibreTexts table of contents: find chapters and sections, check them against the book's own ToC, and build the draft in OER Remixer v3 for human review and save."
---

# Build a LibreTexts table of contents (ToC) from a book

Use this when someone gives you a whole book and wants its structure created as LibreTexts pages. **Supported sources: .docx (a Google Doc exported as .docx counts), HTML and Markdown.** PDF and EPUB are not supported yet: if that's all the person has, say so and ask for a .docx, HTML or Markdown version before building anything. This skill ends when the person has saved the Remixer tree. Filling the pages with content is the separate **libretexts-harvest-page** skill, one page at a time.

**Core rule: edit as little as possible.** Harvesting keeps the author's work as written. Use the author's headings exactly (words, capitalization, punctuation). Don't rephrase, "improve", or ask the person about wording. Settle discrepancies with evidence from the book itself (see Step 1).

## Step 1: Find the chapters and sections

1. **Extract the text and structure.** For .docx, use python-docx: paragraph text, style name, whether every run is bold, plus tables and images (`w:drawing` / `w:pict`) by position. For HTML, use the `<h1>`–`<h6>` tags; for Markdown, the `#` levels. Count words between candidate headings.
2. **Don't trust heading styles alone.** Authors often format headings as bold Normal text and use Heading 1–3 sporadically (sometimes on ordinary paragraphs). Treat short bold paragraphs as candidate headings too, and judge by content.
3. **Find the document's own table of contents** (usually near the front, after the preface or title page) and **always check your ToC against it**, entry by entry:
   - Report whether it's a real Word TOC field or typed text, and how deep it goes (chapters only, or sections too).
   - Mark each entry: matches the body heading / differs (show both) / missing from the body / in the body but missing from the ToC.
   - If it lists sections, use them as the section pages unless they're badly sized, and report any change.
4. **Settle discrepancies by frequency, without asking.** When the document ToC and the body headings disagree, or a word is spelled two ways ("Trauma-Informed" vs "Trauma Informed", "&" vs "and", "Perpetrators" vs "Abusers", "Munchausen" vs "Munchhausen", "Effects" vs "Affects"), count each form across the whole text (paragraphs + tables, case-insensitive) and use the more frequent one. Apply the same spelling inside section titles. Report a table of the counts.
5. **Define section pages.** Typical chapter pattern: intro + Learning Objectives, topic sections, "References Chapter N", "Suggested Further Reading". Group each chapter's topic headings (and their sub-headings) into section pages:
   - Merge topics under ~300 words into a neighbor. Split sections over ~2,500 words at a natural topic break.
   - **A merged page takes the first heading in its group, as written. A split page takes the heading at the split point.** Don't write composite titles. Note any title that now covers only part of its page, and leave it as written.
   - Report the word count for every page and every merge and split.
6. **Titles: only mechanical changes.** The Remixer adds numbers, so titles carry no `X.Y:` prefix. A colon inside a title becomes a dash. Drop a trailing ":" or ".". **No special characters**: drop ® ™ © and other non-ASCII marks, e.g. "40 Developmental Assets® for…" becomes "40 Developmental Assets for…". Keep the mark and any trademark credit in the page body. Parentheses and periods are fine (published URLs keep them); "?" and "," are dropped from URLs automatically. List each mechanical change.
7. **Flag, don't fix:** typos in headings, mis-styled headings, the book's stated license (e.g. CC BY-NC 4.0 rather than the CC BY-SA 4.0 default), and copied or trademarked material that may need permission or attribution checks.
8. **Present the proposed ToC** in the reply: front matter, then chapters with their sections and word counts, the ToC comparison table, the frequency table, and the flags.

## Step 2: Build the draft in OER Remixer v3 (don't save)

- The person supplies a Conductor **Project URL** (`https://commons.libretexts.org/projects/<ID>`) or just the **ID**. Projects aren't public, so work in **the person's Chrome** (Claude in Chrome). Check that the project title matches the book.
- On the project page, click **Open OER Remixer v3 (New)**. It opens `/projects/<ID>/remixer` in a new tab. Wait until both panels (Library on the left, Text on the right) have loaded.
- A new book's Text panel has `Front Matter`, a placeholder `1: First Chapter`, and `Back Matter`. **Rename the placeholder** to chapter 1 instead of leaving an empty extra chapter.
- **To add a chapter:** click the book title, then the **+ (Add)** button. "N: New Chapter" appears.
- **To add a section:** click the chapter, then **+**. "N.M: New Page" appears.
- Numbering is automatic: type titles **without** numbers.
- **To rename:** double-click the page name. The **Edit Page** dialog has a Title input (placeholder "Loading title...", which fills in asynchronously). Set the title and click the dialog's **Save**. That only updates the working tree, not the book.
- **Scripting the clicks in the page** (verified on a 12-chapter, 50-section book):
  - Tree nodes are `span.text-base` inside the Text panel's `[role=list]`.
  - The Add button is `button[aria-label="Add"]`.
  - Select a node by dispatching mousedown/mouseup/click, and open Edit Page with `dblclick`.
  - Set the title input with the native `HTMLInputElement` value setter plus `input`/`change` events, then click the dialog's Save. Wait for the dialog to close before the next page.
  - Work in batches of about 15 pages per script call (calls time out at about 45 s).
- **Check the tree:** list every label and confirm the expected number of chapters and sections, no "New Page" or "New Chapter" left, and no non-ASCII characters in any title.

## Step 3: Front matter

- Review everything before Chapter 1 in the source: preface, foreword, acknowledgments, about the author, about this book, dedication, license or copyright statements, how-to-use notes.
- Front Matter already has system pages: **TitlePage, InfoPage, Table of Contents, Licensing**. Don't add pages for the source's own title page or table of contents.
- **To add a page:** click **Front Matter**, then **+**. A "New Page" (no number) lands after Licensing. Rename it as above.
- **Then move it to match the source order.** Tree items can be dragged. Material that came before the source's ToC (preface, about the author, acknowledgments) goes **before** the system Table of Contents page.
- Use the source's headings as titles. Merge short sections (each under ~300 words) into one page named with both headings joined by "and", in source order (e.g. "Preface and About the Author", "Preface and Acknowledgments").

## Step 4: Back matter (appendices)

- Review everything after the last chapter's own material: appendices, supplementary resources, worksheets or handouts, answer keys, data tables. Also search the whole text for "Appendix" or "Appendices".
- **Skip glossaries, references and indexes** (handled separately).
- Back Matter already has system pages: **Index, Glossary, Detailed Licensing**. Add appendix pages under Back Matter with **+**, using the source's headings, in source order.
- If there are none, add nothing and report the evidence (what the book ends with; search results).

## Step 5: Human review and save

- **Never click "Save Changes" or "Save as Draft" yourself.** When the draft tree is complete, stop and ask the person to review it in the Remixer and click **Save Changes** themselves. Then ask them to say when the save is done.
- After the save, every page's **chain icon** next to its name in the Remixer links to the new page. Check that each node now has a library URL (e.g. `https://<library>.libretexts.org/Workbench/<Book>_<ID>/01:_<Chapter>/1.01:_<Section>`). Report anything odd for the review step, such as a front matter page with a numbered URL prefix.
## Step 6: Confirm the book's license (before any page is harvested)

- Find the license the book states (usually in the preface, copyright page or front matter, e.g. "CC BY-NC 4.0"). Also note any different licenses on parts of the content (e.g. CC BY-NC-ND images).
- **Recommend the book's own license and ask the person to confirm it** before harvesting starts. Say where in the book you found it. If the book states none, recommend the LibreTexts default (CC BY-SA 4.0) and say that the book doesn't state one.
- The confirmed license is applied to every page during harvesting (`license:<code>` + `licenseversion:<nn>` tags), including the book's root page.
- Training book 1: the Preface states "CC BY-NC 4.0 (2026)", so every page used CC BY-NC 4.0.

**This is where the ToC skill ends.** Content goes in with **libretexts-harvest-page** (or **libretexts-harvest-book** for every page).

## Open decisions to raise (don't guess)

- Where chapter intros and Learning Objectives go: the chapter page, or a separate X.1 Introduction page.
- Where each chapter's References and Suggested Further Reading go: an end-of-chapter page, or at the bottom of each section.

## Report format

```
Book: title, edition, author — N words, N chapters, N images, N tables
Source ToC: typed text | Word TOC field — depth (chapters only / sections)
ToC comparison: table (entry | document ToC | body heading | used | basis)
Frequency decisions: table (form A vs form B | counts | used)
Proposed ToC: front matter; each chapter with sections and word counts
Merges/splits: list with word counts; titles that cover only part of their page
Mechanical title changes: colons, trailing punctuation, removed special characters
Flags: heading typos, mis-styled headings, license, copied or trademarked material
Remixer: chapters N, sections N, front matter pages, back matter pages, leftovers 0, non-ASCII 0
Waiting on: human review and Save Changes
```
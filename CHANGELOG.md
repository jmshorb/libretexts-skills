# Changelog

Versions follow `plugins/libretexts-harvest/.claude-plugin/plugin.json`. Bump that number with every release, or installed copies won't update.

## libretexts-harvest 1.2.0

- `libretexts-harvest-page`: image licenses are separate from the page license. Each image is credited with its own license, author and file page; no license found goes under "Image licenses to check" instead of taking the page's license.
- Wikipedia and Wikimedia images are traced to their Commons file page through the Commons API (file name from the thumbnail, `extmetadata`, the returned `thumburl`, compared by eye).
- Broken images are never removed; hotlinks are uploaded; malformed URLs are fixed only when verified; replacements are the person's choice.
- Decorative images use `alt=" "`, never `alt=""` (LibreTexts shows an empty alt as the file name).
- Harvest report: new "Image licenses to check" and "Broken images" lines.

## libretexts-harvest 1.1.0

- New skill `libretexts-math-cleanup`: finds math that does not render (MathJax 4 audit with the site's config) and damage that still renders (pasted MathJax spans, lost digits and variables, `size 12{}` annotations), fixes it with the accessible house conventions (number+unit in one math pair, `{30°}`, `{2850°\textrm{C}}`), saves through the MindTouch API with read-back, and verifies on the live page and in a Conductor PDF. Scripts: `audit.mjs`, `scan.py`, `repair.py`, `conventions.py`, `mindtouch.js`.
- `libretexts-harvest-page`: math conventions for screen readers, the no-`{{` rule, a math check before placing a page and after saving, and a Math line in the harvest report.

## libretexts-harvest 1.0.0

First packaged release of three skills: `libretexts-build-toc`, `libretexts-harvest-page` and `libretexts-harvest-book`.

- Supported sources: .docx (including Google Docs exported as .docx), HTML and Markdown. PDF and EPUB are not supported yet.
- Glossary: back matter glossary offered for the whole book, built in the Glossary Manager.
- References and notes are set aside in the working folder and recorded as pending.

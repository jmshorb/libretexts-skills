# LibreTexts Harvesting and Editing Skills

A Claude Code plugin marketplace for semi-automated use of the remixer and libraries to either import material, revise material, or just build a table of contents.

NOTE: everything is strictly non-editing of content. Just formatting and layout. Tasks in the Conductor Project will be created to review any possible editing or accessibility concerns instead of correcting them. 

| Plugin | Skills | What it does |
|---|---|---|
| `libretexts-harvest` | `libretexts-build-toc`, `libretexts-harvest-page`, `libretexts-harvest-book`, `libretexts-math-cleanup` | Harvest a book or page into LibreTexts from .docx, HTML or Markdown; find and fix math that does not render or read aloud correctly |

## Install for Claude

```
/plugin marketplace add jmshorb/libretexts-skills
/plugin install libretexts-harvest@libretexts-skills
```

Get updates with `/plugin marketplace update libretexts-skills`.

## Releasing a new version

1. Edit the skills under `plugins/libretexts-harvest/skills/`.
2. Bump `version` in `plugins/libretexts-harvest/.claude-plugin/plugin.json` (patch: wording fixes; minor: new behavior; major: changed steps or inputs).
3. Add an entry to `CHANGELOG.md`.
4. Commit, then tag: `git tag libretexts-harvest-v<version>` and push with `--tags`.

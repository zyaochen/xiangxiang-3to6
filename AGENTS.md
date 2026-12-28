# AGENTS.md — `xiangxiang-3to6`

Part of the **Xiangxiang** static, zero-ad, offline-first family learning series (3–6y bilingual bedtime stories (120), English vocab cards (600), pictographs (200), and parent handbook). Full cross-repo guide: `https://github.com/zyaochen/xiangxiang/blob/main/CONTRIBUTING.md`.

## Hard Rules
- **Workflow**: Work on a feature branch (or fork) and open a PR to `main`. Never push directly to `main`, force-push, or self-merge.
- **SSOT pipeline**: Never hand-edit generated `book/*.md`, `playground/data.js`, or generated SVGs. Edit `data/*.json` and `tools/`, then run `python3 tools/sync_data.py` (and `python3 tools/build_figures.py` when changing illustrations).
- **Child-appropriate (ages 3–6)**: Warm, concise, anxiety-free Chinese copy; bright, clear full-bleed visuals; no scary or adult content.
- **Media licensing**: External images/audio must be original, `CC0`, `Public Domain`, or compatible open license (`CC BY` / `CC BY-SA`), stored locally in-repo (no hotlinked CDNs), with `source_url`, `license`, `author`, and `sha256` recorded. If adding/updating voice clips, keep manifest and `playground/sw.js` cache version in sync.
- **Offline cache & privacy**: Bump cache version in `playground/sw.js` when static assets change. Zero analytics, ads, accounts, or local path leaks.
- **Clean commits**: Conventional Commits (English); minimal scoped diffs.

## Required Checks Before Opening a PR
```bash
ruff check tools docs-site && ruff format --check tools docs-site
python3 -m unittest discover -s tools
python3 -m unittest discover -s docs-site
node --check playground/curriculum.js && node --check playground/stories.js && node --check playground/vocab.js && node --check playground/hanzi.js && node --check playground/app.js && node --check playground/sw.js
python3 tools/build_figures.py --check
python3 tools/sync_data.py --check
python3 tools/check_book.py --all
mkdocs build --strict
```

## PR Delivery
- Fill out `.github/pull_request_template.md` completely.
- For visual/UI/media changes, preview in a browser (desktop + tablet/mobile) and attach Before/After screenshots.
- Stop and ask if requirements, age-appropriateness, or media licensing are unclear.

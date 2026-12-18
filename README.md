# Industrial Society, Checked: static data page

A static page that reproduces the text of a 1995 manuscript paragraph by paragraph and sets next to it
the check of 151 of its claims against data. Output: `docs/` (plain HTML, CSS, one small script, one open-licence font).
The page is a hidden draft: every page carries `noindex, nofollow`, `docs/robots.txt` disallows everything,
and there is no sitemap and no analytics.

## Layout

- `docs/index.html`: assessment, Figure 1, filters, the 151 claims in full, summary of findings, method, sources.
- `docs/text/part-N.html`: the manuscript, split in parts (the program splits it so that no page passes about 250 KB).
- `docs/assets/`: stylesheet, script, fonts (Source Serif 4, SIL Open Font License 1.1, licence file included).
- `src/`: the generator. `strings.json` holds every public wording (title, labels, fixed sentences).

## Regenerate

Python 3.9 or later; no packages needed to build.

    cd src
    python -X utf8 build.py        # writes ../docs and prints the file sizes
    python -X utf8 check.py        # needs the lxml package: counts, text, anchors, links, sizes

The generator reads its data (read-only) from the sibling folder `../../passo6`
(`testo/`, `dati/claims_en.json`, and `serie/series.json` if present). Set `SITE_DATA_DIR` to use another folder.
Counts on the page are computed from the claim records. Charts are drawn only for series marked `coherent: true`.

Optional: `shots.py` takes the screenshots in `verifica/` (needs Playwright with Chromium).

## Checks

HTML is validated with `npx html-validate "docs/**/*.html"` (configuration in `.htmlvalidate.json`);
the workflow in `.github/workflows/validate.yml` runs it on every push.

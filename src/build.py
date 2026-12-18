"""Builds the static site into ../docs from the data in ../../passo6.

SOURCE: text, claim records and series are read (read-only) from the project folder passo6:
        testo/paragraphs.json, sections.json, notes.json, anchors.json, VARIANTI.md,
        dati/claims_en.json, serie/series.json (optional).
METHOD: every count on the page is computed from the claim records (model.py); every public
        wording comes from strings.json; figures are drawn as SVG by svgfig.py; pages.py writes
        the HTML. Nothing in docs/ is edited by hand: run this program again after any change.
RUN:    python -X utf8 build.py        (from the folder src; Python 3.9 or later, no packages needed)
Set SITE_DATA_DIR to read the data from another folder; SITE_SERIES_FILE to use another series file.
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M      # noqa: E402
import pages as P      # noqa: E402

DOCS = os.path.normpath(os.path.join(HERE, '..', 'docs'))
LIMIT = 1_700_000


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def main():
    with open(os.path.join(HERE, 'strings.json'), encoding='utf-8') as f:
        S = json.load(f)
    m = M.load()
    # clean the output folder (only generated files live there)
    if os.path.isdir(DOCS):
        shutil.rmtree(DOCS)
    os.makedirs(DOCS)
    parts = P.make_parts(m, S)
    write(os.path.join(DOCS, 'index.html'), P.index_page(m, S, parts))
    for k in range(1, len(parts) + 1):
        write(os.path.join(DOCS, 'text', 'part-%d.html' % k), P.text_page(m, S, parts, k))
    # static files
    os.makedirs(os.path.join(DOCS, 'assets'), exist_ok=True)
    for name in ('style.css', 'app.js'):
        shutil.copy(os.path.join(HERE, 'static', name), os.path.join(DOCS, 'assets', name))
    fonts = os.path.join(DOCS, 'assets', 'fonts')
    os.makedirs(fonts, exist_ok=True)
    for fn in os.listdir(os.path.join(HERE, 'fonts')):
        src = os.path.join(HERE, 'fonts', fn)
        dst = os.path.join(fonts, 'OFL.txt' if fn.upper().startswith('OFL') else fn)
        shutil.copy(src, dst)
    write(os.path.join(DOCS, 'robots.txt'), 'User-agent: *\nDisallow: /\n')
    # sizes
    total = 0
    for dp, _, fs in os.walk(DOCS):
        for fn in fs:
            sz = os.path.getsize(os.path.join(dp, fn))
            total += sz
            print('%9d  %s' % (sz, os.path.relpath(os.path.join(dp, fn), DOCS)))
    print('total %d bytes' % total)
    size = os.path.getsize(os.path.join(DOCS, 'index.html'))
    if size > LIMIT:
        print('WARNING: index.html is %d bytes, over %d: split the manuscript into pages' % (size, LIMIT))
    if any(os.path.getsize(os.path.join(dp, fn)) > 2_000_000 for dp, _, fs in os.walk(DOCS) for fn in fs):
        print('ERROR: a file is over 2 MB')
        sys.exit(1)


if __name__ == '__main__':
    main()

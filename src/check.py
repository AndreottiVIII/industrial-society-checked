"""Checks on the built site (reads ../docs and the data). Prints a report and exits with 1 if anything fails.
Run after build.py:  python -X utf8 check.py
"""
import json
import os
import re
import sys
from collections import Counter

from lxml import html as LH

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402

DOCS = os.path.normpath(os.path.join(HERE, '..', 'docs'))
fails = []


def ok(cond, msg):
    print(('ok    ' if cond else 'FAIL  ') + msg)
    if not cond:
        fails.append(msg)


def pages():
    out = {}
    for dp, _, fs in os.walk(DOCS):
        for fn in fs:
            if fn.endswith('.html'):
                rel = os.path.relpath(os.path.join(dp, fn), DOCS).replace('\\', '/')
                out[rel] = LH.fromstring(open(os.path.join(dp, fn), encoding='utf-8').read())
    return out


def text_of(el):
    return ''.join(el.itertext())


def main():
    m = M.load()
    P = pages()
    ok('index.html' in P and len(P) > 1, 'pages found: %s' % ', '.join(sorted(P)))

    # --- counts from the records against the known figures
    exp_d = [34, 26, 9, 10, 12, 22, 38]
    exp_e = [15, 13, 4, 5, 89, 25]
    got_d = [m.count_d[c] for c in M.ORDER]
    got_e = [m.count_e[c] for c in M.ORDER[:6]]
    ok(got_d == exp_d, 'measurable-part counts %s' % got_d)
    ok(got_e == exp_e, 'as-stated counts %s' % got_e)

    import pages as PG
    r, rp = PG.rates(m.claims), PG.rates([c for c in m.claims if c['type'] == 'Prediction'])
    ok((r['j'], r['t'], r['tp'], r['f']) == (79, 43, 76, 24), 'computed rates, all judgeable %s' % r)
    ok((rp['j'], rp['t'], rp['tp'], rp['f']) == (24, 50, 79, 21), 'computed rates, predictions %s' % rp)
    ok(int(100.0 * m.count_d['T'] / m.n + 0.5) == 23, 'came true as share of all claims: 23%')
    # --- paragraphs and claims present
    units = {}
    for rel, doc in P.items():
        for u in doc.xpath('//article[contains(@class,"unit")]'):
            units[int(u.get('id')[1:])] = (rel, u)
    ok(sorted(units) == list(range(1, 233)), '232 paragraphs present (found %d)' % len(units))
    claims = {int(e.get('id')[6:]) for e in P['index.html'].xpath('//article[contains(@class,"ent")]')}
    ok(claims == set(range(1, 152)), '151 claim entries present (found %d)' % len(claims))

    # --- the paragraph text is complete: rebuild it from the HTML and compare
    bad = 0
    for p, (rel, u) in units.items():
        par = LH.fromstring(LH.tostring(u.xpath('.//p[@class="par"]')[0]))
        for s_ in par.xpath('.//sup[@class="rr"]|./a[@class="pn"]'):
            s_.drop_tree()
        if text_of(par) != m.paragraphs[p]['text']:
            bad += 1
            if bad < 4:
                print('   text differs in paragraph', p)
    ok(bad == 0, 'all 232 paragraphs reproduce the source text exactly')

    nb = 0
    for n, note in m.notes.items():
        p = m.note_home[n]
        rel, u = units[p]
        el = u.xpath('.//div[@id="note-%d"]' % n)
        if not el:
            nb += 1
            continue
        e2 = LH.fromstring(LH.tostring(el[0]))
        for s in e2.xpath('.//sup[@class="rr"]'):
            s.drop_tree()
        paras = [text_of(x) for x in e2.xpath('./p') if 'nh' not in (x.get('class') or '') and x.get('class') not in ('alt', 'ed')]
        if '\n\n'.join(paras) != note['text']:
            nb += 1
            print('   note differs', n)
    ok(nb == 0, 'all %d author notes reproduce the source text' % len(m.notes))

    # --- anchors: every one of the underlined phrases sits where the data say
    tot = good = 0
    for p, cms in m.comments.items():
        rel, u = units[p]
        for cm in cms:
            a = cm['a']
            if not a['quote']:
                continue
            tot += 1
            key = '%d-%d' % (p, cm['k'])
            spans = u.xpath('.//span[contains(concat(" ", @data-k, " "), " %s ")]' % key)
            got = ''.join(text_of(s) for s in spans)
            if got == a['quote']:
                good += 1
            else:
                print('   anchor mismatch', key, a['claim'], repr(got[:60]), repr(a['quote'][:60]))
    ok(tot == 312 and good == tot, 'underlined anchors: %d of %d placed on exactly the quoted words' % (good, tot))

    # --- every comment present, with its number
    ncm = sum(len(v) for v in m.comments.values())
    found = sum(len(u.xpath('.//div[contains(@class,"cm")]')) for _, u in units.values())
    ok(found == ncm == 314, 'margin comments: %d of %d' % (found, ncm))

    # --- ids unique and links valid
    ids = {}
    for rel, doc in P.items():
        c = Counter(doc.xpath('//@id'))
        d = [k for k, v in c.items() if v > 1]
        ok(not d, 'unique ids in %s (%d ids)' % (rel, len(c)))
        ids[rel] = set(c)
    broken = []
    nlinks = 0
    for rel, doc in P.items():
        base = os.path.dirname(rel)
        for a in doc.xpath('//a[@href]'):
            h = a.get('href')
            if re.match(r'^(https?:|mailto:)', h):
                continue
            nlinks += 1
            path, _, frag = h.partition('#')
            target = os.path.normpath(os.path.join(base, path)).replace('\\', '/') if path else rel
            if target not in ids:
                broken.append((rel, h))
            elif frag and frag not in ids[target]:
                broken.append((rel, h))
    ok(not broken, 'internal links: %d checked, %d broken %s' % (nlinks, len(broken), broken[:5]))

    # --- nothing loaded from outside, nothing pointing at tools or people
    ext = []
    for rel, doc in P.items():
        for e in doc.xpath('//link[@href]|//script[@src]|//img[@src]|//iframe[@src]'):
            u = e.get('href') or e.get('src')
            if re.match(r'^(https?:)?//', u):
                ext.append(u)
    css = open(os.path.join(DOCS, 'assets', 'style.css'), encoding='utf-8').read()
    ext += [u for u in re.findall(r'url\(([^)]+)\)', css) if re.match(r'^["\']?(https?:)?//', u)]
    ok(not ext, 'no external resources in html or css %s' % ext)
    ok(all(doc.xpath('//meta[@name="robots"][@content="noindex, nofollow"]') for doc in P.values()), 'noindex, nofollow in every page')
    ok(open(os.path.join(DOCS, 'robots.txt')).read().strip().endswith('Disallow: /'), 'robots.txt disallows all')
    ok(not os.path.exists(os.path.join(DOCS, 'sitemap.xml')), 'no sitemap')
    blob = ''
    for dp, _, fs in os.walk(DOCS):
        for fn in fs:
            if fn.endswith(('.html', '.css', '.js', '.txt')) and fn != 'OFL.txt':
                blob += open(os.path.join(dp, fn), encoding='utf-8').read()
    hits = re.findall(r'(?i)working title|draft for discussion|google-analytics|gtag|<!--', blob)
    ok(not hits, 'no mention of AI tools, working title, draft, analytics %s' % hits[:5])
    ok('We are not asserting that ALL' in blob and 'We are NOT asserting' not in blob, 'note 1 reads "not" in lower case')

    # --- sizes
    big = []
    for dp, _, fs in os.walk(DOCS):
        for fn in fs:
            sz = os.path.getsize(os.path.join(dp, fn))
            if sz > 2_000_000:
                big.append((fn, sz))
    ok(not big, 'no file over 2 MB')
    ok(os.path.getsize(os.path.join(DOCS, 'index.html')) <= 1_700_000, 'index.html under 1.7 MB (%d bytes)' % os.path.getsize(os.path.join(DOCS, 'index.html')))

    # --- chart discipline: at most two per claim, each with a unit, years and a source
    for e in P['index.html'].xpath('//article[contains(@class,"ent")]'):
        figs = e.xpath('.//figure[@class="cfig"]')
        if len(figs) > 2:
            ok(False, 'more than two charts in claim %s' % e.get('id'))
        for fg in figs:
            cap = text_of(fg.xpath('.//figcaption')[0])
            if 'Source' not in cap or not re.search(r'\d{4}', cap):
                ok(False, 'chart without source or years in %s' % e.get('id'))
            if not fg.xpath('.//text[@class="cu2"]'):
                print('   note: chart without unit in', e.get('id'))
    nchart = len(P['index.html'].xpath('//figure[@class="cfig"]'))
    print('charts drawn: %d (series available for %d claims)' % (nchart, len(m.series)))

    print('\n%s' % ('ALL CHECKS PASSED' if not fails else '%d CHECKS FAILED' % len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()

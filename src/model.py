"""Data model for the site: loads the text, the claim records and the optional series,
and computes every count shown on the page. Nothing is written by hand here: the counts
come from the records.

Read-only inputs (folder passo6):
  testo/paragraphs.json, sections.json, notes.json, anchors.json, VARIANTI.md
  dati/claims_en.json
  serie/series.json   (optional; may be missing or partial)
"""
import json
import os
import re
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, '..'))
DATA = os.environ.get('SITE_DATA_DIR') or os.path.normpath(os.path.join(HERE, '..', '..', 'passo6'))

# status words in the records -> one-letter codes used everywhere in the code
CODE = OrderedDict([
    ('CAME TRUE', 'T'), ('PARTLY', 'P'), ('DID NOT HAPPEN', 'N'), ('CONTRADICTED', 'X'),
    ('CANNOT BE CHECKED', 'C'), ('TOO EARLY', 'E'), ('NOTHING MEASURABLE', '0')])
ORDER = ['T', 'P', 'N', 'X', 'C', 'E', '0']

# corrections applied here, not in the data files: (kind, number, old, new)
CORRECTIONS = [('note', 1, 'We are NOT asserting', 'We are not asserting')]


def _load(rel):
    with open(os.path.join(DATA, rel), encoding='utf-8') as f:
        return json.load(f)


class Model:
    pass


def load():
    m = Model()
    m.paragraphs = {p['n']: p for p in _load('testo/paragraphs.json')}
    m.sections = _load('testo/sections.json')
    m.notes = {n['n']: n for n in _load('testo/notes.json')}
    anchors = _load('testo/anchors.json')
    claims = _load('dati/claims_en.json')

    # --- corrections on the text (and on the quotes that point into it)
    for kind, num, old, new in CORRECTIONS:
        if kind == 'note':
            n = m.notes[num]
            assert old in n['text'], 'correction target not found'
            n['text'] = n['text'].replace(old, new)
            for a in anchors:
                if a.get('note') == num and a.get('quote'):
                    a['quote'] = a['quote'].replace(old, new)

    # --- claims
    with open(os.path.join(HERE, 'strings.json'), encoding='utf-8') as f:
        SS = json.load(f)
    over = SS.get('claim_overrides', {})
    m.claims = []
    for c in claims:
        c = dict(c)
        # the data record may carry an exclusion flag and note; the page does not use them
        c.pop('excluded', None)
        c.pop('excluded_note', None)
        ov = over.get(c['id'], {})
        if 'measured' in ov:
            c['measured'] = ov['measured']
        if 'comment_drop' in ov:
            assert ov['comment_drop'] in c['comment']
            c['comment'] = c['comment'].replace(ov['comment_drop'], '')
        if 'comment_add' in ov:
            c['comment'] = c['comment'].rstrip() + ' ' + ov['comment_add']
        c['special'] = c['id'] == 'P016'
        c['num'] = int(c['id'][1:])
        c['d'] = CODE[c['data_status']]
        c['e'] = CODE[c['explanation_status']]
        m.claims.append(c)
    m.claims.sort(key=lambda c: c['num'])
    m.by_id = {c['id']: c for c in m.claims}
    m.by_num = {c['num']: c for c in m.claims}

    # --- which claims sit in which paragraph (for the figure)
    m.par_claims = {p: [] for p in m.paragraphs}
    for c in m.claims:
        for p in c['paragraphs']:
            m.par_claims[p].append(c)

    # --- sections
    m.sec_of = {}
    for i, s in enumerate(m.sections):
        s['idx'] = i + 1
        for p in range(s['from'], s['to'] + 1):
            m.sec_of[p] = s
    assert sorted(m.sec_of) == list(range(1, 233))

    # --- anchors grouped by unit (a paragraph together with the notes whose marker it carries)
    m.note_home = {n: v['ref_paragraph'] for n, v in m.notes.items()}
    m.unit_notes = defaultdict(list)
    for n in sorted(m.notes):
        m.unit_notes[m.note_home[n]].append(n)
    by_unit = defaultdict(list)
    for a in anchors:
        p = a['paragraph'] if a['paragraph'] else m.note_home[a['note']]
        by_unit[p].append(a)
    m.anchors = anchors
    m.comments = {}      # paragraph -> ordered list of comment dicts (numbered 1..k inside the unit)
    for p in m.paragraphs:
        lst = by_unit.get(p, [])
        par = sorted([a for a in lst if a['paragraph'] and a['quote']], key=lambda a: (a['start'], a['claim']))
        nul = sorted([a for a in lst if a['paragraph'] and not a['quote']], key=lambda a: a['claim'])
        note = sorted([a for a in lst if a['note']], key=lambda a: (a['note'], a['start'] or 0, a['claim']))
        seq = []
        for a in par + nul + note:
            seq.append({'k': len(seq) + 1, 'a': a, 'claim': m.by_id[a['claim']],
                        'where': ('note', a['note']) if a['note'] else ('par', p)})
        m.comments[p] = seq

    # --- series (optional)
    m.series = load_series()

    # --- counts
    m.n = len(m.claims)
    m.count_d = Counter(c['d'] for c in m.claims)
    m.count_e = Counter(c['e'] for c in m.claims)
    m.variants = read_variants()
    return m


# ---------------------------------------------------------------- series (tolerant reader)

def _num(v):
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _points(raw):
    pts = []
    if isinstance(raw, dict):
        raw = list(raw.items())
    for it in raw or []:
        if isinstance(it, dict):
            x = it.get('year', it.get('x', it.get('t', it.get('date'))))
            y = it.get('value', it.get('y', it.get('v')))
        elif isinstance(it, (list, tuple)) and len(it) >= 2:
            x, y = it[0], it[1]
        else:
            continue
        x, y = _num(x), _num(y)
        if x is not None and y is not None:
            pts.append((x, y))
    return sorted(pts)


def load_series():
    """Returns {claim number: [chart, ...]} with at most two charts per claim.
    A chart is {'title','unit','caption','source','series':[{'label','points'}]}.
    Only indicators whose record says coherent == true are used; coherent false or "unknown" give no chart."""
    path = os.environ.get('SITE_SERIES_FILE') or os.path.join(DATA, 'serie', 'series.json')
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding='utf-8') as f:
            raw = json.load(f)
    except (ValueError, OSError):
        return {}
    if isinstance(raw, dict):
        raw = raw.get('series') or raw.get('items') or list(raw.values())
    out = {}
    for it in raw:
        if not isinstance(it, dict) or it.get('coherent') is not True:
            continue
        mm = re.search(r'(\d+)', str(it.get('id', '')))
        if not mm:
            continue
        ser = []
        for s in it.get('series') or []:
            pts = _points(s.get('points'))
            if len(pts) >= 2:
                ser.append({'label': s.get('entity') or s.get('label') or '', 'points': pts})
        if not ser:
            continue
        lst = out.setdefault(int(mm.group(1)), [])
        if len(lst) < 2:
            lst.append({'title': it.get('indicator') or '', 'unit': it.get('unit') or '',
                        'caption': it.get('caption') or '', 'source': it.get('source_name') or '',
                        'series': ser})
    return out


# ---------------------------------------------------------------- text variants (numbers read from VARIANTI.md)

def read_variants():
    path = os.path.join(DATA, 'testo', 'VARIANTI.md')
    res = {'open': None, 'corrections': None}
    if not os.path.exists(path):
        return res
    t = open(path, encoding='utf-8').read()
    mm = re.search(r'^## 5\. Varianti di sostanza lasciate aperte \((\d+)\)', t, re.M)
    if mm:
        res['open'] = int(mm.group(1))
    mm = re.search(r'^## 4\. Correzioni fatte \((\d+)', t, re.M)
    if mm:
        res['corrections'] = int(mm.group(1))
    return res


# ---------------------------------------------------------------- counts used by the pages

def tally(claims, which):
    """Counter of state codes for a list of claims; which is 'd' or 'e'."""
    return Counter(c[which] for c in claims)


def hold(cnt):
    return cnt['T'] + cnt['P']


def fail(cnt):
    return cnt['N'] + cnt['X']


def section_rows(m):
    """For every section of the manuscript: the claims that touch it (a claim counts in every section it appears in)."""
    rows = []
    for s in m.sections:
        ids = OrderedDict()
        for p in range(s['from'], s['to'] + 1):
            for c in m.par_claims[p]:
                ids[c['id']] = c
        rows.append((s, list(ids.values())))
    return rows


def group_rows(m, key, order=None):
    g = defaultdict(list)
    for c in m.claims:
        g[c[key]].append(c)
    keys = order or sorted(g, key=lambda k: (-len(g[k]), k))
    return [(k, g[k]) for k in keys]

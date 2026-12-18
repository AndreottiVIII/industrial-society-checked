"""HTML for each part of the page. All public wording comes from strings.json (S)."""
import json
import re
from html import escape

import model as M
import svgfig as F

ORDER = M.ORDER
NUM_MARK = re.compile(r'\[(\d+)\]')


def esc(s):
    return escape(s or '', quote=True)


class Ctx:
    """Where links point. cur is None on the index page, or the number of the text part being written."""

    def __init__(self, m, part_of_sec, cur=None):
        self.m, self.cur = m, cur
        self.part_of_sec = part_of_sec          # section index -> part number
        self.root = '' if cur is None else '../'

    def _page(self, k):
        return '' if self.cur == k else '%stext/part-%d.html' % (self.root, k)

    def part_of(self, p):
        return self.part_of_sec[self.m.sec_of[p]['idx']]

    def p(self, n):
        return '%s#p%d' % (self._page(self.part_of(n)), n)

    def sec(self, idx):
        return '%s#sec-%d' % (self._page(self.part_of_sec[idx]), idx)

    def note(self, n):
        return '%s#note-%d' % (self._page(self.part_of(self.m.note_home[n])), n)

    def claim(self, num):
        return '%s#claim-%d' % ('' if self.cur is None else '../index.html', num)

    def home(self, frag):
        return '%s#%s' % ('' if self.cur is None else '../index.html', frag)


def state_word(S, code, cls=True):
    return '<span class="v %s">%s</span>' % (code, esc(S['states'][code]))


def plist(nums, ctx):
    """'134, 150 and 161' with each number linking to its paragraph."""
    items = ['<a href="%s">%d</a>' % (ctx.p(p), p) for p in nums]
    if len(items) == 1:
        return items[0]
    return ', '.join(items[:-1]) + ' and ' + items[-1]


# ---------------------------------------------------------------- text of a paragraph or note

def _marker_html(seg, ctx):
    return NUM_MARK.sub(lambda mm: '<sup class="nr"><a href="%s" aria-label="Note %s">[%s]</a></sup>' % (ctx.note(int(mm.group(1))), mm.group(1), mm.group(1)), esc(seg).replace('&#x27;', "'"))


def render_text(raw, items, unit, ctx):
    """items: [(k, start, end)] anchors that fall inside raw. Underlines the phrases and adds the red numbers."""
    for mm in NUM_MARK.finditer(raw):
        for k, s, e in items:
            assert not (s < mm.end() and e > mm.start() and not (s <= mm.start() and e >= mm.end())), 'anchor cuts a note marker'
    cuts = sorted({0, len(raw)} | {s for k, s, e in items} | {e for k, s, e in items})
    out = []
    for a, b in zip(cuts, cuts[1:]):
        seg = _marker_html(raw[a:b], ctx)
        active = [k for k, s, e in items if s <= a and b <= e]
        if active:
            seg = '<span class="mk" data-k="%s">%s</span>' % (' '.join('%d-%d' % (unit, k) for k in active), seg)
        out.append(seg)
        ends = [k for k, s, e in items if e == b]
        if ends:
            out.append('<sup class="rr">%s</sup>' % ','.join(str(k) for k in ends))
    return ''.join(out)


def where_phrase(m, a):
    if a['note']:
        return 'note %d' % a['note']
    return 'paragraph %d' % a['paragraph']


# ---------------------------------------------------------------- margin comments

def comment_html(m, S, ctx, p, cm):
    c, a, k = cm['claim'], cm['a'], cm['k']
    paras = ', '.join(str(x) for x in c['paragraphs'])
    ref = '<a href="%s">%s</a> · %s' % (ctx.claim(c['num']), esc(S['comment_claim'].format(n=c['num'])), esc(S['comment_paras'].format(list=paras)))
    if cm['where'][0] == 'note':
        ref += ' · ' + esc(S['comment_prefix_note'].format(n=cm['where'][1]))
    unl = ''
    if not a['quote']:
        unl = '<div class="un">%s%s</div>' % (esc(S['comment_unlinked']), esc(a.get('comment') or ''))
    kf = '<div class="ev">%s</div>' % esc(c['key_figure']) if c.get('key_figure') else ''
    return (
        '<div class="cm" id="c%d-%d" data-k="%d-%d" data-claim="%d">'
        '<div class="h"><b class="no">%d</b><span class="ref">%s</span></div>'
        '<div class="st">%s</div>'
        '<div class="two"><div>%s<br>%s</div><div>%s<br>%s</div></div>%s%s'
        '</div>'
    ) % (p, k, p, k, c['num'], k, ref, esc(c['claim']),
         esc(S['out1']), state_word(S, c['d']), esc(S['out2']), state_word(S, c['e']), kf, unl)


# ---------------------------------------------------------------- manuscript

def note_html(m, S, ctx, n, unit_p):
    note = m.notes[n]
    items = [(cm['k'], cm['a']['start'], cm['a']['end']) for cm in m.comments[unit_p]
             if cm['where'] == ('note', n) and cm['a']['quote']]
    paras = note['text'].split('\n\n')
    # offsets refer to the whole text of the note, so mark it as one string, then split at the breaks
    marked = render_text(note['text'], items, unit_p, ctx)
    body = ''.join('<p>%s</p>' % x for x in marked.split('\n\n'))
    extra = ''
    if note.get('alternative_text'):
        extra += '<p class="alt"><i>%s</i> %s</p>' % (esc(S['note_alt']), esc(note['alternative_text']))
    if note.get('editorial_note'):
        extra += '<p class="ed"><i>%s</i> %s</p>' % (esc(S['note_editorial']), esc(note['editorial_note']))
    return ('<div class="note" id="note-%d"><p class="nh"><b>%s</b></p>%s%s</div>'
            % (n, esc(S['note_word'].format(n=n)), body, extra))


def unit_html(m, S, ctx, p):
    par = m.paragraphs[p]
    cms = m.comments[p]
    items = [(cm['k'], cm['a']['start'], cm['a']['end']) for cm in cms if cm['where'] == ('par', p) and cm['a']['quote']]
    assert all(par['text'][s:e] for k, s, e in items)
    text = render_text(par['text'], items, p, ctx)
    notes = ''.join(note_html(m, S, ctx, n, p) for n in m.unit_notes.get(p, []))
    cards = ''.join(comment_html(m, S, ctx, p, cm) for cm in cms)
    nocm = '' if cms else ' nocm'
    return (
        '<article class="unit%s" id="p%d" aria-label="%s">'
        '<div class="tx"><p class="par"><a class="pn" href="#p%d"><span class="pw">%s </span>%d</a>%s</p>%s</div>'
        '<div class="mg">%s</div></article>'
    ) % (nocm, p, esc('%s %d' % (S['par_word'], p)), p, esc(S['par_word']), p, text, notes, cards)


def section_head_phone(m, S, ctx, s):
    return ('<div class="sh" data-a="%d" data-b="%d"><div class="t"><span>%s</span><span class="it">%s</span><a href="%s">%s</a></div>'
            '<div class="s"><span>%s</span><span class="where it"></span></div>%s</div>'
            % (s['from'], s['to'], esc(S['run_short']), esc(S['sec_head_this']), ctx.home('seclist'), esc(S['sec_head_contents']),
               esc(s['title']), F.section_line(m, S, ctx, s)))


def section_html(m, S, ctx, s):
    a, b = s['from'], s['to']
    out = ['<section class="sec" id="sec-%d" aria-labelledby="h-sec-%d">' % (s['idx'], s['idx'])]
    out.append(section_head_phone(m, S, ctx, s))
    out.append('<h3 id="h-sec-%d">%s <span class="range">%s</span></h3>'
               % (s['idx'], esc(s['title']), esc('¶ %d–%d' % (a, b) if b > a else '¶ %d' % a)))
    for p in range(a, b + 1):
        out.append(unit_html(m, S, ctx, p))
    out.append('</section>')
    return ''.join(out)


def make_parts(m, S, cap=150000):
    """Groups of consecutive sections, each rendering to about `cap` bytes."""
    probe = Ctx(m, {s['idx']: 1 for s in m.sections}, 1)
    parts, cur, size = [], [], 0
    for s in m.sections:
        n = len(section_html(m, S, probe, s).encode('utf-8'))
        if cur and size + n > cap:
            parts.append(cur)
            cur, size = [], 0
        cur.append(s)
        size += n
    parts.append(cur)
    return parts


def part_title(S, part):
    a, b = part[0], part[-1]
    return S['part_title'].format(a=a['from'], b=b['to'])


def manuscript_html(m, S, ctx, parts):
    """On the index page: the entry to the manuscript, one line per part."""
    out = ['<section id="manuscript" class="ms-entry" aria-labelledby="h-manuscript"><div class="wrap"><h2 id="h-manuscript"><span class="n">2</span>%s</h2><p class="intro">%s</p><ol class="parts">'
           % (esc(S['nav'][1][1]), esc(S['ms_intro']))]
    for k, part in enumerate(parts, 1):
        names = '; '.join(s['title'] for s in part)
        out.append('<li><a href="text/part-%d.html"><b>%s</b></a><span class="pn2">%s</span></li>'
                   % (k, esc(S['part_label'].format(k=k, a=part[0]['from'], b=part[-1]['to'])), esc(names)))
    out.append('</ol></div></section>')
    return ''.join(out)


def text_page(m, S, parts, k):
    part = parts[k - 1]
    part_of = {s['idx']: i for i, pt in enumerate(parts, 1) for s in pt}
    ctx = Ctx(m, part_of, k)
    title = '%s · %s' % (S['part_label'].format(k=k, a=part[0]['from'], b=part[-1]['to']), S['title'])
    prev = ('<a href="part-%d.html">&larr; %s</a>' % (k - 1, esc(S['part_label'].format(k=k - 1, a=parts[k - 2][0]['from'], b=parts[k - 2][-1]['to'])))) if k > 1 else '<span></span>'
    nxt = ('<a href="part-%d.html">%s &rarr;</a>' % (k + 1, esc(S['part_label'].format(k=k + 1, a=parts[k][0]['from'], b=parts[k][-1]['to'])))) if k < len(parts) else '<span></span>'
    body = ['<section id="manuscript" class="ms" aria-labelledby="h-manuscript">',
            '<div class="wrap"><h1 class="ph1" id="h-manuscript">%s</h1><p class="intro">%s</p><nav class="pnav" aria-label="%s">%s<a href="../index.html#manuscript">%s</a>%s</nav></div>'
            % (esc(S['part_label'].format(k=k, a=part[0]['from'], b=part[-1]['to'])), esc(S['ms_intro']), esc(S['part_nav_aria']), prev, esc(S['back_report']), nxt),
            '<div class="idx" id="idx"><div class="idx-in"><div class="idx-h"><span class="sc">%s</span><span class="it idx-where" id="idx-where"></span></div>%s</div></div>'
            % (esc(S['ms_index_label']), F.figure_index(m, S, ctx)),
            '<div class="wrap ms-body">']
    for s in part:
        body.append(section_html(m, S, ctx, s))
    body.append('</div><div class="wrap"><nav class="pnav" aria-label="%s">%s<a href="../index.html#manuscript">%s</a>%s</nav></div></section>'
                % (esc(S['part_nav_aria_end']), prev, esc(S['back_report']), nxt))
    return shell(m, S, ctx, title, ''.join(body))


# ---------------------------------------------------------------- opening

def opening_html(m, S, fig_svg):
    n = m.n
    hold = M.hold(m.count_d)
    fail = M.fail(m.count_d)
    untest = m.count_e['C']
    out = []
    out.append('<section id="assessment" aria-labelledby="h1">')
    out.append('<div class="wrap open"><div class="ttl"><p class="kick sc">%s</p><h1 id="h1">%s</h1></div>'
               '<aside class="note-r"><b class="sc">%s</b> %s</aside></div>'
               % (esc(S['kicker']), esc(S['h1']), esc(S['note_label']), esc(S['note_text'])))
    out.append('<div class="wrap"><div class="assess"><h2 class="lab sc">%s</h2><p class="verdict">%s</p></div>'
               '<p class="fl sc">%s</p></div>' % (esc(S['assess_label']),
                                                 S['assess_html'].format(hold=hold, fail=fail, n=n, untestable=untest), esc(S['fig_label'])))
    out.append('<figure class="fig">')
    out.append('<div class="fig-wide">%s</div>' % fig_svg)
    out.append('<figcaption class="wrap capt">%s<div class="key">%s</div></figcaption></figure>' % (S['fig1_caption'], legend_html(S)))
    out.append('</section>')
    return ''.join(out)


def legend_html(S):
    sw = {
        'T': '<i class="sw T"></i>', 'P': '<i class="sw P"></i>', 'N': '<i class="sw N"></i>',
        'X': '<i class="sw X"></i>', 'C': '<i class="sw C"></i>', 'E': '<i class="sw E"></i>'}
    items = ''.join('<span>%s%s</span>' % (sw[c], esc(S['states'][c])) for c in 'TPNXCE')
    return items + '<span class="muted">%s</span>' % esc(S['legend_none'])


def seclist_html(m, S, ctx):
    out = ['<details class="seclist wrap" id="seclist" open><summary>%s</summary><p class="hint">%s</p><ol>' % (esc(S['sec_list_title']), esc(S['sec_list_hint']))]
    rows = M.section_rows(m)
    for s, cl in rows:
        a, b = s['from'], s['to']
        rng = '%d–%d' % (a, b) if b > a else str(a)
        cnt = S['sec_list_claims'].format(k=len(cl)) if cl else S['sec_list_none']
        out.append('<li><details><summary><span class="sn"><b>%s</b><span class="sr">%s · %s</span></span><span class="sl">%s</span></summary>'
                   % (esc(s['title']), esc(rng), esc(cnt), F.section_line(m, S, ctx, s, with_frame=False, pitch=12, tw=8, H=4, link=False)))
        out.append('<p class="go"><a href="%s">%s</a></p><ol class="pl">' % (ctx.sec(s['idx']), esc(S['sec_list_open'])))
        for p in range(a, b + 1):
            first = re.split(r'(?<=[.!?])\s', m.paragraphs[p]['text'], 1)[0]
            first = first if len(first) <= 90 else first[:88].rsplit(' ', 1)[0] + '…'
            out.append('<li><a href="%s"><span class="pnum">%d</span><span class="pf">%s</span>%s</a></li>' % (ctx.p(p), p, esc(first), F.mini_marks(m, p)))
        out.append('</ol></details></li>')
    out.append('</ol></details>')
    return ''.join(out)


def filters_html(S):
    return '<div class="wrap"><div class="filters" id="filters" role="group" aria-label="%s" hidden></div></div>' % esc(S['filter_legend'])


# ---------------------------------------------------------------- claims in full

def short_quote(q, n=330):
    if len(q) <= n:
        return q
    return q[:n].rsplit(' ', 1)[0] + ' …'


def entry_html(m, S, ctx, c, fig_no):
    """fig_no is a one-element list: the number of the next figure."""
    main = next(a for a in m.anchors if a['claim'] == c['id'] and a['main'])
    if main['note']:
        home = m.note_home[main['note']]
        where = 'note %d (paragraph %d)' % (main['note'], home)
        home_par = home
    else:
        where = 'paragraph %d' % main['paragraph']
        home_par = main['paragraph']
    out = ['<article class="ent" id="claim-%d" data-claim="%d" aria-labelledby="h-claim-%d">' % (c['num'], c['num'], c['num'])]
    out.append('<header><p class="kick sc">%s · %s · %s</p><h3 id="h-claim-%d">%s</h3>'
               % (esc(S['claim_word'].format(n=c['num'])), esc(S['type_words'][c['type']]), esc(c['theme']), c['num'], esc(c['claim'])))
    out.append('<p class="stated">%s %s</p></header>' % (S['claim_stated'].format(list=('paragraph ' if len(c['paragraphs']) == 1 else 'paragraphs ') + plist(c['paragraphs'], ctx)),
                                                         esc(S['claim_strength'].format(s=c['strength']))))
    ser = m.series.get(c['num'])
    out.append('<div class="ecols%s"><div class="etext">' % (' hasfig' if ser else ''))
    if main['quote']:
        out.append('<blockquote class="from"><span>%s</span> “%s” <a class="ctx" href="%s" aria-label="Read in context">&rarr;</a></blockquote>'
                   % (esc(S['claim_from'].format(where=where)), esc(short_quote(main['quote'])), ctx.p(home_par)))
    out.append('<div class="outs"><div><p class="lab sc">%s</p><p class="sub">%s</p><p class="big">%s</p></div>'
               '<div><p class="lab sc">%s</p><p class="sub">%s</p><p class="big">%s</p></div></div>'
               % (esc(S['out1']), esc(S['out1_sub']), state_word(S, c['d']), esc(S['out2']), esc(S['out2_sub']), state_word(S, c['e'])))
    if c.get('special'):
        out.append('<p class="exn">%s</p>' % esc(S['special_note']))
    for key, lab in (('measured', 'claim_measured'), ('not_measured', 'claim_not_measured'), ('key_figure', 'claim_key')):
        if c.get(key):
            out.append('<p><b>%s</b> %s</p>' % (esc(S[lab]), esc(c[key])))
    if c.get('comment'):
        out.append('<p class="cmt">%s</p>' % esc(c['comment']))
    if c.get('critic'):
        crit = re.sub(r'^A critic would say:\s*', '', c['critic'])
        crit = crit[:1].upper() + crit[1:]
        out.append('<div class="critic"><p class="lab sc">%s</p><p>%s</p></div>' % (esc(S['claim_critic']), esc(crit)))
    others = [o for o in m.par_claims[home_par] if o['id'] != c['id']]
    if others:
        out.append('<div class="others"><p class="lab sc">%s</p><ul>' % esc(S['claim_others'].format(p=home_par)))
        for o in others:
            out.append('<li><a href="#claim-%d"><b>%d</b> %s</a> <span class="pair">%s · %s</span></li>'
                       % (o['num'], o['num'], esc(o['claim']), state_word(S, o['d']), state_word(S, o['e'])))
        out.append('</ul></div>')
    out.append('<p class="meta"><b>%s.</b> %s</p>' % (esc(S['claim_countries']), esc(', '.join(c['countries'])) if c['countries'] else esc(S['claim_none'])))
    if c.get('sources'):
        out.append('<p class="srcs"><b>%s.</b> %s</p>' % (esc(S['claim_sources']), '; '.join(src_link(s) for s in c['sources'])))
    out.append('</div>')
    if ser:
        out.append('<div class="cfigs">')
        for spec in ser:
            spec = dict(spec)
            spec['aria'] = S['chart_aria'].format(c=c['num'])
            cap = S['chart_caption'].format(n=fig_no[0], caption=esc(spec['caption'] or S['chart_default_caption'].format(c=c['num'])))
            if spec['source'] and 'Source' not in spec['caption']:
                cap += ' ' + esc(S['chart_source'].format(source=spec['source']))
            fig_no[0] += 1
            out.append('<figure class="cfig">%s<figcaption>%s</figcaption></figure>' % (F.chart(spec, S) + F.chart_narrow(spec, S), cap))
        out.append('</div>')
    out.append('</div></article>')
    return ''.join(out)


def src_link(s):
    if s.get('url'):
        return '<a href="%s" rel="noopener noreferrer" referrerpolicy="no-referrer">%s</a>' % (esc(s['url']), esc(s['name']))
    return esc(s['name'])


def claims_html(m, S, ctx):
    out = ['<section id="claims" aria-labelledby="h-claims"><div class="wrap"><h2 id="h-claims"><span class="n">3</span>%s</h2><p class="intro">%s</p>'
           '<p class="fstat" id="fstat" aria-live="polite" hidden></p>' % (esc(S['claims_h']), esc(S['claims_intro']))]
    fig_no = [2]
    for c in m.claims:
        out.append(entry_html(m, S, ctx, c, fig_no))
    out.append('</div></section>')
    return ''.join(out)


# ---------------------------------------------------------------- summary

def _row(label, cl, link=None):
    d, e = M.tally(cl, 'd'), M.tally(cl, 'e')
    fail_cls = ' class="red"' if M.fail(d) else ''
    return ('<tr><th scope="row">%s</th><td>%d</td><td>%d</td><td%s>%d</td><td>%d</td><td>%d</td></tr>'
            % (label, len(cl), M.hold(d), fail_cls, M.fail(d), d['E'], e['C']))


def counts_table(S, caption, first, rows, claims_all):
    head = ('<thead><tr><th rowspan="2" scope="col">%s</th><th rowspan="2" scope="col">%s</th>'
            '<th colspan="3" scope="colgroup">%s</th><th scope="colgroup">%s</th></tr>'
            '<tr><th scope="col">%s</th><th scope="col">%s</th><th scope="col">%s</th><th scope="col">%s</th></tr></thead>'
            % (esc(first), esc(S['th_claims']), esc(S['th_data']), esc(S['th_stated_short']),
               esc(S['th_hold']), esc(S['th_fail']), esc(S['th_early']), esc(S['th_untestable'])))
    body = ''.join(_row(lab, cl) for lab, cl in rows)
    foot = '<tfoot>%s</tfoot>' % _row(esc(S['th_total']), claims_all)
    return '<div class="tw"><table><caption>%s</caption>%s<tbody>%s</tbody>%s</table></div>' % (caption, head, body, foot)


def outcome_table(S, caption, claims):
    d, e = M.tally(claims, 'd'), M.tally(claims, 'e')
    body = []
    for code in ORDER:
        if code == '0' and not d['0']:
            continue
        ev = '–' if code == '0' else str(e[code])
        body.append('<tr><th scope="row">%s</th><td>%d</td><td>%s</td></tr>' % (state_word(S, code), d[code], ev))
    return ('<div class="tw"><table class="narrow"><caption>%s</caption><thead><tr><th scope="col">%s</th><th scope="col">%s</th><th scope="col">%s</th></tr></thead>'
            '<tbody>%s</tbody><tfoot><tr><th scope="row">%s</th><td>%d</td><td>%d</td></tr></tfoot></table></div>'
            % (caption, esc(S['th_outcome']), esc(S['th_data']), esc(S['th_stated']), ''.join(body), esc(S['th_total']), len(claims), len(claims)))


def rates(claims):
    """Shares among the claims that can be judged on the measurable part."""
    d = M.tally(claims, 'd')
    j = d['T'] + d['P'] + d['N'] + d['X']
    pc = lambda x: int(100.0 * x / j + 0.5)
    return {'j': j, 't': pc(d['T']), 'tp': pc(d['T'] + d['P']), 'f': pc(d['N'] + d['X'])}


def compare_html(m, S):
    r = rates(m.claims)
    rp = rates([c for c in m.claims if c['type'] == 'Prediction'])
    allt = int(100.0 * m.count_d['T'] / m.n + 0.5)
    out = ['<h3 id="compare">%s</h3>' % esc(S['compare_h']), '<p class="intro">%s</p>' % esc(S['compare_intro'])]
    out.append('<p class="rates">%s</p>' % esc(S['compare_rates'].format(
        j=r['j'], t=r['t'], tp=r['tp'], f=r['f'], pj=rp['j'], pt=rp['t'], ptp=rp['tp'], pf=rp['f'], a=allt, n=m.n)))
    cols = S['compare_cols']
    head = ''.join('<th scope="col">%s</th>' % esc(c) for c in cols)
    rows = ''
    for x in S['compare_rows']:
        rows += ('<tr><th scope="row" data-l="%s">%s</th><td data-l="%s">%s</td><td data-l="%s">%s</td><td data-l="%s">%s</td><td data-l="%s"><a href="%s" rel="noopener noreferrer" referrerpolicy="no-referrer">%s</a></td></tr>'
                 % (esc(cols[0]), esc(x['who']), esc(cols[1]), esc(x['what']), esc(cols[2]), esc(x['result']), esc(cols[3]), esc(x['by']),
                    esc(cols[4]), esc(x['url']), esc(x['src'])))
    out.append('<div class="tw"><table class="cmp"><caption>%s</caption><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (S['compare_table_caption'], head, rows))
    out.append('<h4 class="cautions-h">%s</h4><ol class="cautions">%s</ol>' % (esc(S['compare_cautions_h']), ''.join('<li>%s</li>' % esc(t) for t in S['compare_cautions'])))
    return ''.join(out)


def summary_html(m, S):
    d, e = m.count_d, m.count_e
    n = m.n
    out = ['<section id="summary" aria-labelledby="h-summary"><div class="wrap"><h2 id="h-summary"><span class="n">4</span>%s</h2>' % esc(S['summary_h'])]
    out.append('<p class="intro">%s</p>' % esc(S['summary_intro']))
    out.append('<div class="tot"><div>%s</div><div>%s</div></div>' % (
        S['sum_big1'].format(hold=M.hold(d), n=n, t=d['T'], p=d['P'], fail=M.fail(d)),
        S['sum_big2'].format(untestable=e['C'], n=n, ok=e['T'] + e['P'], bad=e['N'] + e['X'])))
    out.append(outcome_table(S, S['table1_caption'].format(n=n), m.claims))
    out.append('<p class="small">%s</p>' % esc(S['hold_def']))
    rows = [('%s <span class="rg">%s</span>' % (esc(s['title']), esc('%d–%d' % (s['from'], s['to']) if s['to'] > s['from'] else str(s['from']))), cl)
            for s, cl in M.section_rows(m)]
    out.append(counts_table(S, S['table2_caption'], S['th_section'], rows, m.claims))
    out.append(counts_table(S, S['table3_caption'], S['th_theme'], [(esc(k), v) for k, v in M.group_rows(m, 'theme')], m.claims))
    types = ['Prediction', 'Fact or trend', 'General thesis', 'Conditional']
    out.append(counts_table(S, S['table4_caption'], S['th_type'], [(esc(S['type_words'][k]), v) for k, v in M.group_rows(m, 'type', types)], m.claims))
    preds = [c for c in m.claims if c['type'] == 'Prediction']
    pd = M.tally(preds, 'd')
    out.append('<h3>%s</h3><p>%s</p>' % (esc(S['predictions_h']), esc(S['predictions_text'].format(n=len(preds), t=pd['T'], x=pd['X']))))
    out.append(outcome_table(S, S['table5_caption'].format(n=len(preds)), preds))
    out.append(compare_html(m, S))
    out.append('</div></section>')
    return ''.join(out)


# ---------------------------------------------------------------- method and sources

def method_html(m, S):
    d, e = m.count_d, m.count_e
    cl = m.claims
    out = ['<section id="method" aria-labelledby="h-method"><div class="wrap"><h2 id="h-method"><span class="n">5</span>%s</h2>' % esc(S['method_h'])]
    out.append('<p class="intro">%s</p>' % esc(S['method_intro']))
    out.append('<h3>%s</h3><div class="boxes">' % esc(S['method_cells_h']))
    for code in 'TPNXCE':
        red = ' f' if code in 'NX' else ''
        out.append('<div class="b%s"><div class="t"><span class="sc">%s</span><span class="cn">%d · %d</span></div><p>%s</p></div>'
                   % (red, esc(S['states'][code]), d[code], e[code], esc(S['method_defs'][code])))
    out.append('</div><p class="small">%s</p>' % esc(S['method_cells_note'].format(n0=d['0'])))
    out.append('<h3>%s</h3><ol class="rules">%s</ol>' % (esc(S['rules_h']), ''.join('<li>%s</li>' % esc(r) for r in S['rules'])))
    st = M.Counter(c['strength'] for c in cl)
    out.append('<h3>%s</h3><p>%s</p>' % (esc(S['strength_h']), esc(S['strength_text'].format(s1=st[1], s2=st[2], s3=st[3]))))
    usa = sum(1 for c in cl if c['countries'] == ['USA'])
    nosrc = sum(1 for c in cl if not c.get('sources'))
    nulls = sum(1 for a in m.anchors if not a['quote'])
    excl = next((c for c in cl if c.get('special')), None)
    lim = []
    for t in S['limits']:
        if '{excl}' in t:
            if not excl:
                continue
            lim.append(t.format(excl=excl['num'], nm=d['0'] - 1, nc=e['C'] - 1))
        else:
            lim.append(t.format(usa=usa, n_nosrc=nosrc, nulls=nulls))
    out.append('<h3>%s</h3><ul class="limits">%s</ul>' % (esc(S['limits_h']), ''.join('<li>%s</li>' % esc(x) for x in lim)))
    out.append('<h3>%s</h3>' % esc(S['text_h']))
    for t in S['text_paras']:
        out.append('<p>%s</p>' % t.format(corr=m.variants['corrections'], open=m.variants['open']) if '{' in t else '<p>%s</p>' % t)
    out.append('</div></section>')
    return ''.join(out)


def sources_html(m, S):
    src = {}
    for c in m.claims:
        for s in c.get('sources') or []:
            key = (s['name'], s.get('url'))
            src.setdefault(key, []).append(c['num'])
    extra = {}
    for x in S['compare_rows']:
        extra[(x['src'], x['url'])] = []
    for key in extra:
        src.setdefault(key, [])
    items = sorted(src.items(), key=lambda kv: (kv[0][0].casefold(), kv[0][1] or ''))
    out = ['<section id="sources" aria-labelledby="h-sources"><div class="wrap"><h2 id="h-sources"><span class="n">6</span>%s</h2><p class="intro">%s</p><ul class="srclist">'
           % (esc(S['sources_h']), esc(S['sources_intro']))]
    for (name, url), nums in items:
        nums = sorted(set(nums))
        lab = (S['sources_claim' if len(nums) == 1 else 'sources_claims'].format(list=', '.join(str(x) for x in nums))) if nums else S['sources_comparison']
        link = '<a href="%s" rel="noopener noreferrer" referrerpolicy="no-referrer">%s</a>' % (esc(url), esc(name)) if url else esc(name)
        out.append('<li>%s <span class="cl">%s</span></li>' % (link, esc(lab)))
    out.append('</ul></div></section>')
    return ''.join(out)


# ---------------------------------------------------------------- the whole page

def shell(m, S, ctx, title, main_html, cfg_claims=True):
    root = ctx.root
    cfg = {
        'claims': {str(c['num']): [c['d'], c['e'], 1 if c['type'] == 'Prediction' else 0] for c in m.claims} if cfg_claims else {},
        'n': m.n,
        'states': S['states'], 'any': S['states_any'],
        'out1': S['out1'], 'out2': S['out2'], 'applies': S['filter_applies'], 'outcome': S['filter_outcome'],
        'pred': S['filter_pred'], 'clear': S['filter_clear'], 'status': S['filter_status'], 'active': S['filter_active'],
        'one': S['ms_index_one'], 'many': S['ms_index_many'], 'where': S['ms_index_where'],
        'of': 'of 232',
    }
    cfg_json = json.dumps(cfg, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    nav = ''.join('<a href="%s">%s</a>' % (ctx.home(k), esc(v)) for k, v in S['nav'])
    head = (
        '<!DOCTYPE html>\n<html lang="%s"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow">'
        '<title>%s</title><link rel="stylesheet" href="%sassets/style.css"></head>'
    ) % (S['lang'], esc(title), root)
    body = [
        '<body id="top"><a class="skip" href="#manuscript">%s</a>' % esc(S['skip']),
        F.defs_block(),
        '<header class="run"><div class="wrap runin"><span class="sc">%s</span><span class="it mid">%s</span>'
        '<nav aria-label="%s">%s</nav></div></header>' % (esc(S['run_left']), esc(S['run_mid']), esc(S['nav_aria']), nav),
        '<main>', main_html, '</main>',
        '<footer class="foot"><div class="wrap"><p>%s</p><p class="small"><a href="#top">%s</a></p></div></footer>' % (esc(S['footer']), esc(S['top'])),
        '<script type="application/json" id="cfg">%s</script>' % cfg_json,
        '<script src="%sassets/app.js"></script></body></html>' % root,
    ]
    return head + ''.join(body)


def index_page(m, S, parts):
    part_of = {s['idx']: i for i, pt in enumerate(parts, 1) for s in pt}
    ctx = Ctx(m, part_of, None)
    fig_svg, _ = F.figure_main(m, S, ctx)
    main = ''.join([
        opening_html(m, S, fig_svg),
        seclist_html(m, S, ctx),
        filters_html(S),
        manuscript_html(m, S, ctx, parts),
        claims_html(m, S, ctx),
        summary_html(m, S),
        method_html(m, S),
        sources_html(m, S),
    ])
    return shell(m, S, ctx, S['title'], main)

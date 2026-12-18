"""SVG drawing: the paragraph line (Figure 1), the small line used as index, the per-section lines
for phones, the tiny marks beside each paragraph in the phone list, and the line charts.

Marks (same as the approved drawing):
  T came true      solid black
  P partly         hatched
  N did not happen red outline
  X contradicted   solid red (cut by a thin white line, so it does not rely on colour)
  C cannot check   light grey
  E too early      dotted outline
Above the axis: what the data say. Below: the claim as he states it.
Styling lives in style.css (classes T P N X C E hit off); geometry is computed here.
"""
from html import escape
from decimal import Decimal, ROUND_HALF_UP

AXIS = '#111'


def f(v):
    s = ('%.2f' % v).rstrip('0').rstrip('.')
    return s if s else '0'


def box(st, x, y, w, h, claim=None):
    """One mark. N and E are outlines, so they are inset by half a stroke."""
    attr = ' data-c="%d"' % claim if claim else ''
    if st in 'NE':
        return '<rect class="%s" x="%s" y="%s" width="%s" height="%s"%s/>' % (st, f(x + .5), f(y + .5), f(w - 1), f(h - 1), attr)
    return '<rect class="%s" x="%s" y="%s" width="%s" height="%s"%s/>' % (st, f(x), f(y), f(w), f(h), attr)


def defs_block():
    """Hidden svg with the hatch pattern, referenced by every figure in the page."""
    return ('<svg class="defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>'
            '<pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="3" height="3" fill="#fff"/><rect width="1.6" height="3" fill="#111"/></pattern>'
            '</defs></svg>')


def para_label(n, claims, S):
    k = len(claims)
    return S['fig_par_label'].format(n=n, k=k, s='' if k == 1 else 's')


def column(m, S, ctx, p, x, tw, pitch, Y, H, G, up, hit_top, hit_bot, link=True):
    """All marks of paragraph p, drawn as one link (so a click on the column jumps to the paragraph)."""
    cl = m.par_claims[p]
    out = []
    if link:
        out.append('<a href="%s" tabindex="-1" aria-label="%s">' % (ctx.p(p), escape(para_label(p, cl, S))))
        out.append('<rect class="hit" x="%s" y="%s" width="%s" height="%s"/>' % (f(x - (pitch - tw) / 2), f(hit_top), f(pitch), f(hit_bot - hit_top)))
    else:
        out.append('<g>')
    if not cl:
        out.append('<rect class="none" x="%s" y="%s" width="%s" height="1.5"/>' % (f(x), f(Y - .75), f(tw)))
    for i, c in enumerate(cl):
        yu = Y - 2 - (i + 1) * H - i * G
        yl = Y + 2 + i * (H + G)
        if c['d'] == '0':
            out.append('<rect class="dot" x="%s" y="%s" width=".9" height=".9" data-c="%d"/>' % (f(x + tw / 2 - .45), f(yu + H / 2 - .45), c['num']))
        else:
            out.append(box(c['d'], x, yu, tw, H, c['num']))
        out.append(box(c['e'], x, yl, tw, H, c['num']))
    out.append('</a>' if link else '</g>')
    return ''.join(out)


def wrap(text, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        lines.append(cur)
    return lines


def maxstack(m):
    return max(len(v) for v in m.par_claims.values())


def figure_main(m, S, ctx):
    """Figure 1, wide version. Returns (svg html, geometry)."""
    X0, W = 60, 1320
    pitch = W / 232.0
    tw = max(1.6, pitch * 0.72)
    H, G = 17, 2
    n = maxstack(m)
    up = n * (H + G) + 2
    ann_h = 104
    Y = ann_h + 20 + up
    bottom = Y + up
    X = lambda p: X0 + (p - 1) * pitch
    out = []
    # sections: ticks and rotated names, staggered when starts are close
    last = {}
    ang = 50
    label_y = bottom + 30
    maxlen = 0
    for s in m.sections:
        p = s['from']
        x = X(p) - (pitch - tw) / 2
        name = S['short_sections'][str(p)]
        maxlen = max(maxlen, len(name))
        out.append('<line class="sect" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (f(x), f(x), f(bottom + 8), f(bottom + 20)))
        out.append('<text class="sname" x="%s" y="%s" transform="rotate(%d %s %s)">%s</text>' % (f(x + 3), f(label_y), ang, f(x + 3), f(label_y), escape(name)))
    # columns
    cols = []
    for p in range(1, 233):
        cols.append(column(m, S, ctx, p, X(p), tw, pitch, Y, H, G, up, Y - up - 4, bottom + 4))
    out.append('<g class="cols">' + ''.join(cols) + '</g>')
    out.append('<line class="axis" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (f(X0 - 6), f(X0 + W + 2), Y, Y))
    # annotations
    anns = []
    for a in S['annotations']:
        p = a['paragraph']
        px = X(p) + tw / 2
        top = Y - 2 - len(m.par_claims[p]) * (H + G) - 3
        lines = wrap(a['text'], 33)
        x = a['x']
        y = 20
        ts = ['<tspan class="al" x="%s" dy="0">%s</tspan>' % (x, '<tspan class="ab">(%s)</tspan> %s' % (a['tag'], escape(lines[0])))]
        for ln in lines[1:]:
            ts.append('<tspan class="al" x="%s" dy="16">%s</tspan>' % (x, escape(ln)))
        by = y + 16 * (len(lines) - 1) + 8
        anns.append('<text class="ann" x="%s" y="%s">%s</text>' % (x, y, ''.join(ts)))
        anns.append('<path class="lead" d="M%s %s V%s H%s"/>' % (f(px), f(top), f(by), f(x - 2)))
    out.extend(anns)
    height = int(label_y + maxlen * 6.0 * 0.766 + 24)
    svg = ('<svg class="fig1" viewBox="0 0 1440 %d" role="group" aria-label="%s">%s</svg>'
           % (height, escape(S['fig1_aria']), ''.join(out)))
    return svg, {'X': X, 'tw': tw, 'pitch': pitch, 'Y': Y}


def figure_index(m, S, ctx):
    """Figure 1 as a small index that stays at the top while reading (wide screens)."""
    X0, W = 60, 1320
    pitch = W / 232.0
    tw = max(1.6, pitch * 0.72)
    H, G = 6, 1
    n = maxstack(m)
    up = n * (H + G) + 2
    top = 6
    Y = top + up
    height = Y + up + 6
    X = lambda p: X0 + (p - 1) * pitch
    cols = [column(m, S, ctx, p, X(p), tw, pitch, Y, H, G, up, 0, height) for p in range(1, 233)]
    svg = ('<svg class="fig1i" viewBox="0 0 1440 %d" data-x0="%s" data-pitch="%s" data-tw="%s" data-h="%d" role="group" aria-label="%s">'
           '<g class="cols">%s</g><line class="axis" x1="%s" x2="%s" y1="%s" y2="%s"/>'
           '<rect class="frame" x="0" y="1" width="0" height="%d" aria-hidden="true"/></svg>'
           % (height, f(X0), f(pitch), f(tw), height, escape(S['fig1_aria']), ''.join(cols), X0 - 6, X0 + W + 2, Y, Y, height - 2))
    return svg


def section_line(m, S, ctx, s, with_frame=True, pitch=19.6, tw=13, H=4, G=1, link=True):
    """The line of one section, drawn with a fixed step (phone)."""
    a, b = s['from'], s['to']
    n = b - a + 1
    mx = max(1, max(len(m.par_claims[p]) for p in range(a, b + 1)))
    up = mx * (H + G) + 2
    Y = up + 2
    height = 2 * up + 4
    width = n * pitch - (pitch - tw) + 6
    out = []
    for p in range(a, b + 1):
        x = 3 + (p - a) * pitch
        out.append(column(m, S, ctx, p, x, tw, pitch, Y, H, G, up, 0, height, link))
    out.append('<line class="axis" x1="0" x2="%s" y1="%s" y2="%s"/>' % (f(width), Y, Y))
    if with_frame:
        out.append('<rect class="frame" x="0" y="1" width="0" height="%d" aria-hidden="true"/>' % (height - 2))
    return ('<svg class="secline" viewBox="0 0 %s %d" data-a="%d" data-pitch="%s" data-tw="%s" style="width:min(100%%,%spx)" role="group" aria-label="%s">%s</svg>'
            % (f(width), height, a, pitch, tw, f(width), escape(S['sec_line_aria'].format(name=s['title'])), ''.join(out)))


def mini_marks(m, p, size=7, gap=2):
    """Beside each paragraph in the phone list: one pair of squares per claim (data, then as stated)."""
    cl = m.par_claims[p]
    if not cl:
        return ''
    w = len(cl) * (2 * size + gap + 4)
    out = []
    for i, c in enumerate(cl):
        x = i * (2 * size + gap + 4)
        if c['d'] == '0':
            out.append('<rect class="dot" x="%s" y="%s" width="1" height="1"/>' % (f(x + size / 2 - .5), f(size / 2 - .5)))
        else:
            out.append(box(c['d'], x, 0, size, size))
        out.append(box(c['e'], x + size + gap, 0, size, size))
    return '<svg class="mini" viewBox="0 0 %d %d" width="%d" height="%d" aria-hidden="true" focusable="false">%s</svg>' % (w - 4, size, w - 4, size, ''.join(out))


# ---------------------------------------------------------------- charts

def _nice(lo, hi, n=3):
    import math
    if hi == lo:
        hi = lo + 1
    span = hi - lo
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    for k in (1, 2, 2.5, 5, 10):
        if raw <= k * mag:
            step = k * mag
            break
    a = math.floor(lo / step) * step
    b = math.ceil(hi / step) * step
    ticks = []
    v = a
    while v <= b + step * 1e-6:
        ticks.append(v)
        v += step
    return a, b, ticks


def _rh(v, nd):
    """Round half up (the cards round this way; '%.1f' would give 36.2 for 36.25)."""
    q = Decimal(1).scaleb(-nd)
    return Decimal(repr(float(v))).quantize(q, rounding=ROUND_HALF_UP)


def _fmt(v):
    if abs(v) >= 1000:
        return '{:,.0f}'.format(_rh(v, 0))
    if abs(v) >= 100:
        return '%s' % _rh(v, 0)
    if abs(v) >= 10:
        return ('%s' % _rh(v, 1)).rstrip('0').rstrip('.') if '.' in '%s' % _rh(v, 1) else '%s' % _rh(v, 1)
    return ('%s' % _rh(v, 2)).rstrip('0').rstrip('.')


def _short(label):
    """Long series names are cut where the description starts ('... with data every year ...'), never mid-word."""
    label = label.split(' with data')[0].strip()
    if len(label) > 30:
        label = label[:30].rsplit(' ', 1)[0] + '…'
    return label


def _spread(want, gap, floor):
    """Label positions as close as possible to the wanted ones, at least `gap` apart and not above `floor`
    (isotonic regression on the shifted positions)."""
    n = len(want)
    z = [w - i * gap for i, w in enumerate(want)]
    blocks = []                       # [sum, count]
    for v in z:
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s, c = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += c
    out = []
    for s, c in blocks:
        out += [s / c] * c
    out = [v + i * gap for i, v in enumerate(out)]
    if out[0] < floor:
        d = floor - out[0]
        out = [v + d for v in out]
    return out


def chart(spec, S):
    """A small journal-style chart: thin lines, minimal axes, labels at the end of each line.
    One indicator, one panel; the unit is written under the title, the years on the axis."""
    W = 600
    L, R = 40, 200          # plot area left margin, room for end labels
    px0, px1 = L, W - R
    out = []
    ser = spec['series']
    xs = [p[0] for s in ser for p in s['points']]
    xmin, xmax = min(xs), max(xs)
    if xmax == xmin:
        xmax = xmin + 1
    y = 0
    for ln in wrap(spec['title'], 78)[:2]:
        out.append('<text class="cu" x="0" y="%d">%s</text>' % (y + 10, escape(ln)))
        y += 13
    if spec['unit']:
        out.append('<text class="cu2" x="0" y="%d">%s</text>' % (y + 10, escape(spec['unit'])))
        y += 13
    ph = 110
    ys = [p[1] for s in ser for p in s['points']]
    lo, hi = min(ys), max(ys)
    a, b, ticks = _nice(lo, hi, 3)
    if lo >= 0 and a < 0:
        a = 0
        ticks = [t for t in ticks if t >= 0]
    top, bot = y + 10, y + 10 + ph
    sx = lambda v: px0 + (v - xmin) / (xmax - xmin) * (px1 - px0)
    sy = lambda v: bot - (v - a) / (b - a) * (bot - top)
    for t in ticks:
        out.append('<line class="grid" x1="%d" x2="%d" y1="%s" y2="%s"/>' % (px0, px1, f(sy(t)), f(sy(t))))
        out.append('<text class="ct" x="%d" y="%s" text-anchor="end">%s</text>' % (px0 - 5, f(sy(t) + 3.5), _fmt(t)))
    out.append('<line class="caxis" x1="%d" x2="%d" y1="%s" y2="%s"/>' % (px0, px1, f(bot), f(bot)))
    step = 5 if (xmax - xmin) <= 40 else 10
    yrs = sorted({int(xmin), int(xmax)} | {v for v in range(int(xmin) // step * step + step, int(xmax) - 2, step)})
    prev = -99
    for v in yrs:
        if sx(v) - prev < 30:
            continue
        prev = sx(v)
        out.append('<line class="caxis" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (f(sx(v)), f(sx(v)), f(bot), f(bot + 3)))
        out.append('<text class="ct" x="%s" y="%s" text-anchor="middle">%d</text>' % (f(sx(v)), f(bot + 13), v))
    dashes = ['', '4 2', '1.2 2', '6 2 1.2 2']
    ends = []
    for i, s in enumerate(ser):
        pts = ' '.join('%s,%s' % (f(sx(x)), f(sy(v))) for x, v in s['points'])
        da = dashes[i % len(dashes)]
        out.append('<polyline class="cl" points="%s"%s/>' % (pts, ' stroke-dasharray="%s"' % da if da else ''))
        ex, ev = s['points'][-1]
        ends.append((sy(ev), s, ev, ex))
    ends.sort(key=lambda t: t[0])
    GAP = 11.5
    ly = _spread([e[0] for e in ends], GAP, top - 4)
    lx = px1 + 16
    for (yy, s, ev, ex), lyy in zip(ends, ly):
        out.append('<circle class="cd" cx="%s" cy="%s" r="1.8"/>' % (f(sx(ex)), f(yy)))
        if abs(lyy - yy) > 2 or sx(ex) < px1 - 2:
            out.append('<path class="lead" d="M%s %sL%s %s"/>' % (f(sx(ex) + 2), f(yy), f(lx - 3), f(lyy)))
        lab = (_short(s['label']) + ' ' if s['label'] else '') + _fmt(ev) + (' (%d)' % ex if (ex < xmax - 1 or ex >= 2026) else '')
        out.append('<text class="cl2" x="%s" y="%s">%s</text>' % (f(lx), f(lyy + 3.5), escape(lab)))
    y = max(bot + 22, ly[-1] + 8)
    return '<svg class="chart w" viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (W, y, escape(spec.get('aria', 'Chart')), ''.join(out))


def _thin(points, limit=140):
    """At most `limit` points per line in the narrow chart (first and last always kept)."""
    if len(points) <= limit:
        return points
    k = (len(points) - 1) / float(limit - 1)
    idx = sorted({int(round(i * k)) for i in range(limit)} | {len(points) - 1})
    return [points[i] for i in idx]


def chart_narrow(spec, S):
    """The same chart for phones: viewBox 320 wide, taller, fewer ticks; the end labels move to a
    numbered list under the plot (numbers at the line ends), a single line gets its value under the plot."""
    W = 320
    ser = spec['series']
    multi = len(ser) > 1
    ys = [p[1] for s in ser for p in s['points']]
    xs = [p[0] for s in ser for p in s['points']]
    xmin, xmax = min(xs), max(xs)
    if xmax == xmin:
        xmax = xmin + 1
    lo, hi = min(ys), max(ys)
    a, b, ticks = _nice(lo, hi, 2)
    if lo >= 0 and a < 0:
        a = 0
        ticks = [t for t in ticks if t >= 0]
    if len(ticks) > 4:
        ticks = ticks[::2]
    tl = [_fmt(t) for t in ticks]
    L = 10 + 6.0 * max(len(s) for s in tl)
    R = 30 if multi else 16
    px0, px1 = L, W - R
    out = []
    y = 0
    for ln in wrap(spec['title'], 40):
        out.append('<text class="cu" x="0" y="%d">%s</text>' % (y + 12, escape(ln)))
        y += 15
    if spec['unit']:
        for ln in wrap(spec['unit'], 44):
            out.append('<text class="cu2" x="0" y="%d">%s</text>' % (y + 12, escape(ln)))
            y += 15
    ph = 150
    top, bot = y + 12, y + 12 + ph
    sx = lambda v: px0 + (v - xmin) / (xmax - xmin) * (px1 - px0)
    sy = lambda v: bot - (v - a) / (b - a) * (bot - top)
    for t, lab in zip(ticks, tl):
        out.append('<line class="grid" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (f(px0), f(px1), f(sy(t)), f(sy(t))))
        out.append('<text class="ct" x="%s" y="%s" text-anchor="end">%s</text>' % (f(px0 - 4), f(sy(t) + 4), lab))
    out.append('<line class="caxis" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (f(px0), f(px1), f(bot), f(bot)))
    span = xmax - xmin
    step = next(s for s in (5, 10, 20, 25, 50, 100, 200, 500) if span / s <= (px1 - px0) / 52.0)
    first = int(xmin) // step * step + step
    cand = [int(xmin), int(xmax)] + [v for v in range(first, int(xmax), step)]
    kept = []
    for v in cand:
        if all(abs(sx(v) - sx(k)) >= 44 for k in kept):
            kept.append(v)
    for v in sorted(kept):
        out.append('<line class="caxis" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (f(sx(v)), f(sx(v)), f(bot), f(bot + 3)))
        out.append('<text class="ct" x="%s" y="%s" text-anchor="middle">%d</text>' % (f(sx(v)), f(bot + 16), v))
    dashes = ['', '4 2', '1.2 2', '6 2 1.2 2']
    ends = []
    for i, s in enumerate(ser):
        pts = ' '.join('%s,%s' % (round(sx(x), 1), round(sy(v), 1)) for x, v in _thin(s['points']))
        da = dashes[i % len(dashes)]
        out.append('<polyline class="cl" points="%s"%s/>' % (pts, ' stroke-dasharray="%s"' % da if da else ''))
        ex, ev = s['points'][-1]
        ends.append((sy(ev), s, ev, ex))
    ends.sort(key=lambda t: t[0])
    legend = []
    if multi:
        ly = _spread([e[0] for e in ends], 12.5, top - 4)
        over = ly[-1] - (bot - 3)
        if over > 0:
            ly = [max(v - over, top - 4 + i * 12.5) for i, v in enumerate(ly)]
        lx = px1 + 14
    for k, (yy, s, ev, ex) in enumerate(ends):
        out.append('<circle class="cd" cx="%s" cy="%s" r="1.8"/>' % (f(sx(ex)), f(yy)))
        if multi:
            lyy = ly[k]
            if abs(lyy - yy) > 2 or sx(ex) < px1 - 2:
                out.append('<path class="lead" d="M%s %sL%s %s"/>' % (f(sx(ex) + 2), f(yy), f(lx - 2), f(lyy)))
            out.append('<text class="cn" x="%s" y="%s">%d</text>' % (f(lx), f(lyy + 4), k + 1))
        lab = (s['label'].split(' with data')[0].strip() + ' ' if s['label'] else '') + _fmt(ev) + (' (%d)' % ex if (ex < xmax - 1 or ex >= 2026) else '')
        legend.append(lab)
    y = bot + 30
    for k, lab in enumerate(legend):
        lines = wrap(lab, 42 if multi else 50)
        if multi:
            out.append('<text class="cn" x="0" y="%s">%d</text>' % (f(y + 12), k + 1))
        for ln in lines:
            out.append('<text class="cl2" x="%s" y="%s">%s</text>' % ('18' if multi else '0', f(y + 12), escape(ln)))
            y += 15
        y += 3
    return '<svg class="chart n" viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (W, y + 2, escape(spec.get('aria', 'Chart')), ''.join(out))

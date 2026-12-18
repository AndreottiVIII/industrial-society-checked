"""Phone check of the charts: for every chart shown at 375 px, the effective size of each text
(font size x scale of the drawing), texts cut by the drawing edge, overlapping texts, and
horizontal scrolling of the page. Usage: python -X utf8 check_phone.py [width]"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, '..', 'docs'))
W = int(sys.argv[1]) if len(sys.argv) > 1 else 375

JS = """
() => {
  const res = {minpx: 99, small: [], cut: [], overlap: [], charts: 0, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth, hidden_wide: 0};
  document.querySelectorAll('svg.chart').forEach(svg => {
    const r = svg.getBoundingClientRect();
    if (r.width === 0) { if (svg.classList.contains('w')) res.hidden_wide++; return; }
    res.charts++;
    const claim = svg.closest('article') ? svg.closest('article').id : '?';
    const vb = svg.viewBox.baseVal;
    const sc = r.width / vb.width;
    const boxes = [];
    svg.querySelectorAll('text').forEach(t => {
      const fs = parseFloat(getComputedStyle(t).fontSize) * sc;
      res.minpx = Math.min(res.minpx, fs);
      if (fs < 10.95) res.small.push([claim, t.textContent.slice(0, 20), fs.toFixed(1)]);
      const g = t.getBBox(); const b = {x: g.x, width: g.width, y: g.y + g.height*0.15, height: g.height*0.7};
      if (b.x < -3 || b.x + b.width > vb.width + 0.5) res.cut.push([claim, t.textContent.slice(0, 30), b.x.toFixed(1), (b.x + b.width).toFixed(1)]);
      boxes.push([b, t.textContent]);
    });
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const A = boxes[i][0], B = boxes[j][0];
      const ox = Math.min(A.x + A.width, B.x + B.width) - Math.max(A.x, B.x);
      const oy = Math.min(A.y + A.height, B.y + B.height) - Math.max(A.y, B.y);
      if (ox > 1 && oy > 3) res.overlap.push([claim, boxes[i][1].slice(0, 20), boxes[j][1].slice(0, 20)]);
    }
  });
  return res;
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': W, 'height': 800}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto('file:///' + DOCS.replace('\\', '/') + '/index.html')
    page.wait_for_timeout(800)
    r = page.evaluate(JS)
    print('width', W, 'charts shown', r['charts'], 'wide hidden', r['hidden_wide'], 'min effective px %.2f' % r['minpx'])
    print('page scrollWidth', r['scrollW'], 'window', r['innerW'])
    for k in ('small', 'cut', 'overlap'):
        print(k, len(r[k]))
        for x in r[k][:25]:
            print('   ', x)
    b.close()

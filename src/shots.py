"""Screenshots with a headless browser (Playwright, Chromium). Output: ../verifica/*.png
Usage: python -X utf8 shots.py [name ...]"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, '..', 'docs'))
OUT = os.path.normpath(os.path.join(HERE, '..', 'verifica'))
os.makedirs(OUT, exist_ok=True)
URL = lambda p: 'file:///' + DOCS.replace('\\', '/') + '/' + p

def shot(page, name, scroll_to=None, full=False, y=None):
    if scroll_to:
        page.evaluate("id=>{const e=document.getElementById(id);e.scrollIntoView();}", scroll_to)
    if y is not None:
        page.evaluate("y=>window.scrollTo(0,y)", y)
    page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, name + '.png'), full_page=full)
    print('saved', name)

NEW_CLAIMS = [20, 52, 64, 88, 89, 105, 113, 114, 119, 33, 74, 1, 2, 3, 4, 8, 41, 51, 69, 110, 130, 141, 16]

def claim_shots(b, only):
    for kind, vp, extra in (('desktop', {'width': 1440, 'height': 900}, {}),
                            ('phone', {'width': 375, 'height': 812}, {'device_scale_factor': 2, 'is_mobile': True, 'has_touch': True})):
        ctx = b.new_context(viewport=vp, reduced_motion='reduce', **extra)
        page = ctx.new_page()
        page.goto(URL('index.html')); page.wait_for_timeout(800)
        for n in NEW_CLAIMS:
            name = '%s-claim-%d' % (kind, n)
            if only and name not in only and 'claims' not in only:
                continue
            page.evaluate("id=>document.getElementById(id).scrollIntoView()", 'claim-%d' % n)
            page.wait_for_timeout(700)
            box = page.evaluate("id=>{const r=document.getElementById(id).getBoundingClientRect();"
                                "return {x:r.left+scrollX,y:r.top+scrollY,width:r.width,height:r.height}}", 'claim-%d' % n)
            page.screenshot(path=os.path.join(OUT, name + '.png'), full_page=True, clip=box)
            print('saved', name)
        ctx.close()

def main(only):
    want = lambda n: not only or n in only
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        # desktop
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
        page = ctx.new_page()
        reqs = []
        page.on('request', lambda r: reqs.append(r.url))
        page.goto(URL('index.html')); page.wait_for_timeout(800)
        if want('desktop-1-opening'): shot(page, 'desktop-1-opening', y=0)
        if want('desktop-4-summary'): shot(page, 'desktop-4-summary', scroll_to='summary')
        if want('desktop-5-method'): shot(page, 'desktop-5-method', scroll_to='method')
        if want('desktop-6-compare'): shot(page, 'desktop-6-compare', scroll_to='compare')
        if want('desktop-3-claim'): shot(page, 'desktop-3-claim', scroll_to='claim-83')
        page.goto(URL('text/part-4.html#p150')); page.wait_for_timeout(1200)
        if want('desktop-2-reading-p150'): shot(page, 'desktop-2-reading-p150')
        print('external requests:', [u for u in reqs if not u.startswith('file:') and not u.startswith('data:')])
        ctx.close()
        # phone
        ctx = b.new_context(viewport={'width': 375, 'height': 812}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion='reduce')
        page = ctx.new_page()
        page.goto(URL('index.html')); page.wait_for_timeout(800)
        if want('phone-1-opening'): shot(page, 'phone-1-opening', y=0)
        if want('phone-2-sections'): shot(page, 'phone-2-sections', scroll_to='seclist')
        if want('phone-4-compare'): shot(page, 'phone-4-compare', scroll_to='compare')
        page.goto(URL('text/part-4.html#p150')); page.wait_for_timeout(1200)
        if want('phone-3-reading-p150'): shot(page, 'phone-3-reading-p150')
        ctx.close()
        if not only or any(o.endswith(tuple(str(n) for n in NEW_CLAIMS)) or o == 'claims' for o in only):
            claim_shots(b, only)
        b.close()

if __name__ == '__main__':
    main(sys.argv[1:])

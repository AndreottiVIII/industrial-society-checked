"""Makes the card image (900x652 JPEG) from a screenshot of Figure 1 (the row of 232 paragraphs).
Output: ../../per-davidecaniatti/house-p-industrial.jpg
Usage: python -X utf8 immagine_scheda.py"""
import os, io
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, '..', 'docs'))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'per-davidecaniatti', 'house-p-industrial.jpg'))
CLIP = {'x': 200, 'y': 352, 'width': 511, 'height': 370}   # 511 x 370 keeps the 900 x 652 ratio

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=2, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto('file:///' + DOCS.replace('\\', '/') + '/index.html')
    page.wait_for_timeout(1000)
    png = page.screenshot(clip=CLIP)
    b.close()
im = Image.open(io.BytesIO(png)).convert('RGB').resize((900, 652), Image.LANCZOS)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
im.save(OUT, 'JPEG', quality=86, optimize=True)      # no EXIF or other metadata is written
print(OUT, im.size, os.path.getsize(OUT))

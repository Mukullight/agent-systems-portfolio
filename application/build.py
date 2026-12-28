"""Builds the CV (A4 PDF), the link preview image and the icons with headless Chrome.

    python3 application/build.py

    cv.html       -> docs/assets/Mukul_Namagiri_CV.pdf
    og_card.html  -> docs/assets/og-image.jpg
    favicon.svg   -> docs/assets/favicon.ico and apple-touch-icon.png

Each CV page is a fixed A4 sheet that hides anything past its edge, so the build
measures both pages first and stops if the text no longer fits.
Needs google-chrome and ImageMagick.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'docs/assets'
MEASURE = '''<script>document.fonts.ready.then(() => {
  document.title = [...document.querySelectorAll('.page')].map(p =>
    Math.max(0, Math.ceil(p.querySelector('.foot').getBoundingClientRect().bottom - p.getBoundingClientRect().bottom))).join(',');
});</script></body>'''


def chrome(*args):
    with tempfile.TemporaryDirectory() as tmp:
        return subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--hide-scrollbars',
                               f'--user-data-dir={tmp}', '--virtual-time-budget=5000', *map(str, args)],
                              check=True, capture_output=True, text=True).stdout


def cv():
    src = HERE / 'cv.html'
    probe = HERE / '.cv-measure.html'
    probe.write_text(src.read_text().replace('</body>', MEASURE))
    try:
        dom = chrome('--dump-dom', probe.as_uri())
    finally:
        probe.unlink()
    spill = [int(n) for n in re.search(r'<title>([\d,]+)</title>', dom).group(1).split(',')]
    if any(spill):
        sys.exit(f'The CV does not fit: pages run over by {spill} px. Trim the text in cv.html.')
    chrome('--no-pdf-header-footer', f'--print-to-pdf={OUT / "Mukul_Namagiri_CV.pdf"}', src.as_uri())
    print('wrote docs/assets/Mukul_Namagiri_CV.pdf')


def og():
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / 'og.png'
        chrome('--window-size=1200,627', f'--screenshot={png}', (HERE / 'og_card.html').as_uri())
        subprocess.run(['convert', str(png), '-quality', '88', str(OUT / 'og-image.jpg')], check=True)
    print('wrote docs/assets/og-image.jpg')


def icons():
    """Bitmap copies of docs/assets/favicon.svg, for Safari, phones and search results."""
    svg = (OUT / 'favicon.svg').read_text()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for size in (16, 32, 48, 180):
            # phones round the corners themselves, so theirs is a full square
            art = svg.replace(' rx="7"', '') if size == 180 else svg
            page = tmp / 'icon.html'
            page.write_text(f'<style>body{{margin:0}}svg{{display:block;width:{size}px}}</style>{art}')
            chrome('--default-background-color=00000000', '--window-size=500,500', f'--screenshot={tmp / f"{size}.png"}', page.as_uri())
            subprocess.run(['convert', str(tmp / f'{size}.png'), '-crop', f'{size}x{size}+0+0', '+repage', str(tmp / f'{size}.png')], check=True)
        subprocess.run(['convert', *(str(tmp / f'{s}.png') for s in (16, 32, 48)), str(OUT / 'favicon.ico')], check=True)
        (OUT / 'apple-touch-icon.png').write_bytes((tmp / '180.png').read_bytes())
    print('wrote docs/assets/favicon.ico and apple-touch-icon.png')


if __name__ == '__main__':
    cv()
    og()
    icons()

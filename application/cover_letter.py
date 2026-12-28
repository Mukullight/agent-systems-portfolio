"""Prints the cover letter on the site to docs/assets/Mukul_Namagiri_Cover_Letter.pdf.

    python3 application/cover_letter.py

The text comes from docs/about_me/me.md, so the page and the PDF always match.
The build stops if either A4 page runs over. Needs google-chrome and ImageMagick.
Same template and colours as cv.html.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / 'docs'
OUT = DOCS / 'assets/Mukul_Namagiri_Cover_Letter.pdf'
SITE = 'https://mukullight.github.io/agent-systems-portfolio/'


def parts():
    src = (DOCS / 'about_me/me.md').read_text(encoding='utf-8')
    letter = re.search(r'<article class="letter">(.*?)</article>', src, re.S).group(1)
    letter = re.sub(r'\s*<div class="actions">.*?</div>', '', letter, flags=re.S)
    letter = letter.replace('are all on this site.', f'are all at <a href="{SITE}">{SITE[8:-1]}</a>.')
    # page one ends after the first of the three problems
    cut = letter.index('<li>', letter.index('<li>') + 4)
    first = letter[:cut].rstrip() + '</ol>'
    second = '<ol class="letter-list" style="counter-reset: r 1">' + letter[cut:]
    cards = re.findall(r'<article class="proof">.*?scene/([\w-]+)\.webp.*?<h3>(.*?)</h3>', src, re.S)
    return first, second, cards


FACES = ''.join(f'@font-face {{ font-family: "{family}"; src: url({(HERE / "fonts" / name).as_uri()}-{w}.ttf); font-weight: {w}; }}\n'
                for family, name, w in [('Host Grotesk', 'host-grotesk', w) for w in (400, 500, 600, 700)] + [('Funnel Display', 'funnel-display', w) for w in (400, 500, 700)])


def html(tmp):
    first, second, cards = parts()
    problems = ''
    for art, title in cards:
        # a small JPEG of the painting, so the PDF stays light enough to email
        subprocess.run(['convert', str(DOCS / f'images/scene/{art}.webp'), '-resize', '700x', '-quality', '86', str(tmp / f'{art}.jpg')], check=True)
        problems += f'<div class="risk"><img src="{(tmp / f"{art}.jpg").as_uri()}" alt=""><h3>{title}</h3></div>'
    strip = '<div class="strip{}"><span class="brand">MN</span><span>✕</span><span class="lbl">Cover Letter</span>{}</div>'
    foot = '<footer class="foot"><span class="word">Mukul Namagiri<span>.</span></span>{}<span>0{} / 02</span></footer>'
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Mukul Namagiri, cover letter</title>
<style>
{FACES}  @page {{ size: A4; margin: 0; }}
  :root {{
    --bg: #12171A; --card: #1E272B; --fg: #F3F6F4; --text: rgba(243,246,244,.86); --muted: #A9B6B5;
    --paper: #E3E8E5; --ink: #12171A; --red: #E2401F; --red-soft: #F0532F;
    --rule: rgba(169,182,181,.18); --rule-strong: rgba(169,182,181,.40);
    --display: "Funnel Display", "Host Grotesk", sans-serif; --px: 18mm;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  .page {{ width: 210mm; height: 297mm; position: relative; overflow: hidden; background: var(--bg); display: flex; flex-direction: column; break-after: page; }} .page:last-child {{ break-after: auto; }}
  .page::after {{ content: ""; position: absolute; bottom: -110mm; left: -80mm; width: 170mm; height: 170mm; background: radial-gradient(circle, rgba(226,64,31,.20), rgba(226,64,31,0) 70%); pointer-events: none; }}
  .page > * {{ position: relative; z-index: 1; flex-shrink: 0; }}   /* so text that is too long shows up in the check instead of squashing the header */
  .strip.p2 {{ padding: 8mm var(--px) 0; }}
  main.p2 {{ padding-top: 7mm; }}
  html {{ background: var(--bg); -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  body {{ font-family: "Host Grotesk", Helvetica, Arial, sans-serif; color: var(--fg); background: var(--bg); -webkit-font-smoothing: antialiased; }}
  a {{ color: inherit; text-decoration: none; }}
  .glow {{ position: absolute; top: -95mm; right: -60mm; width: 175mm; height: 175mm; background: radial-gradient(circle, rgba(130,152,158,.42), rgba(130,152,158,0) 70%); pointer-events: none; }}
  header {{ position: relative; overflow: hidden; padding: 8mm var(--px) 0; }}
  .strip {{ display: flex; align-items: center; gap: 3mm; font-size: 7pt; color: var(--muted); position: relative; }}
  .brand {{ display: inline-grid; place-items: center; width: 7.5mm; height: 7.5mm; background: var(--paper); color: var(--ink); font-family: var(--display); font-weight: 700; font-size: 7pt; border-radius: 1px; position: relative; overflow: hidden; }}
  .brand::after {{ content: ""; position: absolute; right: 0; bottom: 0; width: 2.2mm; height: 2.6mm; background: var(--red); clip-path: polygon(100% 0, 100% 100%, 0 100%); }}
  .strip .lbl {{ font-weight: 500; color: var(--fg); font-size: 7.6pt; }}
  .strip .for {{ margin-left: auto; color: var(--red-soft); font-weight: 500; font-size: 7.6pt; }}
  .tri {{ display: inline-block; width: 2.6mm; height: 3mm; background: var(--red); clip-path: polygon(100% 0, 100% 100%, 0 100%); }}
  .eyebrow {{ display: flex; align-items: center; gap: 2mm; font-size: 8pt; font-weight: 500; color: var(--red-soft); margin-top: 9mm; position: relative; }}
  h1 {{ font-size: 40pt; line-height: .92; letter-spacing: -.035em; font-weight: 500; margin-top: 3mm; position: relative; }}
  h1 em {{ font-style: normal; color: var(--red); }}
  .contact {{ display: grid; grid-template-columns: 1.35fr 1fr 1.1fr 1.2fr; margin-top: 6mm; border-top: 1px solid var(--rule-strong); position: relative; }}
  .contact > * {{ padding: 2.6mm 3mm 0 0; display: flex; flex-direction: column; gap: 1mm; }}
  .contact > * + * {{ padding-left: 3mm; border-left: 1px solid var(--rule); }}
  .label {{ font-size: 5.8pt; letter-spacing: .1em; text-transform: uppercase; font-weight: 700; color: var(--muted); }}
  .contact b {{ font-size: 8.2pt; font-weight: 600; }}
  .contact a b {{ border-bottom: 1px solid var(--red); padding-bottom: .3mm; width: fit-content; }}

  main {{ padding: 9mm var(--px) 0; }}
  main p, main li {{ font-size: 9.6pt; line-height: 1.62; color: var(--text); text-wrap: pretty; orphans: 3; widows: 3; }}
  main p {{ margin-bottom: 3.6mm; }}
  main p:first-child {{ color: var(--fg); }}
  main strong {{ color: var(--fg); font-weight: 600; }}
  ol.letter-list {{ margin: 0 0 4mm; padding: 0; list-style: none; counter-reset: r; }}
  ol.letter-list li {{ counter-increment: r; position: relative; padding: 2.6mm 0 2.6mm 11mm; border-top: 1px solid var(--rule); break-inside: avoid; }}
  ol.letter-list li:last-child {{ border-bottom: 1px solid var(--rule); }}
  ol.letter-list li::before {{ content: counter(r, decimal-leading-zero); position: absolute; left: 0; top: 2.9mm; font-family: var(--display); font-size: 8pt; color: var(--red-soft); }}
  .letter-sign {{ margin-top: 6mm; }}
  .letter-sign strong {{ font-family: var(--display); font-size: 13pt; font-weight: 500; letter-spacing: -.02em; }}

  .risks {{ margin: 8mm var(--px) 0; break-inside: avoid; }}
  .risks h2 {{ font-size: 13pt; font-weight: 500; letter-spacing: -.02em; padding-bottom: 2mm; border-bottom: 1px solid var(--rule-strong); margin-bottom: 3mm; display: flex; align-items: center; gap: 2mm; }}
  .risk-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; }}
  .risk {{ background: var(--card); border: 1px solid var(--rule); border-radius: 1px; }}
  .risk img {{ display: block; width: 100%; height: 38mm; object-fit: cover; object-position: 50% 100%; }}
  .risk h3 {{ font-size: 8.8pt; font-weight: 600; line-height: 1.25; padding: 2.6mm 3mm 3mm; }}
  .foot {{ margin-top: auto !important; margin-bottom: 6mm !important; display: flex; justify-content: space-between; align-items: center; margin: 8mm var(--px) 0; padding-top: 2.4mm; border-top: 1px solid var(--rule); font-size: 6.6pt; color: var(--muted); }}
  .foot .word {{ font-family: var(--display); font-weight: 500; font-size: 9pt; color: var(--fg); }}
  .foot .word span {{ color: var(--red); }}
</style></head><body>
<section class="page">
<div class="glow"></div>
<header>
  {strip.format('', '')}
  <p class="eyebrow"><span class="tri"></span>AI engineer, agent systems</p>
  <h1>Mukul<br>Namagiri<em>.</em></h1>
  <div class="contact">
    <a href="mailto:mukul.namagiri.pm@gmail.com"><span class="label">Email:</span><b>mukul.namagiri.pm@gmail.com</b></a>
    <div><span class="label">Mobile:</span><b>+91 95501 21741</b></div>
    <a href="https://github.com/Mukullight"><span class="label">Github:</span><b>github.com/Mukullight</b></a>
    <a href="{SITE}"><span class="label">Portfolio:</span><b>agent-systems-portfolio</b></a>
  </div>
</header>
<main>{first}</main>
{foot.format('', 1)}
</section>
<section class="page">
{strip.format(' p2', '<span class="for">AI engineer, agent systems</span>')}
<main class="p2">{second}</main>
<section class="risks"><h2><span class="tri"></span>The three problems I care about most</h2><div class="risk-row">{problems}</div></section>
{foot.format(f'<a href="{SITE}">{SITE[8:-1]}</a>', 2)}
</section>
<script>document.fonts.ready.then(() => {{ document.title += '|' + [...document.querySelectorAll('.page')].map(p => Math.max(0, Math.ceil(p.querySelector('.foot').getBoundingClientRect().bottom - p.getBoundingClientRect().bottom))).join(); }});</script>
</body></html>'''


def chrome(tmp, *args):
    return subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--allow-file-access-from-files', f'--user-data-dir={tmp / "chrome"}',
                           '--virtual-time-budget=5000', *args], check=True, capture_output=True, text=True).stdout


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        page = tmp / 'letter.html'
        page.write_text(html(tmp), encoding='utf-8')
        spill = [int(n) for n in re.search(r'<title>[^|]*\|([\d,]+)</title>', chrome(tmp, '--dump-dom', page.as_uri())).group(1).split(',')]
        if any(spill):
            sys.exit(f'The letter does not fit: pages run over by {spill} px. Trim docs/about_me/me.md.')
        # print without the measuring script, so the PDF title stays clean
        page.write_text(re.sub(r'<script>.*?</script>', '', page.read_text(encoding='utf-8'), flags=re.S), encoding='utf-8')
        chrome(tmp, '--no-pdf-header-footer', f'--print-to-pdf={OUT}', page.as_uri())
    print('wrote', OUT.relative_to(HERE.parent))

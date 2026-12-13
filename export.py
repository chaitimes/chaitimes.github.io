from pathlib import Path
import base64

root = Path(__file__).resolve().parent
s = (root / 'index.html').read_text(encoding='utf-8')
css = (root / 'visual.css').read_text(encoding='utf-8')

for f in ['tea.jpg', 'city.jpg', 'hero-main.jpg', 'bg-spice.jpg', 'shop-kuramae.jpg']:
    p = root / f
    if p.exists():
        b64 = base64.b64encode(p.read_bytes()).decode()
        css = css.replace('url(' + f + ')', 'url(data:image/jpeg;base64,' + b64 + ')')

s = s.replace('<link rel="stylesheet" href="visual.css">', '<style>' + css + '</style>')

for f in ['affiliate_config.js', 'shops.js', 'editorial.js', 'news.js', 'app.js']:
    p = root / f
    if p.exists():
        js = p.read_text(encoding='utf-8').replace('</script', '<\\/script')
        s = s.replace('<script src="' + f + '"></script>', '<script>' + js + '</script>')

(root.parent / 'TokyoChai.html').write_text(s, encoding='utf-8')
print('Exported TokyoChai.html successfully')

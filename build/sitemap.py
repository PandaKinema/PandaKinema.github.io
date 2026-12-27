# サイトマップ(sitemap.xml)を作る:Google などの検索エンジンに「このサイトにはこのページがあります」と伝える一覧
# トップ・作品ページ(games/ にあるもの)・遊びかた説明書(日本語版・英語版)・PLAY&TOOLS のツール(このサイトの中にあるもの)を載せます
# 日本語版と英語版の対応(hreflang)は、各説明書ページの <link rel="alternate"> に書いてあります
# GitHub Actions が保存のたびに動かすので、作品やツールが増えても自動で追加されます
import os, subprocess, yaml
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = 'https://pandakinema.com/'

def load(n):
    with open(os.path.join(ROOT, 'content', n + '.yml'), encoding='utf-8') as f:
        return yaml.safe_load(f) or []

def lastmod(path):   # そのページを最後に更新した日(git の記録から)。わからなければ書かない
    try:
        d = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', path], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return d or None
    except Exception:
        return None

pages = [('', 'index.html')]   # (URL のうしろ, もとのファイル)
games_dir = os.path.join(ROOT, 'games')
for key in sorted(os.listdir(games_dir)):
    if os.path.isfile(os.path.join(games_dir, key, 'index.html')):
        pages.append(('games/%s/' % key, 'games/%s/index.html' % key))
for key in sorted(os.listdir(games_dir)):   # 遊びかた説明書(WEB版)の日本語版
    if os.path.isfile(os.path.join(games_dir, key, 'rules', 'index.html')):
        pages.append(('games/%s/rules/' % key, 'games/%s/rules/index.html' % key))
for key in sorted(os.listdir(games_dir)):   # 遊びかた説明書(WEB版)の英語版(rules/en/)
    if os.path.isfile(os.path.join(games_dir, key, 'rules', 'en', 'index.html')):
        pages.append(('games/%s/rules/en/' % key, 'games/%s/rules/en/index.html' % key))
if os.path.isfile(os.path.join(ROOT, 'rules', 'index.html')):
    pages.append(('rules/', 'rules/index.html'))
if os.path.isfile(os.path.join(ROOT, 'about', 'index.html')):   # ABOUT のページ(パンダキネマについて・お問い合わせ)
    pages.append(('about/', 'about/index.html'))
for t in load('tools'):   # ツールはこのサイトの中にあるものだけ
    u = (t.get('url') or '').strip()
    if u.startswith(SITE_URL):
        rel = u[len(SITE_URL):]
        f = rel + 'index.html' if (rel == '' or rel.endswith('/')) else rel
        if os.path.isfile(os.path.join(ROOT, f)) and all(p[0] != rel for p in pages):
            pages.append((rel, f))

lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for rel, f in pages:
    lm = lastmod(f)
    lines.append('  <url><loc>%s</loc>%s</url>' % (escape(SITE_URL + rel), '<lastmod>%s</lastmod>' % lm if lm else ''))
lines.append('</urlset>')
open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('sitemap.xml', len(pages), 'pages')

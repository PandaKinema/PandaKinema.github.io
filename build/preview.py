# 確認用のプレビュー(https://pandakinema.com/preview/)を作る
# 大きめの変更を本番に入れる前に、いまの content/ と build/ で組み立てたページを「本番とは別の場所」で見るためのもの。
#
#   1) いつもの順でページを組み立てる(build.py → news_cards.py → game_pages.py → rules.py)
#   2) python build/preview.py DIR     → DIR に preview/ の中身を書き出す(トップ・作品ページ・遊びかた説明書)
#      手で作ってあるページ(404・ビビル文字ジェネレータ・カードモックツクールの使い方ガイド)も、見た目の確認用に写しを置く
#   3) DIR の中身を main の preview/ に置く(content/ や build/ は main に入れない → 本番のページは変わらない)
#
# 本番との違い:
#   ・画像は本番の /img/ をそのまま使う(preview/ には画像を置かない)
#   ・ページどうしのリンクは preview/ の中で完結する(ツールや外部サイトへのリンクは本番のまま)
#   ・検索に出ないようにする(noindex)。アクセス解析(Googleアナリティクス)は外す
#   ・左下に「PREVIEW」の印が出る
# 確認が終わったら preview/ フォルダごと消す。GitHub Actions はこのファイルを動かさない。
import glob, os, posixpath, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = '/preview/'
IMG = re.compile(r'(?<![\w/.:])(?:\.\./)*img/(?=[\w.\-/]+\.(?:png|webp|jpg|jpeg|gif|svg|mp4))')
GA = re.compile(r'[ \t]*(?:<!--[^\n]*アナリティクス[^\n]*-->\n[ \t]*)?<script async src="https://www\.googletagmanager\.com/gtag/js\?id=[^"]+"></script>\n[ \t]*<script>window\.dataLayer=[^\n]*</script>\n')
BADGE = ('<div class="pv-badge" aria-hidden="true">PREVIEW</div>\n'
         '<style>.pv-badge{position:fixed;left:calc(8px + env(safe-area-inset-left,0px));bottom:calc(8px + env(safe-area-inset-bottom,0px));z-index:95;padding:5px 8px;border-radius:4px;'
         'background:rgba(0,0,0,.72);color:#fff;font:800 10px/1 -apple-system,BlinkMacSystemFont,"Helvetica Neue",sans-serif;letter-spacing:.12em;pointer-events:none;box-shadow:0 0 0 1px rgba(255,255,255,.35)}</style>\n')


def pages():
    out = ['index.html', 'rules/index.html', 'about/index.html']
    for pat in ('games/*/index.html', 'games/*/rules/index.html', 'games/*/rules/en/index.html'):
        out += sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, pat)))
    return out


# 手で作ってあるページ(組み立ての対象外)。共通のヘッダーとフッターの確認用に、写しを preview/ に置く
STATIC = ['404.html', 'bibilu-moji/index.html', 'card-mock-maker/guide/index.html']
STATIC_GA = re.compile(r'[ \t]*<script async src="https://www\.googletagmanager\.com/gtag/js\?id=[^"]+"></script>\n[ \t]*<script>window\.dataLayer=[^\n]*</script>\n')


def convert_static(s, rel):
    """手で作ってあるページの写し。画像やファイルは本番のものを指す。サイトの中へのリンクは preview/ の中へ"""
    here = '/' + (posixpath.dirname(rel) + '/' if posixpath.dirname(rel) else '')
    def absolute(m):      # このページから見た書き方(img/a.png, ../icon.svg)→ 本番の場所(/card-mock-maker/guide/img/a.png)
        u = m.group(3)
        if not u or re.match(r'(?:[a-z][a-z0-9+.\-]*:|/|#|\?)', u, re.I):
            return m.group(0)
        path = posixpath.normpath(posixpath.join(here, u))
        if u.endswith('/') and not path.endswith('/'):
            path += '/'
        return '%s=%s%s%s' % (m.group(1), m.group(2), path, m.group(2))
    s = re.sub(r'\b(src|href|poster)=(["\'])([^"\']*)\2', absolute, s)
    inside = ('/games/', '/rules/', '/about/', '/bibilu-moji/', '/card-mock-maker/guide/')
    def a(m):
        def h(k):
            u = k.group(2)
            if u == '/' or u.startswith('/#') or (u.startswith(inside) and (u.split('#')[0].endswith('/'))):
                return k.group(1) + BASE + u[1:]
            return k.group(0)
        return re.sub(r'(\shref=")(/[^"]*)', h, m.group(0))
    s = re.sub(r'<a\b[^>]*>', a, s)
    s, n = STATIC_GA.subn('', s)
    assert n == 1, 'アクセス解析のタグが見つかりません(%s: %d)' % (rel, n)
    s = s.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n  <meta name="robots" content="noindex,nofollow">', 1)
    assert 'noindex,nofollow' in s
    s = s.replace('</body>', BADGE + '</body>', 1)
    return s


def convert(s):
    s = IMG.sub('/img/', s)   # 画像は本番のものを使う
    # このサイトの中のページへ、絶対の書き方で張ってあるリンク(<a> だけ)は preview/ の中へ
    def a(m):
        t = m.group(0)
        t = re.sub(r'(\s(?:href|data-href-en)=")https://pandakinema\.com/((?:games|rules|about)/[^"]*)?(?=["#])', lambda k: k.group(1) + BASE + (k.group(2) or ''), t)
        t = re.sub(r'(\s(?:href|data-href-en)=")/((?:games|rules|about)/)', lambda k: k.group(1) + BASE + k.group(2), t)
        t = t.replace('href="https://pandakinema.com/bibilu-moji/"', 'href="' + BASE + 'bibilu-moji/"')   # 写しを置いてあるツール
        return t
    s = re.sub(r'<a\b[^>]*>', a, s)
    s, n = GA.subn('', s)
    assert n == 1, 'アクセス解析のタグが見つかりません(%d)' % n
    s = s.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n  <meta name="robots" content="noindex,nofollow">', 1)
    assert 'noindex,nofollow' in s
    s = s.replace('</body>', BADGE + '</body>', 1)
    return s


def main():
    dst = os.path.abspath(sys.argv[1])
    for rel in pages():
        s = convert(open(os.path.join(ROOT, rel), encoding='utf-8').read())
        out = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(s)
    for rel in STATIC:
        s = convert_static(open(os.path.join(ROOT, rel), encoding='utf-8').read(), rel)
        out = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(s)
    open(os.path.join(dst, 'README.txt'), 'w', encoding='utf-8').write(
        'ここは確認用のプレビューです(本番のページではありません)。\nbuild/preview.py が作ります。確認が終わったら、このフォルダごと消してください。\n')
    print('preview: %d ページ(組み立て %d + 手で作ったページの写し %d)→ %s' % (len(pages()) + len(STATIC), len(pages()), len(STATIC), dst))


if __name__ == '__main__':
    main()

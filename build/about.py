# ABOUT のページ(about/index.html)を作る:パンダキネマについて・主宰・沿革・リンク・お問い合わせ
#   python build/about.py
# もとになるもの
#   ・build/about_template.html … ページの形(見た目もここ)
#   ・content/site.yml          … 紹介文(about_ja / _en)、主宰(member_〜)、SNS や通販のURL、メール
#   ・content/history.yml       … 沿革(年・月・できごと)。できごとの中の {trico} などは、作品ページへのリンクつきの題になる
#   ・content/games.yml         … 作品名と作品ページの場所({key} の行き先)
# ヘッダー・CONTENTS・フッターは、ほかのページと同じ共通パーツ(build/parts.py)。
# 2026-12-27 に、トップの ABOUT の欄をこのページに切り分けた(本人「アバウトは切り分けよう。お問い合わせも一緒でいい」
# 「aboutページ作るならトップのそれはいらない」)。ヘッダーの ABOUT、フッターの ABOUT・CONTACT は、このページへ来る。
import html as H, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts   # 共通パーツ(ヘッダー・CONTENTS・フッター)
import rules   # 文節で折り返す道具(phrase)と、画像の場所を入れる道具(fill_imgs)を借りる

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = 'https://pandakinema.com/'
NOBREAK = rules.NOBREAK + ['作品として']   # 途中で折り返さない言葉(トップにあったときと同じ)
e = lambda v: H.escape(str(v or ''), quote=True)


def lines(v):
    return [l.strip() for l in str(v or '').replace('\r\n', '\n').split('\n') if l.strip()]


def L(ja, en):
    """日本語と英語を両方持たせる(表示中の言語の側だけが出る)。英語が空なら日本語をそのまま"""
    if not en or en == ja:
        return ja
    return '<span class="ja" lang="ja">%s</span><span class="en" lang="en">%s</span>' % (ja, en)


def img(v):
    """content の画像の書きかた(img/site/a.png)→ テンプレートの {{img:site/a.png}}"""
    return '{{img:%s}}' % str(v).split('img/', 1)[-1]


def about_html(ja, en):
    """紹介文。「。」で終わる行までが1文。文の途中の改行は、その文が1行に入りきらないときだけ出る
    (1文を .ln=1行の箱に、改行で分けたかたまりを .pt=inline-block に。build/build.py にあった TWS と同じ考え方)"""
    sents, cur = [], []
    for l in lines(ja):
        cur.append(l)
        if re.search(r'[。!！?？]$', l):
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    j = ''.join('<span class="ln">%s</span>' % ''.join('<span class="pt">%s</span>' % rules.phrase(e(p), NOBREAK) for p in s) for s in sents)
    en_ = ''.join('<span class="ln">%s</span>' % e(l) for l in lines(en))
    return L(j, en_)


def history_html(items, games):
    """沿革の行。1件=1行(年月ごと。同じ年でも行を分ける。2026-12-27 本人)。{key} は作品名のリンクに"""
    def name(key, lang):
        g = games.get(key)
        if not g:
            print('お知らせ:沿革の {%s} に当たる作品がありません(content/games.yml の key を書いてください)' % key)
            return None, None
        return (g.get('name') if lang == 'ja' else parts._title_en(key, g.get('name'))), '{{root}}' + str(g.get('page') or 'games/%s/' % key)

    def line(text, lang):
        out, cur = [], None      # 日本語:『題』と、そのあとの言葉(「を発行」など)を1つのかたまりにして、題の途中や「を」の前で折り返さない
        for t in re.split(r'(\{[a-z0-9_\-]+\})', text):
            if not t:
                continue
            m = re.fullmatch(r'\{([a-z0-9_\-]+)\}', t)
            nm, href = name(m.group(1), lang) if m else (None, None)
            if m and nm:
                a = '<a href="%s">%s</a>' % (e(href), e(nm))
                if lang == 'ja':
                    cur = ['『%s』' % a]; out.append(cur)
                else:
                    out.append([a])
            else:
                seg = rules.phrase(e(t), NOBREAK) if lang == 'ja' else e(t)
                if lang == 'ja' and cur is not None:
                    cur.append(seg)
                else:
                    out.append([seg])
        if lang == 'ja':
            return ''.join(('<i>%s</i>' % ''.join(c)) if c[0].startswith('『') else ''.join(c) for c in out)
        return ''.join(''.join(c) for c in out)

    def body(text, lang):
        ls = [line(l, lang) for l in lines(text)]
        return ls[0] if len(ls) == 1 else ''.join('<span class="l">%s</span>' % l for l in ls)

    rows = []
    for it in items or []:
        y, mth = it.get('year'), it.get('month')
        if not y or not it.get('text_ja'):
            continue
        date = '%s.%s' % (int(y), int(mth)) if mth else '%s' % int(y)
        ja = body(it.get('text_ja'), 'ja')
        en = body(it.get('text_en'), 'en') if it.get('text_en') else ''
        rows.append('      <div><dt>%s</dt><dd>%s</dd></div>' % (date, L(ja, en)))
    return '\n'.join(rows)


def page():
    site = rules.load(os.path.join(ROOT, 'content', 'site.yml')) or {}
    games = {g['key']: g for g in (rules.load(os.path.join(ROOT, 'content', 'games.yml')) or [])}
    hist = rules.load(os.path.join(ROOT, 'content', 'history.yml')) or []
    t = rules.read(os.path.join(ROOT, 'build', 'about_template.html'))

    ext = ' target="_blank" rel="noopener"'
    arrow = '<i aria-hidden="true">↗</i>'
    copy = ('<img class="ab-copy" src="%s" alt="%s" width="1600" height="157">' % (img(site['brand_copy_image']), e(site.get('brand_copy_ja')))) if site.get('brand_copy_image') else ''
    handle = (re.search(r'(?:x|twitter)\.com/(\w+)', str(site.get('member_x') or '')) or [None, ''])[1]
    name_ja, name_en = e(site.get('member_name_ja')), e(site.get('member_name_en') or site.get('member_name_ja'))
    member_x = ('<a class="ab-x" href="%s"%s aria-label="%sのX @%s" aria-label-en="%s on X @%s"><img src="{{img:site/icon_x_mark.svg}}" alt="">@%s</a>' % (
        e(site.get('member_x')), ext, name_ja, e(handle), name_en, e(handle), e(handle))) if handle else ''
    ava = site.get('member_icon') or site.get('icon')
    sns = ''.join('<a class="soc%s" href="%s"%s aria-label="%s"><img src="{{img:site/%s}}" alt=""></a>' % (cls, e(site.get(k)), ext, lab, pic)
                  for k, lab, pic, cls in (('x', 'X', 'icon_x.svg', ' dk'), ('note', 'note', 'icon_note.svg', '')) if site.get(k))
    shops = ''.join('<a class="wb" href="%s"%s>%s%s</a>' % (e(site.get(k)), ext, L(ja, en), arrow)
                    for k, ja, en in (('booth', '公式通販(BOOTH)', 'Shop (BOOTH)'), ('gamemarket', 'ゲームマーケット', 'Game Market')) if site.get(k))
    first = ''.join(lines(site.get('about_ja'))[:2]) or 'パンダキネマは、世界観から遊びまでをひとつの作品としてつくる創作レーベルです。'
    og = str(site.get('ogp_image') or '')
    v = {
        'description': e(first + '主宰のプロフィール、沿革、SNS、お問い合わせ先を載せています。'),
        'og_image': (SITE_URL + 'img/' + og.split('img/', 1)[-1]) if og else '',
        'site_header': parts.site_header('{{root}}', '{{shop}}', '{{img:site/logo_icon.png}}', gut=True, cap=False, logo_size=True, home_label=True, lang='button'),
        'logo': '<img class="ab-logo" src="%s" alt="パンダキネマ" alt-en="Panda Kinema" width="1200" height="244">' % img(site.get('about_logo') or 'img/site/logo_kana.png'),
        'logo_head': '<img class="ab-logo-h" src="%s" alt="パンダキネマ" alt-en="Panda Kinema" width="1200" height="244">' % img(site.get('about_logo') or 'img/site/logo_kana.png'),
        'copy': copy,
        'about': about_html(site.get('about_ja'), site.get('about_en')),
        'member_label': e(site.get('member_label') or 'DIRECTOR'),
        'member_ava': ('<span class="ab-ava"><img src="%s" alt="" width="480" height="480"></span>' % img(ava)) if ava else '',
        'member_name': L(name_ja, name_en),
        'member_x': member_x,
        'member_role': e(site.get('member_role')),
        'member_bio': L('<br>'.join(rules.phrase(e(l), NOBREAK) for l in lines(site.get('member_bio_ja'))), '<br>'.join(e(l) for l in lines(site.get('member_bio_en')))),
        'history': history_html(hist, games),
        'sns': sns, 'shops': shops, 'mail': e(site.get('mail')),
        'contents': parts.contents('{{root}}', 'class'),
        'footer_nav': parts.footer_nav('{{root}}', 'class'),
    }
    p = re.sub(r'\{\{(?!img:|root\}|shop\})(\w+)\}\}', lambda m: str(v[m.group(1)]), t)
    p = p.replace('{{root}}', '../').replace('{{shop}}', e(site.get('booth')))
    if not og:
        p = re.sub(r'<meta property="og:image"[^>]*>\n', '', p)
    p = p.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '')
    p = rules.fill_imgs(p, '../img/', set())
    assert '{{' not in p, re.findall(r'\{\{[^}]*\}\}', p)[:3]
    return parts.label_attrs(p, 'live', 'ABOUT')   # 読み上げ用の言葉の英語(data-en-〜)。入れかえは parts.LABEL_JS


def main():
    dst = os.path.join(ROOT, 'about', 'index.html')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'w', encoding='utf-8').write(page())
    print('about/index.html を作りました')


if __name__ == '__main__':
    main()

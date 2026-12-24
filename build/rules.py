# 遊びかた説明書(WEB版)を作る
#   content/rules/<key>/meta.yml  … 色・ロゴ・人数・表紙の文(表紙と目次の材料)
#   content/rules/<key>/body.html … 章(<section class="panel" id="...">)を並べたもの。動画・更新履歴・目次は自動
#   content/rules/<key>/extra.css … その作品の図だけで使う見た目
#   content/pages/<key>.yml の rules_history … 更新履歴(編集画面の「作品ページ」から足せる)
#   build/rules/common.css, shell.html … 全作品共通の見た目と枠
# 画像は {{img:parts/bc_7.webp}} のように img/ からの道のりで書く。
#
#
# 日本語版と英語版は別のURL(元の原稿は日英を並べた1つのまま):
#   games/<key>/rules/     … 日本語版(class="ja" だけ残す。URLは昔から変えない:印刷した説明書のQRが指している)
#   games/<key>/rules/en/  … 英語版(class="en" だけ残す)
#   原稿で日本語だけ・英語だけにしたいところは、class="ja" / class="en" を付けた要素に入れる(片方の版にだけ出る)
#   図の読み上げ用の説明は aria-label="日本語" aria-label-en="English" のように書く(alt-en / title-en も同じ)
#
#   python build/rules.py                 → games/<key>/rules/index.html, games/<key>/rules/en/index.html, rules/index.html(一覧)
#   python build/rules.py --preview DIR   → 確認用(画像ごと DIR に書き出す)
import hashlib, html as H, os, re, shutil, sys
import yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import media   # 画像の置き場(名前だけで書いた画像も見つける)
import parts   # 共通パーツ(フッターの案内)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = 'https://pandakinema.com/'
TPL = os.path.join(ROOT, 'build', 'rules')
SRC = os.path.join(ROOT, 'content', 'rules')
IMG = os.path.join(ROOT, 'img')

try:   # 日本語の改行を文節の切れ目で(BudouX)。入っていなければ改行の調整なしで作る
    import budoux
    PARSER = budoux.load_default_japanese_parser()
except ImportError:
    PARSER = None
    print('budoux がないので、改行の調整なしで作ります(pip install budoux)')

JA = re.compile(r'[぀-ヿ㐀-鿿]')
TAG = re.compile(r'<(/?)([a-zA-Z0-9]+)\b[^>]*?(/?)>')
VOID = {'br', 'img', 'wbr', 'meta', 'link', 'input', 'hr', 'source'}
NOBREAK = ['遊び方', '遊びかた', '捨て札', '手札', '山札', '場札', 'ダミー山札', 'ダミープレイヤー', '天罰マーク', '順位処理', '数字カード', 'トゥーパ トークン',
           '遊びかた説明書', 'ラウンド勝利マーカー', 'リードプレイヤー', 'トリコマーカー', 'リードプレイヤーマーカー', '仮想プレイヤー']
WARN_ICON = ('<svg viewBox="0 0 22 20" aria-hidden="true"><path d="M11 1.2 21 18.8H1z" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
             '<path d="M11 6.6v6.2" stroke="var(--head)" stroke-width="2.4" stroke-linecap="round"/><circle cx="11" cy="15.6" r="1.4" fill="var(--head)"/></svg>')
MARKS = {'rule': ('ルール変更', 'Rule change'), 'errata': ('訂正', 'Correction')}
GENERATED = '<!-- このページは build/rules.py が content/rules/%s/ から自動で作ります。直接編集しないでください -->'
CLS = re.compile(r'\bclass="([^"]*)"')
ATTR_EN = re.compile(r'\s(aria-label|alt|title)-en="([^"]*)"')
JA_ATTR = re.compile(r'\s(aria-label|alt|title)="([^"]*[぀-ヿ㐀-鿿][^"]*)"')


def load(path):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def read(path, default=''):
    return open(path, encoding='utf-8').read() if os.path.isfile(path) else default


# ---------- 改行(文節の切れ目に <wbr>) ----------
def close_of(s, name, start):
    depth = 1
    for m in TAG.finditer(s, start):
        if m.group(2).lower() != name or name in VOID:
            continue
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.start(), m.end()
    raise ValueError('閉じタグがない: ' + name)


def phrase(inner, nobreak):
    if PARSER is None or not JA.search(re.sub(r'<[^>]+>', '', inner)):
        return inner
    out = PARSER.translate_html_string(inner)
    out = out.replace('<span style="word-break: keep-all; overflow-wrap: anywhere;">', '<span class="bx">', 1)
    out = out.replace('​', '<wbr>')
    out = re.sub(r'<wbr>(?=(?:</?(?:em|b|span)[^>]*>)*[!?！？)）」』、。・…ー〜~])', '', out)   # 閉じかっこ・句読点の前では折り返さない
    out = re.sub(r'(?<=[(（「『〔])((?:<[^>]+>)*)<wbr>', r'\1', out)                                 # 開きかっこのあとでも
    for w in sorted(nobreak, key=len, reverse=True):   # ゲームの用語は途中で折り返さない
        out = re.sub('(?:<wbr>)?'.join(map(re.escape, w)), w, out)
    return out


def phrase_all(src, nobreak):
    """class="ja" の要素(と ul.ja / ol.ja / dl.ja の中)の中身に <wbr> を入れる。目次は除く"""
    start = src.index('<body>')
    toc0 = src.find('<nav class="toc"'); toc1 = src.find('</nav>', toc0) if toc0 >= 0 else -1
    spans = []
    for m in TAG.finditer(src, start):
        if m.group(1) or m.group(3):
            continue
        name = m.group(2).lower()
        if name in ('script', 'style'):
            continue
        cls = re.search(r'class="([^"]*)"', m.group(0))
        if not cls or 'ja' not in cls.group(1).split() or (toc0 >= 0 and toc0 <= m.start() <= toc1):
            continue
        c0, _ = close_of(src, name, m.end())
        if name in ('ul', 'ol', 'dl'):
            for li in re.finditer(r'<(li|dt|dd)\b[^>]*>', src[m.end():c0]):
                a = m.end() + li.end(); b, _ = close_of(src, li.group(1), a)
                spans.append((a, b))
        else:
            spans.append((m.end(), c0))
    spans.sort()
    out, last = [], 0
    for a, b in spans:
        if a < last:
            continue
        out.append(src[last:a]); out.append(phrase(src[a:b], nobreak)); last = b
    out.append(src[last:])
    return ''.join(out)


# ---------- 日本語版・英語版に分ける ----------
def strip_lang(src, drop):
    """<body> から後ろで、class に drop(ja / en)を含む要素を中身ごと取り除く"""
    start = src.index('<body')
    out, pos = [src[:start]], start
    for m in TAG.finditer(src, start):
        if m.start() < pos or m.group(1):
            continue
        c = CLS.search(m.group(0))
        if not c or drop not in c.group(1).split():
            continue
        name = m.group(2).lower()
        end = m.end() if (m.group(3) or name in VOID) else close_of(src, name, m.end())[1]
        out.append(src[pos:m.start()])
        pos = end
    out.append(src[pos:])
    return ''.join(out)


def swap_attrs(src, lang):
    """aria-label-en / alt-en / title-en:英語版ではその値に差し替え、日本語版では消すだけ"""
    def tag(m):
        t = m.group(0)
        if '-en="' not in t:
            return t
        pairs = ATTR_EN.findall(t)
        t = ATTR_EN.sub('', t)
        if lang == 'en':
            for a, v in pairs:
                t = re.sub(r'(\s%s=")[^"]*(")' % a, lambda mm, v=v: mm.group(1) + v + mm.group(2), t, count=1)
        return t
    return re.sub(r'<[a-zA-Z][^<>]*>', tag, src)


def localize(p, lang, key, info):
    """日英を並べたページ p から、その言語だけのページを作る(頭の部分の文言・URL・言語の切り替えも)"""
    ja, en = info['url_ja'], info['url_en']
    head = {
        'ja': dict(head_title='%s 遊びかた説明書(WEB版) | パンダキネマ' % info['title_ja'],
                   head_desc='%sの遊びかた説明書(WEB版)。%s。英語版もあります。' % (info['title_ja'], info['toc_ja']),
                   og_desc='%sの遊びかた説明書(WEB版)。英語版もあります。' % info['title_ja'],
                   page_url=ja, og_locale='ja_JP', og_locale_alt='en_US',
                   href_ja='./', href_en='en/', cur_ja=' aria-current="page"', cur_en=''),
        'en': dict(head_title='%s How to Play (Web edition) | Panda Kinema' % info['title_en'],
                   head_desc='How to play %s (Web edition): %s. Also available in Japanese.' % (info['title_en'], info['toc_en']),
                   og_desc='How to play %s (Web edition). Also available in Japanese.' % info['title_en'],
                   page_url=en, og_locale='en_US', og_locale_alt='ja_JP',
                   href_ja='../', href_en='./', cur_ja='', cur_en=' aria-current="page"'),
    }[lang]
    for k in ('head_title', 'head_desc', 'og_desc'):
        head[k] = H.escape(head[k])
    head.update(lang=lang, url_ja=ja, url_en=en)
    for k, v in head.items():
        p = p.replace('{{%s}}' % k, v)
    p = strip_lang(p, 'en' if lang == 'ja' else 'ja')
    p = swap_attrs(p, lang)
    if lang == 'en':   # 英語版に日本語の読み上げ説明が残っていたら知らせる(aria-label-en などを足す)
        body = re.sub(r'<(script|style)\b.*?</\1>', '', p[p.index('<body'):], flags=re.S)
        for a, v in sorted(set(JA_ATTR.findall(body))):
            print('  英語版に日本語の %s が残っています(%s-en を足してください): %s  [%s]' % (a, a, v[:40], key))
    return p


# ---------- 目次 ----------
def make_toc(body):
    items, plain, plain_en = [], [], []
    secs = list(re.finditer(r'<section\b[^>]*\bid="([^"]+)"[^>]*>', body))
    for i, m in enumerate(secs):
        end = secs[i + 1].start() if i + 1 < len(secs) else len(body)
        chunk = body[m.start():end]
        t = re.search(r'data-toc="([^"]*)"', m.group(0))
        if t:
            ja, _, en = t.group(1).partition('|')
            en = en or ja
            label = '<span class="ja">%s</span><span class="en">%s</span>' % (ja, en)
        else:
            h = re.search(r'<h2\b[^>]*>(.*?)</h2>', chunk, re.S) or re.search(r'class="warn-t"[^>]*>(.*?)</p>', chunk, re.S)
            label = re.sub(r'<svg.*?</svg>', '', h.group(1), flags=re.S).strip()
            ja = re.sub(r'<[^>]+>', '', re.search(r'<span class="ja">(.*?)</span>', label).group(1)) if 'class="ja"' in label else re.sub(r'<[^>]+>', '', label)
            en = re.sub(r'<[^>]+>', '', re.search(r'<span class="en">(.*?)</span>', label).group(1)) if 'class="en"' in label else ja
        plain.append(ja)
        plain_en.append(H.unescape(en))
        sub = ''
        steps = re.findall(r'<li class="step[^"]*" id="([^"]+)"[^>]*>.*?<span class="snum"[^>]*><b>([^<]+)</b>', chunk, re.S)
        if steps:
            sub = '\n          <div class="sub" aria-label="手順" aria-label-en="Steps">' + ''.join('<a href="#%s">%s</a>' % s for s in steps) + '</div>'
        items.append('        <li><a href="#%s">%s</a>%s</li>' % (m.group(1), label, sub))
    return items, plain, plain_en


# ---------- 更新履歴(作品ページの編集画面の rules_history。なければ meta.yml の history) ----------
def history_of(key, meta):
    page = load(os.path.join(ROOT, 'content', 'pages', key + '.yml')) if os.path.isfile(os.path.join(ROOT, 'content', 'pages', key + '.yml')) else {}
    rows = []
    for h in page.get('rules_history') or []:
        if not h or not h.get('date') or not h.get('text_ja'):
            continue
        rows.append(dict(date=str(h['date'])[:10].replace('-', '.'), mark=h.get('mark') or '', ja=str(h['text_ja']).strip(), en=str(h.get('text_en') or '').strip()))
    if not rows:
        for h in meta.get('history') or []:
            rows.append(dict(date=str(h['date']).replace('-', '.'), mark='errata' if h.get('errata') else 'rule' if h.get('rule_change') else '', ja=h['ja'], en=h.get('en') or ''))
    return rows


def history_html(rows):
    out = []
    for h in rows:
        mk = MARKS.get(h['mark'])
        badge = '<span class="chg"><span class="ja">%s</span><span class="en">%s</span></span>' % mk if mk else ''
        out.append('          <li><time datetime="%s">%s</time><span>%s<span class="ja">%s</span><span class="en">%s</span></span></li>' % (
            h['date'].replace('.', '-'), h['date'], badge, H.escape(h['ja']), H.escape(h['en'] or h['ja'])))
    return '\n'.join(out)


# ---------- 画像 ----------
def img_file(path):
    p = os.path.join(IMG, path)
    if not os.path.isfile(p):
        raise FileNotFoundError('画像がない: img/' + path)
    return p


_md5 = {}
def bust(path):
    f = img_file(path)
    if f not in _md5:
        _md5[f] = hashlib.md5(open(f, 'rb').read()).hexdigest()[:8]
    return path + '?v=' + _md5[f]


def fill_imgs(p, prefix, used):
    def rep(m):
        path = m.group(1)
        used.add(path)
        return prefix + bust(path)
    return re.sub(r'\{\{img:([^}]+)\}\}', rep, p)


# ---------- 1作品 ----------
def keys():
    order = [g['key'] for g in (load(os.path.join(ROOT, 'content', 'games.yml')) or [])]
    have = [k for k in os.listdir(SRC) if os.path.isfile(os.path.join(SRC, k, 'meta.yml'))] if os.path.isdir(SRC) else []
    return [k for k in order if k in have] + sorted(k for k in have if k not in order)


def series_band(meta):
    """シリーズ(ミニシアター):タイトルの上に、黒い帯に白いシリーズのロゴ。ロゴがなければ文字で"""
    if not meta.get('series'):
        return ''
    if meta.get('series_logo'):
        return '        <p class="series"><img src="{{img:%s}}" alt="%s"></p>\n' % (meta['series_logo'], H.escape(meta['series']))
    return '        <p class="series">%s</p>\n' % H.escape(meta['series'])


def build_page(key):
    d = os.path.join(SRC, key)
    meta = load(os.path.join(d, 'meta.yml'))
    body = read(os.path.join(d, 'body.html')).replace('{{warn_icon}}', WARN_ICON)
    extra = read(os.path.join(d, 'extra.css'))
    shell = read(os.path.join(TPL, 'shell.html'))
    common = read(os.path.join(TPL, 'common.css'))
    page_yml = load(os.path.join(ROOT, 'content', 'pages', key + '.yml')) if os.path.isfile(os.path.join(ROOT, 'content', 'pages', key + '.yml')) else {}

    # 注意(印刷した説明書と同じ内容):本文の <div class="cautions">…</div> を、更新履歴のあと(いちばん最後)に出す。目次には出さない
    cautions = ''
    cm = re.search(r'\n[ \t]*(?:<!--[^\n]*-->\n[ \t]*)?<div class="cautions">.*?\n[ \t]*</div>\n', body, flags=re.S)
    if cm:
        cautions = cm.group(0).lstrip('\n')
        body = body[:cm.start()] + '\n' + body[cm.end():]

    toc_items, toc_plain, toc_plain_en = make_toc(body)
    toc_items.append('        <li><a href="#history"><span class="ja">更新履歴</span><span class="en">Updates</span></a></li>')
    hist = history_of(key, meta)

    # 遊び方動画:youtube を入れた作品だけ「動画で見る」を出す(準備中の作品は章ごと出さない)
    yt = meta.get('youtube')
    video = ''
    if yt:
        toc_items.insert(0, '        <li><a href="#video"><span class="ja">動画で見る</span><span class="en">Video</span></a></li>')
        video = ('      <section class="panel" id="video" aria-labelledby="h-video">\n'
                 '        <h2 id="h-video"><span class="ja">動画で見る</span><span class="en">Watch the Video</span></h2>\n'
                 '        <div class="screen"><iframe src="https://www.youtube-nocookie.com/embed/%s" title="%s 遊び方動画" title-en="%s how-to-play video" '
                 'allow="encrypted-media; picture-in-picture" allowfullscreen loading="lazy" style="position:absolute;inset:0;width:100%%;height:100%%;border:0"></iframe></div>\n'
                 '      </section>\n') % (H.escape(yt), H.escape(meta['title_ja']), H.escape(meta['title_en']))

    th = dict(meta['theme'])
    try:   # 帯があれば、本文の上下に帯ぶんの余白(18px + 帯 + 18px)
        bh = int(str(th.get('band-h', '0')).replace('px', '')) if th.get('band') not in (None, '', 'none') else 0
    except ValueError:
        bh = 0
    th['band-space'] = '%dpx' % (bh + 36 if bh else 0)
    th.setdefault('film-icon', 'url({{img:page/mt_film.svg}})')
    theme = '\n'.join('    --%s:%s;' % (k, v) for k, v in th.items())
    fonts = ''
    if meta.get('fonts'):
        fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                 '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?%s&amp;display=swap">') % '&amp;'.join('family=' + f for f in meta['fonts'])
    og = page_yml.get('ogp_image') or ''
    og = (SITE_URL + 'img/' + og.split('img/', 1)[-1]) if og else ''

    # クレジット(奥付にあたる、更新履歴の下):meta.yml の credits_ja / credits_en(片方だけなら、その言語の版にだけ出る)
    credits = ''
    for lg in ('ja', 'en'):
        c = meta.get('credits_' + lg) or []
        for line in ([c] if isinstance(c, str) else c):
            credits += '        <p class="credits %s">%s</p>\n' % (lg, H.escape(str(line)))
    rep = {
        'common_css': common, 'theme': theme, 'extra_css': extra, 'fonts': fonts,
        'toc': '\n'.join(toc_items),
        'body': body, 'video': video, 'history': history_html(hist), 'credits': credits, 'cautions': cautions,
        'updated': max((h['date'] for h in hist), default=''),
        'logo': '{{img:%s}}' % meta['logo'],
        'logo_alt_en': H.escape(str(meta.get('logo_alt_en') or meta['title_en'])),
        'series': series_band(meta),
        'og_image': og,
        'generated_note': GENERATED % key,
        'lineup': lineup_html(key),
        'footer_nav': parts.footer_nav('{{root}}', 'class'),
    }
    for k in ('title_ja', 'title_en', 'logo_alt', 'players_ja', 'players_en', 'time_ja', 'time_en', 'age_ja', 'age_en',
              'printed_ja', 'printed_en', 'catch_ja', 'catch_en', 'story_ja', 'story_en', 'booth'):
        rep[k] = meta[k]
    p = shell
    for k, v in rep.items():
        p = p.replace('{{%s}}' % k, str(v))
    gm = {g['key']: g for g in (load(os.path.join(ROOT, 'content', 'games.yml')) or [])}.get(key) or {}
    if gm.get('soldout'):   # 売り切れ(ボードゲームの「売り切れ」がオン):BOOTHのボタンは入荷お知らせに
        p = p.replace('<span class="ja">BOOTHで購入</span><span class="en">Buy on BOOTH</span>',
                      '<span class="ja">入荷お知らせを受け取る(BOOTH)</span><span class="en">Get restock alerts on BOOTH</span>')
    if not og:
        p = re.sub(r'<meta property="og:image"[^>]*>\n', '', p)
    p = phrase_all(p, NOBREAK + (meta.get('nobreak') or []))
    p = p.replace('{{wbr}}', '<wbr>')   # 本文で折り返してよい位置を手で指定するとき
    info = dict(title_ja=meta['title_ja'], title_en=meta['title_en'],
                url_ja=SITE_URL + 'games/%s/rules/' % key, url_en=SITE_URL + 'games/%s/rules/en/' % key,
                toc_ja='、'.join(H.unescape(t) for t in ['内容物'] + [t for t in toc_plain if t != '内容物'][:6] + ['更新履歴']),
                toc_en=', '.join(['Contents'] + [t for t in toc_plain_en if t != 'Contents'][:6] + ['Update History']))
    return meta, hist, {lang: localize(p, lang, key, info) for lang in ('ja', 'en')}


def lineup_html(key):
    """いちばん下の CONTENTS:ほかのボードゲーム → ツール。作品ページのいちばん下と同じ並び・同じカード(build/game_pages.py の game_card / tool_card)"""
    e = H.escape
    games = load(os.path.join(ROOT, 'content', 'games.yml')) or []
    tools = load(os.path.join(ROOT, 'content', 'tools.yml')) or []
    def href(u):   # サイトの中のページは、このページから見た場所に。外のURL(http〜)は別タブで
        u = str(u or '').strip()
        if u.startswith('http'):
            return '%s" target="_blank" rel="noopener' % e(u)
        return '{{root}}' + e(u.lstrip('/'))
    def pic(v):
        return '{{img:%s}}' % media.path(v)
    def title_en(k, default):   # 英語の作品名は、その作品の説明書(meta.yml)から
        m = os.path.join(SRC, k, 'meta.yml')
        return str((load(m) if os.path.isfile(m) else {}).get('title_en') or default)
    def lum(c):
        c = str(c).lstrip('#'); f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
        r, g, b = (f(int(c[i:i + 2], 16) / 255) for i in (0, 2, 4))
        return .2126 * r + .7152 * g + .0722 * b
    def contrast(a, b):
        la, lb = lum(a), lum(b)
        return (max(la, lb) + .05) / (min(la, lb) + .05)
    new = '<span class="bg-new">NEW</span>'
    out = []
    for g in games:
        if g['key'] == key or not g.get('front'):
            continue
        out.append('    <li><a class="bg-card" href="%s"><img src="%s" alt="%s" alt-en="%s" loading="lazy">%s</a></li>' % (
            href(g.get('page') or '#board'), pic(g['front']), e(g['name']), e(title_en(g['key'], g['name'])), new if g.get('new') else ''))
    for t in tools:
        ja, en = str(t['name']), str(t.get('name_en') or t['name'])
        if t.get('front'):
            out.append('    <li><a class="bg-card" href="%s"><img src="%s" alt="%s" alt-en="%s" loading="lazy">%s</a></li>' % (
                href(t['url']), pic(t['front']), e(ja), e(en), new if t.get('new') else ''))
            continue
        c = {'main': t.get('main') or '#163f53', 'accent': t.get('accent') or '#ffffff', 'white': '#ffffff', 'black': '#000000'}
        sel = str(t.get('bg') or 'main')
        cbg = c.get(sel, c['main'])
        cfg = c['accent'] if sel == 'main' else (c['main'] if sel == 'accent' else max((c['main'], c['accent']), key=lambda x: contrast(x, cbg)))
        art = ''
        if t.get('thumb') or t.get('image'):
            art = '<img class="bt-shot" src="%s" alt="" loading="lazy">' % pic(t.get('thumb') or t.get('image'))
        elif t['key'] == 'moji':   # トゥーパ(体と玉)
            art = '<span class="bt-tupa"><img class="tb" src="%s" alt=""><img class="to" src="%s" alt=""></span>' % (pic('b_tupa_body.webp'), pic('b_tupa_orb.webp'))
        name = ('<img class="bt-title" src="%s" alt="%s" alt-en="%s" loading="lazy">' % (pic(t['title_image']), e(ja), e(en))) if t.get('title_image') \
            else '<span class="ja">%s</span><span class="en">%s</span>' % (e(ja), e(en))
        out.append('    <li><a class="bg-card bg-tool" href="%s" style="background:%s;color:%s">%s<span class="bt-name">%s</span>%s</a></li>' % (
            href(t['url']), e(cbg), e(cfg), art, name, new if t.get('new') else ''))
    return '\n'.join(out)


def shop_url():   # ナビの SHOP:サークルのBOOTH(content/site.yml の booth)
    return H.escape(str((load(os.path.join(ROOT, 'content', 'site.yml')) or {}).get('booth') or 'https://pandakinema.booth.pm/'))


def finish(p, root, game_page, rules_index, img_prefix, used, preview=False):
    p = p.replace('{{root}}', root).replace('{{game_page}}', game_page).replace('{{rules_index}}', rules_index).replace('{{shop}}', shop_url())
    if not preview:
        p = p.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '')
    p = fill_imgs(p, img_prefix, used)
    assert '{{' not in p, re.findall(r'\{\{[^}]*\}\}', p)[:3]
    return p


# ---------- 一覧(rules/) ----------
def index_page(items, root, link, img_prefix, used, preview=False):
    t = read(os.path.join(TPL, 'index.html'))
    games = {g['key']: g for g in (load(os.path.join(ROOT, 'content', 'games.yml')) or [])}
    cards = []
    for key, meta, hist in items:
        g = games.get(key, {})
        front = str(g.get('front') or '').split('img/', 1)[-1]
        face = ('<img src="{{img:%s}}" alt="%s" loading="lazy">' % (front, H.escape(meta['title_ja']))) if front else '<span class="noimg">%s</span>' % H.escape(meta['title_ja'])
        upd = max((h['date'] for h in hist), default='')
        fix = any(h['mark'] == 'errata' for h in hist)
        cards.append(   # 行き先は表示中の言語の版(英語表示なら data-href-en。切り替えは下の script)
            '      <li><a class="rb" href="%s" data-href-en="%s">\n        <span class="face">%s</span>\n'
            '        <span class="meta"><span class="nm"><span class="ja">%s</span><span class="en">%s</span></span><span class="up"><span class="ja">最終更新 %s</span><span class="en">Updated %s</span></span>%s</span>\n      </a></li>' % (
                link(key), re.sub(r'(index\.html)?$', r'en/\1', link(key), count=1), face, H.escape(meta['title_ja']), H.escape(meta['title_en']), upd, upd,
                '<span class="fix"><span class="ja">説明書の訂正あり</span><span class="en">Includes corrections</span></span>' if fix else ''))
    site = load(os.path.join(ROOT, 'content', 'site.yml'))
    og = str(site.get('ogp_image') or '')
    og = (SITE_URL + 'img/' + og.split('img/', 1)[-1]) if og else ''
    p = t.replace('{{cards}}', '\n'.join(cards)).replace('{{footer_nav}}', parts.footer_nav('{{root}}', 'class')).replace('{{root}}', root).replace('{{og_image}}', og).replace('{{shop}}', shop_url())
    if not og:
        p = re.sub(r'<meta property="og:image"[^>]*>\n', '', p)
    p = phrase_all(p, NOBREAK)
    if not preview:
        p = p.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '')
    p = fill_imgs(p, img_prefix, used)
    assert '{{' not in p, re.findall(r'\{\{[^}]*\}\}', p)[:3]
    return p


PREVIEW_BACK = '''<a class="pv-back" href="../index.html">← 一覧へ</a>
<style>
  .pv-back{position:fixed;left:calc(12px + env(safe-area-inset-left,0px));bottom:calc(12px + env(safe-area-inset-bottom,0px));z-index:70;
    padding:10px 16px;border-radius:999px;background:#000;color:#fff;box-shadow:0 2px 10px rgba(0,0,0,.35),0 0 0 1.5px rgba(255,255,255,.55);
    font:800 14px/1 -apple-system,BlinkMacSystemFont,"Hiragino Sans","Noto Sans JP",sans-serif;text-decoration:none}
  .pv-back:focus-visible{outline:2px solid #fff;outline-offset:3px}
</style>'''


def main():
    args = sys.argv[1:]
    preview = None
    if args[:1] == ['--preview']:
        preview = os.path.abspath(args[1])
    items = []
    for key in keys():
        meta, hist, pages = build_page(key)
        items.append((key, meta, hist))
        for lang, page in pages.items():
            used = set()
            up = '' if lang == 'ja' else '../'   # 英語版は1階層深い(en/)
            sub = '' if lang == 'ja' else 'en/'
            if preview:
                out = finish(page, SITE_URL, SITE_URL + 'games/%s/' % key, up + '../index.html', up + '../img/', used, preview=True)
                out = out.replace('</body>', PREVIEW_BACK.replace('../index.html', up + '../index.html') + '\n</body>', 1)
                dst = os.path.join(preview, key, sub, 'index.html')
            else:
                out = finish(page, up + '../../../', up + '../', up + '../../../rules/', up + '../../../img/', used)
                dst = os.path.join(ROOT, 'games', key, 'rules', sub, 'index.html')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'w', encoding='utf-8').write(out)
            if preview:
                for u in used:
                    t = os.path.join(preview, 'img', u); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copyfile(img_file(u), t)
            print('games/%s/rules/%s 画像%d' % (key, sub, len(used)))
    used = set()
    if preview:
        out = index_page(items, SITE_URL, lambda k: '%s/index.html' % k, 'img/', used, preview=True)
        dst = os.path.join(preview, 'index.html')
    else:
        out = index_page(items, '../', lambda k: '../games/%s/rules/' % k, '../img/', used)
        dst = os.path.join(ROOT, 'rules', 'index.html')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'w', encoding='utf-8').write(out)
    if preview:
        for u in used:
            t = os.path.join(preview, 'img', u); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copyfile(img_file(u), t)
    print('rules/(一覧)%d作品' % len(items))


if __name__ == '__main__':
    main()

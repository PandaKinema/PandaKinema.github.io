# -*- coding: utf-8 -*-
"""共通パーツ:どのページにも「同じ中身」で入るもの。直すのはここ1か所。

あるのは4つ。
  ・ヘッダー(ロゴ・メニュー・言語の切り替え)……………… site_header(root, shop, logo, …)。メニューの項目は NAV
  ・CONTENTS(ほかのボードゲーム → ツールのカードの列)… contents(root, mode, here)
  ・フッターの案内(ご利用案内 / パンダキネマ の2列)…… footer_nav(root, mode)
  ・読み上げ用の言葉(aria-label・alt・title)の英語…… label_attrs(html, how)。英語の表は LABEL_EN
CONTENTS とフッターの案内は「CONTENTS → フッターの案内」の順で、セットで置く。
トップ(build.py)・作品ページ(game_pages.py)・遊びかた説明書と一覧(rules.py)が、同じ関数を呼ぶ。
CONTENTS を置かないのは、ページ自体が作品の並びになっているトップと、遊びかた説明書の一覧だけ。
手で作ってあるページ(404・ビビル文字ジェネレータ・カードモックツクールの使い方ガイド)には、build/sync_parts.py が同じ中身を差し込む。

役割の分け方(2026-12-24 に決定):
  ヘッダー  … サイト全体のナビゲーション
  CONTENTS … 作品や関連コンテンツの発見・回遊(カードの列。ここは残す)
  フッター  … サポートと、レーベルの公式情報への入口
作品への入口はヘッダーと CONTENTS にあるので、フッターには「作品」の列を置かない。

    parts.contents(root, mode, here)   … here は、いま開いているページの作品やツール(games.yml / tools.yml の key)。そのカードは並べない
    parts.footer_nav(root, mode)
      root … そのページからサイトのトップへの相対パス。トップは ''、作品ページは '../../'。
             遊びかた説明書は '{{root}}' のまま渡す(あとで rules.py が置きかえる)
      mode … 'lang'  : <span lang="ja"> / <span lang="en">(トップ・作品ページ。その場で切り替わる)
             'class' : <span class="ja"> / <span class="en">(遊びかた説明書。言語ごとに別のページへ分ける)
             'ja'    : 日本語だけ(言語の切り替えがないページ。404 とビビル文字ジェネレータ)

リンク先はすべて今あるもの(トップの各欄、遊びかた説明書の一覧、BOOTH、メール)。フッターのためだけのページは作らない。
新着情報・出展情報・パンダキネマについては、中身が増えたら独立したページを考える(それまではトップの欄へ)。
文言やならびを変えるときは、下の GROUPS を直す。見た目は FOOTER_CSS。
いちばん下の行(©・注記・BACK TO TOP)は各ページのテンプレートにあるが、文字の見た目と押せる大きさは FOOTER_CSS の末尾でそろえている。
"""
import datetime
import html as H
import os
import re

import yaml

import media   # 画像の置き場(名前だけで書いた画像も見つける)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    with open(os.path.join(ROOT, 'content', name), encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def _has_event():
    """これからのイベントが1つでもあるか(なければ「出展情報」は出さない。トップの EVENT 欄と同じ考え方)。
    組み立てたときの日付で決まるので、最後のイベントが過ぎたあとは、次に保存するまでリンクだけ残る"""
    path = os.path.join(ROOT, 'content', 'events.yml')
    if not os.path.isfile(path):
        return False
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()   # 日本時間
    return any(str(ev.get('date') or '') >= today for ev in (_load('events.yml') or []))


# ---------- ヘッダー(ロゴ・メニュー・言語の切り替え・スマホのメニューボタン) ----------
# メニューの項目。ここを直すと、全ページのメニューが変わる(トップ・作品ページ・遊びかた説明書と一覧は組み立てのとき、
# 404・ビビル文字ジェネレータ・カードモックツクールの使い方ガイドは build/sync_parts.py が差し込む)。
# 行き先が '#…' のものはトップの欄。最後に SHOP(サークルのBOOTH。別タブ)が付く。
NAV = [
    ('NEWS', '#news'),
    ('BOARD GAME', '#board'),
    ('PLAY&TOOLS', '#tools'),
    ('MOVIE', '#movie'),
    ('HOW TO PLAY', 'rules/'),
    ('ABOUT', '#about'),
]


def site_header(root, shop, logo, *, top=False, gut=False, cap=True, logo_alt='PANDA KINEMA', logo_size=False,
                home_label=False, rules=None, shop_inline=False, lang=None):
    """ヘッダーを1つ作る。7種類のページ(トップ・作品ページ・遊びかた説明書・その一覧・404・ビビル文字ジェネレータ・
    カードモックツクールの使い方ガイド)が、みんなこの関数を呼ぶ。見た目(CSS)は、まだ各ページのテンプレートにある。

      root  … そのページからトップへのパス。トップは ''、作品ページは '../../'、説明書は '{{root}}'、手で作ったページは '/'
      shop  … SHOP の行き先(サークルのBOOTH)
      logo  … 左上のロゴの画像のパス(そのページから見た場所)
      top   … トップページ(メニューはページの中の欄へ飛ぶ。ロゴはページの上へ)
      gut   … 左右の余白を .gut で取るページ(遊びかた説明書と一覧)
      cap   … 英字を .cap で包む(大文字の高さに切りつめて、上下のまんなかにそろえる書き方。説明書と一覧は使っていない)
      home_label … ロゴのリンクに「トップへ」の読み上げ名を付ける(説明書と一覧)
      rules … HOW TO PLAY の行き先(説明書は、言語ごとの一覧へ。なければ root + 'rules/')
      shop_inline … SHOP の「↗」の見た目を、その場に書く(手で作ったページ。CSS に .shop が無い)
      lang  … 言語の切り替え。None=なし(404・ビビル文字ジェネレータ)/'radio'=トップ/'button-hidden'=作品ページ・使い方ガイド
              (スクリプトが動くまで隠しておく)/'button'=説明書の一覧/'link'=説明書(日本語版と英語版は別のURL)
    読み上げ用の言葉の英語(aria-label-en)も一緒に書く。ページの種類に合わせて label_attrs() が処理する。
    """
    C = (lambda t: '<span class="cap">%s</span>' % t) if cap else (lambda t: t)
    e = lambda v: H.escape(str(v or ''), quote=True)
    links = []
    for name, to in NAV:
        if to == 'rules/' and rules:
            href = rules
        else:
            href = (to if top and to.startswith('#') else root + to)
        links.append('<a href="%s">%s</a>' % (href, C(H.escape(name))))
    if shop_inline:
        links.append('<a href="%s" target="_blank" rel="noopener">%s</a>' % (
            shop, C('SHOP<i aria-hidden="true" style="margin-left:.25em;font-style:normal;font-size:.72em;opacity:.75">↗</i>')))
    else:
        links.append('<a class="shop" href="%s" target="_blank" rel="noopener">%s</a>' % (shop, C('SHOP<i aria-hidden="true">↗</i>')))
    nav = '<nav class="%s" aria-label="サイト" aria-label-en="Site">%s</nav>' % ('nav cond' if top else 'site-nav', ''.join(links))
    brand = '<a class="%s" href="%s"%s><img src="%s" alt="%s"%s></a>' % (
        'home' if top else 'brand', '#top' if top else root,
        ' aria-label="PANDA KINEMA トップへ" aria-label-en="PANDA KINEMA home"' if home_label else '',
        logo, e(logo_alt), ' width="240" height="240"' if logo_size else '')
    LL = ' aria-label="言語 / Language" aria-label-en="Language"'
    sw = {
        None: [],
        'radio': ['<div class="lang cond" role="group"%s><label for="lang-ja">%s</label><label for="lang-en">%s</label></div>' % (LL, C('JA'), C('EN'))],
        'button-hidden': ['<div class="lang" role="group"%s hidden><button type="button" data-l="ja" aria-pressed="true">%s</button><button type="button" data-l="en" aria-pressed="false">%s</button></div>' % (LL, C('JA'), C('EN'))],
        'button': ['<div class="lang" role="group"%s><button type="button" data-l="ja" aria-pressed="true">%s</button><button type="button" data-l="en" aria-pressed="false">%s</button></div>' % (LL, C('JA'), C('EN'))],
        'link': ['<!-- 言語:日本語版と英語版は別のURL。押すと、いま読んでいる章の位置のままもう一方へ -->',
                 '<nav class="lang"%s><a href="{{href_ja}}" hreflang="ja" lang="ja" data-l="ja"{{cur_ja}}>JA</a><a href="{{href_en}}" hreflang="en" lang="en" data-l="en"{{cur_en}}>EN</a></nav>' % LL],
    }[lang]
    rows = [brand, '<input class="navtg" type="checkbox" id="navtg" aria-label="メニューを開く" aria-label-en="Open menu">', nav] + sw + ['<label class="menu-btn" for="navtg"><i></i></label>']
    return '<header class="site-header">\n  <div class="bar%s">\n%s\n  </div>\n</header>' % (' gut' if gut else '', '\n'.join('    ' + r for r in rows))


# ---------- 読み上げ用の言葉(aria-label・alt・title)の英語 ----------
# 画面には出ない、読み上げソフト向けの名前。英語表示のときは英語で読まれるようにする。
#   ・その場で言語が切り替わるページ(トップ・作品ページ・説明書の一覧・使い方ガイド)… 英語を data-en-〜 に入れておき、
#     下の LABEL_JS(フッターと一緒に全ページに入る)が、言語の切り替えに合わせて入れかえる
#   ・言語ごとに別のページ(遊びかた説明書)… 英語版では値そのものを英語にする
#   ・日本語だけのページ(404・ビビル文字ジェネレータ)… 何もしない
# 英語は (1) タグに書いた aria-label-en / alt-en / title-en、(2) 下の表、(3) 作品・ツールの名前、の順に探す。
# どこにも無い日本語は、組み立ての記録に「英語がありません」と出る(ページには出ない)。そのときは、下の表に1行足すか、タグに 〜-en を書く。
LABEL_EN = {
    # サイトの共通の部品
    'サイト': 'Site', 'メニューを開く': 'Open menu', '言語 / Language': 'Language', 'PANDA KINEMA トップへ': 'PANDA KINEMA home',
    'フッターの案内': 'Footer', '前へ': 'Previous', '次へ': 'Next', 'とじる': 'Close', '閉じる': 'Close',
    '日本語': '日本語',   # 言語の名前は、その言語のまま
    'パンダキネマ PANDA KINEMA': 'PANDA KINEMA', 'パンダキネマ PandaKinema': 'Panda Kinema',
    # トップ
    '特集': 'Featured', 'ゲームマーケット': 'Game Market', '準備中': 'Coming soon', '作品の一覧': 'Games',
    # 作品ページ
    'クレジット': 'Credits', '購入': 'Buy', '写真': 'Photo', '遊びかた動画': 'How to play',
    '前のカード': 'Previous card', '次のカード': 'Next card', '前の動画': 'Previous video', '次の動画': 'Next video',
    '前のキャラクター': 'Previous character', '次のキャラクター': 'Next character', '前の写真': 'Previous photo', '次の写真': 'Next photo',
    '遊びかたの流れ(横にスクロール)': 'How to play, step by step (scroll sideways)', 'ギャラリー(横に切り替え)': 'Gallery (swipe sideways)',
    # 作品ごとの図(呼び名は、それぞれの遊びかた説明書の英語と同じ)
    'バッティング': 'Clash', 'トゥーパ': 'Túpa',
    '赤のトリコ': 'Red Trico', '黄のトリコ': 'Yellow Trico', '紫のトリコ': 'Purple Trico', 'ニコ': 'Nico', 'ニコとトリコ': 'Nico and a Trico',
    'リードプレイヤーマーカー': 'Lead player marker',
    'モコ': 'Moko', 'パカ': 'Paka', 'ポメ': 'Pome', 'ガブ': 'Gabu', 'トークン': 'Token', '手札': 'Hand',
    'タコ(8)のカード': 'Octopus (8) card', 'イカ(10)のカード': 'Squid (10) card', 'イカタコ(18)のカード': 'Ikatako (18) card',
    '裏向きのカード': 'Face-down card', 'うずしお6のカード': 'Uzushio 6 card', 'リピートのカード': 'Repeat card',
    'おさかなトークン': 'Fish token', 'そらカード': 'Sky card',
    'バッシュ': 'Bash', '勝利セリフ(バッシュ)': 'Victory line (Bash)',
}
_COLOR_EN = {'黄': 'Yellow', '紫': 'Purple', '赤': 'Red', '青': 'Blue', '緑': 'Green', '黒': 'Black'}
_ORD = {'1': '1st', '2': '2nd', '3': '3rd'}
LABEL_EN_RE = [   # 数字などが入る形
    (re.compile(r'^(\d+)枚目$'), lambda m: 'Slide %s' % m.group(1)),
    (re.compile(r'^ステップ(\d+)$'), lambda m: 'Step %s' % m.group(1)),
    (re.compile(r'^(\d+)位$'), lambda m: '%s place' % _ORD.get(m.group(1), m.group(1) + 'th')),
    (re.compile(r'^(\d+)のカード$'), lambda m: 'Card %s' % m.group(1)),
    (re.compile(r'^(黄|紫|赤|青|緑|黒)の(\d+)$'), lambda m: '%s %s' % (_COLOR_EN[m.group(1)], m.group(2))),
    (re.compile(r'^(モコ|パカ|ポメ|ガブ)が(\d+)匹のカード$'), lambda m: '%s %s card' % (m.group(2), LABEL_EN[m.group(1)])),
]
_JA = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff]')
_LABEL_ATTRS = ('aria-label', 'alt', 'title')
_names_cache = None


def _names_en():
    """作品・ツールの名前(日本語 → 英語)。作品は遊びかた説明書の英語名、ツールは tools.yml の name_en"""
    global _names_cache
    if _names_cache is None:
        d = {}
        for g in (_load('games.yml') or []):
            if g.get('name') and g.get('key'):
                d[str(g['name'])] = _title_en(str(g['key']), str(g['name']))
        for t in (_load('tools.yml') or []):
            if t.get('name') and t.get('name_en'):
                d[str(t['name'])] = str(t['name_en'])
        _names_cache = d
    return _names_cache


def label_en(ja):
    """読み上げ用の言葉の英語。見つからなければ None"""
    ja = H.unescape(ja).strip()
    if not _JA.search(ja):
        return ja
    if ja in LABEL_EN:
        return LABEL_EN[ja]
    names = _names_en()
    if ja in names:
        return names[ja]
    for suf, en in (('のパッケージ', '%s package'), ('の画面', '%s screenshot')):
        if ja.endswith(suf) and ja[:-len(suf)] in names:
            return en % names[ja[:-len(suf)]]
    for rx, fn in LABEL_EN_RE:
        m = rx.match(ja)
        if m:
            return fn(m)
    return None


_TAG = re.compile(r'<[a-zA-Z][^<>]*>')
_ATTR_EN = re.compile(r'\s(aria-label|alt|title)-en="([^"]*)"')


def label_attrs(src, how, where='', quiet=False):
    """ページの HTML の、読み上げ用の言葉を言語に合わせる。
      how = 'live' … その場で切り替わるページ。英語を data-en-aria-label / data-en-alt / data-en-title に入れる
            'en'   … 英語版のページ。値を英語にする
            'ja'   … 日本語だけ、または日本語版のページ。〜-en を消すだけ
    <script> と <style> の中は触らない。日本語のときだけ見える所(lang="ja" や class="ja" のタグ)は、英語を探さない。"""
    missing = []

    def tag(m):
        t = m.group(0)
        pairs = dict(_ATTR_EN.findall(t))
        if pairs:
            t = _ATTR_EN.sub('', t)
        if how == 'ja':
            return t
        ja_only = bool(re.search(r'\slang="ja"|\sclass="(?:[^"]*\s)?ja(?:\s[^"]*)?"', t))
        for a in _LABEL_ATTRS:
            mm = re.search(r'(\s%s=")([^"]*)(")' % a, t)
            if not mm or not _JA.search(mm.group(2)):
                continue
            en = pairs.get(a)
            if en is None and not ja_only:
                v = label_en(mm.group(2))
                if v is None:
                    missing.append((a, H.unescape(mm.group(2))))
                    continue
                en = H.escape(v, quote=True)
            if en is None or en == mm.group(2):
                continue
            if how == 'en':
                t = t[:mm.start(2)] + en + t[mm.end(2):]
            else:
                t = t[:mm.end()] + ' data-en-%s="%s"' % (a, en) + t[mm.end():]
        return t

    out = []
    pos = 0
    for blk in re.finditer(r'<(script|style)\b.*?</\1>', src, re.S):
        out.append(_TAG.sub(tag, src[pos:blk.start()]))
        out.append(blk.group(0))
        pos = blk.end()
    out.append(_TAG.sub(tag, src[pos:]))
    if missing and not quiet:
        for a, v in sorted(set(missing)):
            print('  お知らせ:英語がない読み上げ用の言葉(%s): %s  [%s]  → build/parts.py の LABEL_EN に足すか、タグに %s-en を書く' % (a, v[:50], where, a))
    return ''.join(out)


# 言語の切り替えに合わせて、読み上げ用の言葉を入れかえる(その場で切り替わるページ用。<html lang> が変わるのを見ている)
LABEL_JS = ('<script>(function(){var R=document.documentElement,A=["aria-label","alt","title"],cur="ja";'
            'function ap(){var l=R.lang==="en"?"en":"ja";if(l===cur)return;cur=l;A.forEach(function(a){'
            '[].forEach.call(document.querySelectorAll("[data-en-"+a+"]"),function(e){'
            'if(l==="en"){if(!e.hasAttribute("data-ja-"+a))e.setAttribute("data-ja-"+a,e.getAttribute(a)||"");e.setAttribute(a,e.getAttribute("data-en-"+a))}'
            'else if(e.hasAttribute("data-ja-"+a))e.setAttribute(a,e.getAttribute("data-ja-"+a))})})}'
            'if(window.MutationObserver)new MutationObserver(ap).observe(R,{attributes:true,attributeFilter:["lang"]});ap()})();</script>')


# 見た目。どのページでも同じに見えるよう、色は直接書く(置かれる場所はどこも暗い地)
FOOTER_CSS = '''<style>
  /* 共通フッターの案内(build/parts.py)。左にロゴ、右にリンクを2行(上=よく使う3つ、下=パンダキネマのこと。小さめ)。小見出しは置かない。
     スマホは縦に:ロゴ → 上の3つを1行ずつ → 下の3つを小さく1行で。
     2026-12-27 本人「カバヤのを参考に少し変えたい。ご利用案内・パンダキネマがしっくりこない」。それまでは小見出しつきの2列だった */
  .pkf{display:grid;grid-template-columns:auto auto;justify-content:space-between;align-items:center;gap:6px 48px;margin:0;padding:36px 0 32px;font-size:14px;line-height:1.5;text-align:left;color:#f3f2ee}
  .pkf-logo{grid-row:1 / span 2;display:block;line-height:0}
  .pkf-logo img{display:block;width:auto;height:26px}
  .pkf ul{display:flex;flex-wrap:wrap;gap:0 28px;margin:0;padding:0;list-style:none}
  .pkf li{margin:0;padding:0}
  .pkf a{display:inline-block;padding:5px 0;color:inherit;font-weight:700;text-decoration:none}
  .pkf .pkf-sub{font-size:13px;color:#cdd2d4}
  .pkf .pkf-sub a{font-weight:400}
  @media (hover:hover){.pkf ul a:hover{text-decoration:underline;text-underline-offset:4px}}
  .pkf i{margin-left:.35em;font-style:normal;font-size:.85em;opacity:.65}
  @media (max-width:650px){
    .pkf{grid-template-columns:minmax(0,1fr);gap:0;padding:30px 0 24px}
    .pkf-logo{grid-row:auto;justify-self:start;margin-bottom:16px}
    .pkf-logo img{height:24px}
    .pkf .pkf-main{flex-direction:column}
    .pkf a{padding:7px 0}
    .pkf .pkf-sub{margin-top:10px;gap:0 20px}
  }
  /* いちばん下の行(© ・ アクセス解析の注記 ・ BACK TO TOP)。置き場所と余白は各ページの .site-footer のまま、文字の見た目と押せる大きさだけ、ここで全ページそろえる。
     この <style> は各ページの CSS より後ろに入るので、同じ強さの指定ならこちらが効く(ページごとに太さ・字間・色がちがっていた。2026-12-24) */
  .site-footer{color:#cdd2d4;font-size:12px}
  /* CONTENTS・フッターまわりの区切りの線:細い罫線。色と太さは、どのページもここで決める(2026-12-25 本人「フッターは罫線の方がスッキリ見せられそう」。
     それまでは点線で、濃さと、画面の端まで届くかどうかがページごとに違った)。色と太さは、トップの NEWS・EVENT の枠の線と同じ(1.5px。本人「イベントとかの罫線に合わせよう」) */
  .pk-rule{display:block;height:0;margin:0;border:0;border-top:1.5px solid #3a464f}
  /* ヘッダーの小さい押しどころ(ロゴ 26×28px、JA/EN 高さ22px):見た目はそのまま、押せる範囲だけ広げる。全ページ共通(2026-12-24) */
  .site-header .home,.site-header .brand,.site-header .lang>*{position:relative}
  .site-header .home::after,.site-header .brand::after{content:"";position:absolute;inset:-10px -8px}
  .site-header .lang>*::after{content:"";position:absolute;inset:-12px 0}
  /* 日本語の禁則をきびしめに:行の頭に「ー」や小さい「ッ」「ャ」が来ないようにする(Safari は指定がないと来る)。全ページ共通 */
  body{line-break:strict}
  .site-footer>a{display:inline-flex;align-items:center;font-family:var(--cond);font-size:14px;font-weight:400;letter-spacing:.08em;color:inherit;text-decoration:none}
  @media (max-width:650px){
    /* スマホ:上のロゴ・リンクと同じ左のはしにそろえる(2026-12-27。それまでは、ここだけまんなか揃えだった) */
    .site-footer{flex-direction:column;align-items:flex-start;gap:2px;text-align:left;padding-bottom:calc(14px + env(safe-area-inset-bottom,0px))}
    .site-footer>a{min-height:44px;padding:0 20px 0 0}   /* 指で押せる高さにする。文字だけだと高さ10pxほどで、すぐ上の注記のリンクとの間も10pxしかなかった */
  }
  /* ===== 押したときの反応(全ページ共通。2026-12 の監査から)=====
     ボタンは少し縮めて暗く、カードや動画の枠は縮みを小さく、文字のリンクは薄く。端末を問わず出る。
     ホバーの見た目は、各ページで @media (hover:hover) の中(マウスの端末だけ)。スマホで押したあとに浮いたまま残らないように。
     すぐ下の <script> は、iPhone で押している間の見た目(:active)がすぐ出るようにするための空の受け口 */
  .btn,.wb,.fab,.boxbtn,.guide,.tool,.bg-card,.pkc-card,.rb,.relCard,.vid,.vposter,.cnav,.gnav,.soc,.c-face,.tri,.pkc-tri,.menu-btn,.v-info{-webkit-tap-highlight-color:transparent}
  /* :active は、押せないただの箱にも付く(押している間、その箱と親がすべて当てはまる)。だから a と button に限る。.guide は使い方ガイドの <main> にも使っているクラス */
  :is(a,button):is(.btn,.wb,.fab,.boxbtn,.cnav,.gnav,.soc,.tri,.pkc-tri):active:not([disabled],.off){scale:.97;filter:brightness(.93);transition:scale .08s ease,filter .08s ease}
  :is(a,button):is(.guide,.tool,.bg-card,.pkc-card,.rb,.relCard,.vid,.vposter):active:not([disabled]),.card:has(> .c-face:active){scale:.98;filter:brightness(.93);transition:scale .08s ease,filter .08s ease}
  :is(.site-nav a,.nav a,.news li a,.event li a,.news-more,.toc a,.pkf a,.mx-link,.rnote a,a.v-info):active{opacity:.6}
</style>
<script>document.addEventListener("touchstart",function(){},{passive:true})</script>
'''


def footer_nav(root, mode='lang'):
    site = _load('site.yml')
    e = lambda v: H.escape(str(v or ''), quote=True)

    def T(ja, en):
        if mode == 'ja':
            return ja
        if mode == 'class':
            return '<span class="ja">%s</span><span class="en">%s</span>' % (ja, en)
        return '<span lang="ja">%s</span><span lang="en">%s</span>' % (ja, en)

    def inner(ja, en, frag):            # サイトの中(トップの各欄など)
        return '<a href="%s%s">%s</a>' % (root, frag, T(ja, en))

    def outer(ja, en, url):             # 外のサイト(別タブ)
        return '<a href="%s" target="_blank" rel="noopener">%s<i aria-hidden="true">↗</i></a>' % (e(url), T(ja, en))

    groups = [   # 小見出しは出さない(2026-12-27)。上の行=よく使うもの、下の行=パンダキネマのこと
        ('pkf-main', [
            inner('遊びかた説明書', 'How to Play', 'rules/'),
            outer('公式通販(BOOTH)', 'Shop (BOOTH)', site.get('booth')),
            '<a href="mailto:%s">%s</a>' % (e(site.get('mail')), T('お問い合わせ', 'Contact')),
        ]),
        ('pkf-sub', [
            inner('パンダキネマについて', 'About', '#about'),
            inner('新着情報', 'News', '#news'),   # トップの見出し「NEWS 新着情報」と同じ言葉(「お知らせ」は NEWS のカテゴリ名と重なるので使わない。2026-12-24)
        ] + ([inner('出展情報', 'Events', '#event')] if _has_event() else [])),
    ]
    label = ' aria-label="フッターの案内" aria-label-en="Footer"'
    out = [FOOTER_CSS + ('' if mode == 'ja' else LABEL_JS + '\n'), '<nav class="pkf"%s>' % label]   # 日本語だけのページには、入れかえのスクリプトは要らない
    # 左のロゴ(トップへ)。絵は 1600×250。高さ26pxで出す
    out.append('  <a class="pkf-logo" href="%s" aria-label="PANDA KINEMA トップへ" aria-label-en="PANDA KINEMA home"><img src="%simg/site/logo_en.png" alt="" width="166" height="26" loading="lazy"></a>' % (root or './', root))
    for cls, links in groups:
        out.append('  <ul class="%s">%s</ul>' % (cls, ''.join('<li>%s</li>' % a for a in links)))
    out.append('</nav>')
    return '\n'.join(out)


# CONTENTS の列を送る ◀ ▬ ▶(トップの列と同じ動き。まんなかは位置を示すバー)。列のすぐあとに置く。スクリプトは自分の前の2つ(列と、この箱)を見る
CONTENTS_PAGER = '''<div class="pkc-pg" hidden><button class="pkc-tri prev" type="button" aria-label="前へ"></button><div class="pkc-pb" aria-hidden="true"><span></span></div><button class="pkc-tri next" type="button" aria-label="次へ"></button></div>
<script>(function(){var pg=document.currentScript.previousElementSibling,row=pg&&pg.previousElementSibling;if(!row||!pg)return;
  var pb=pg.querySelector(".pkc-pb span"),prev=pg.querySelector(".prev"),next=pg.querySelector(".next"),items=[].slice.call(row.children);
  function left(it){return it.getBoundingClientRect().left-row.getBoundingClientRect().left+row.scrollLeft}
  function go(k){k=Math.max(0,Math.min(items.length-1,k));row.scrollTo({left:left(items[k]),behavior:window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"})}
  function sync(){var end=row.scrollLeft+row.clientWidth>=row.scrollWidth-4;
    pb.style.setProperty("--w",(row.clientWidth/row.scrollWidth*100)+"%");pb.style.setProperty("--l",(row.scrollLeft/row.scrollWidth*100)+"%");prev.disabled=row.scrollLeft<4;next.disabled=end;pg.hidden=!(row.scrollWidth>row.clientWidth+4)}
  prev.addEventListener("click",function(){var x=row.scrollLeft,k=0;items.forEach(function(it,i){if(left(it)<x-Math.min(40,it.offsetWidth/4))k=i});go(k)});
  next.addEventListener("click",function(){var x=row.scrollLeft,k=items.length-1;for(var i=0;i<items.length;i++){if(left(items[i])>x+4){k=i;break}}go(k)});
  row.addEventListener("scroll",function(){requestAnimationFrame(sync)},{passive:true});window.addEventListener("resize",sync);window.addEventListener("load",sync);sync()})();</script>'''


# ───────── CONTENTS(ほかのボードゲーム → ツール。トップと同じカードを少し小さく) ─────────
CONTENTS_CSS = '''<style>
  /* CONTENTS:カードの列(build/parts.py)。横に送れる。スマホでは少し小さく。カードの幅と高さは数字で決める(縦横比 560:790 → 163×230 / 128×180) */
  .pkc-h{display:flex;align-items:center;gap:10px;min-height:1em;margin:0 0 14px;font-family:var(--cond);font-size:clamp(26px,3vw,36px);font-weight:700;line-height:1;letter-spacing:.01em;text-transform:uppercase;text-align:left;color:#f3f2ee}
  .pkc-ht{display:block;line-height:1;text-box:trim-both cap alphabetic}   /* 英字は大文字の高さに切りつめて、横の日本語名と高さのまんなかでそろえる(トップの見出しと同じ) */
  .pkc-h small{font-family:var(--sans);font-size:12px;font-weight:700;line-height:1.2;letter-spacing:.08em;color:#cdd2d4;text-transform:none}   /* 見出しに添える日本語名「コンテンツ」。トップの見出し(.cond .jl)と同じ見た目。英語表示では出ない */
  .pkc-row{list-style:none;margin:0;padding:0 0 6px;display:flex;gap:14px;overflow-x:auto;scrollbar-width:none}
  .pkc-row::-webkit-scrollbar{display:none}
  .pkc-row li{flex:none;margin:0;padding:0}
  /* 列の下の ◀ ▬ ▶(トップの列と同じ形。2026-12-25 本人の指示「将来のことも考えて矢印つける」)。列が入りきらないときだけ出る。スクリプトが動かないときは出ない */
  .pkc-pg{display:flex;justify-content:center;align-items:center;gap:14px;margin:10px 0 0}
  .pkc-pg[hidden]{display:none}
  .pkc-pb{position:relative;width:min(220px,40vw);height:4px;border-radius:4px;background:rgba(255,255,255,.22);overflow:hidden}   /* 列の位置を示すバー(トップの列、作品ページの .flow-bar と同じ形) */
  .pkc-pb span{position:absolute;top:0;bottom:0;left:var(--l,0%);width:var(--w,40%);border-radius:4px;background:#fff}
  .pkc-tri{position:relative;display:grid;place-items:center;flex:none;width:20px;height:20px;padding:0;border:0;background:none;cursor:pointer}
  .pkc-tri::after{content:"";position:absolute;inset:-12px 0 -12px -18px}.pkc-tri.next::after{inset:-12px -18px -12px 0}
  .pkc-tri::before{content:"";border-style:solid;border-color:transparent}
  .pkc-tri.prev::before{border-width:5px 7px 5px 0;border-right-color:#fff}
  .pkc-tri.next::before{border-width:5px 0 5px 7px;border-left-color:#fff}
  .pkc-tri[disabled]{opacity:.25;cursor:default}
  .pkc-card{position:relative;display:block;width:163px;height:230px;border-radius:10px;overflow:hidden;text-decoration:none;transition:translate .2s ease}
  @media (hover:hover){.pkc-card:hover{translate:0 -4px}}
  .pkc-card>img{display:block;width:100%;height:100%;object-fit:cover}
  .pkc-tool{display:flex;flex-direction:column}
  .pkc-tool .pkc-shot{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:cover}
  .pkc-tupa{position:relative;display:block;width:52%;aspect-ratio:1164/1562;margin:16% auto 4%}
  .pkc-tupa .tb{position:absolute;left:0;bottom:0;width:100%}
  .pkc-tupa .to{position:absolute;left:50%;top:0;width:30.4%;translate:-50% 0;filter:drop-shadow(0 0 6px rgba(27,185,238,.7))}
  .pkc-name{display:flex;align-items:center;justify-content:center;flex:1;padding:8px 10px;font-size:13px;font-weight:900;line-height:1.35;text-align:center}
  .pkc-name img{display:block;width:100%;height:auto}
  .pkc-new{position:absolute;left:50%;top:8px;translate:-50% 0;display:inline-flex;align-items:center;height:24px;padding:0 10px;border-radius:4px;background:#e8343d;color:#fff;font:700 16px/1 var(--cond);letter-spacing:.08em;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.25)}
  @media (max-width:650px){
    .pkc-card{width:128px;height:180px}
  }
</style>
'''


def _lum(c):
    c = str(c).lstrip('#'); f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(int(c[i:i + 2], 16) / 255) for i in (0, 2, 4))
    return .2126 * r + .7152 * g + .0722 * b


def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)


def _title_en(key, default):
    """英語の作品名は、その作品の遊びかた説明書(content/rules/<key>/meta.yml)から"""
    path = os.path.join(ROOT, 'content', 'rules', key, 'meta.yml')
    if not os.path.isfile(path):
        return default
    with open(path, encoding='utf-8') as f:
        return str((yaml.safe_load(f) or {}).get('title_en') or default)


def contents(root, mode='lang', here=None):
    e = lambda v: H.escape(str(v or ''), quote=True)
    games = _load('games.yml') or []
    tools = _load('tools.yml') or []

    def pic(v):
        return root + 'img/' + media.path(v)

    def alt(ja, en):      # 画像の代わりの文字。説明書は言語ごとに別のページなので、英語も持たせる
        return 'alt="%s" alt-en="%s"' % (e(ja), e(en)) if mode == 'class' else 'alt="%s"' % e(ja)

    def text(ja, en):
        if mode == 'ja':
            return e(ja)
        if mode == 'class':
            return '<span class="ja">%s</span><span class="en">%s</span>' % (e(ja), e(en))
        return '<span lang="ja">%s</span><span lang="en">%s</span>' % (e(ja), e(en))

    def href(u, fallback):   # サイトの中のページは、このページから見た場所に。外のURL(http〜)は別タブで
        u = str(u or '').strip()
        if u.startswith('http'):
            return '%s" target="_blank" rel="noopener' % e(u)
        return root + e(u.lstrip('/') or fallback)

    new = '<span class="pkc-new">NEW</span>'
    out = []
    for g in games:
        if g.get('key') == here or not g.get('front'):
            continue
        out.append('    <li><a class="pkc-card" href="%s"><img src="%s" %s loading="lazy">%s</a></li>' % (
            href(g.get('page'), '#board'), pic(g['front']), alt(g['name'], _title_en(g['key'], g['name'])), new if g.get('new') else ''))
    for t in tools:
        if t.get('key') == here:
            continue
        ja, en = str(t['name']), str(t.get('name_en') or t['name'])
        if t.get('front'):   # 閉じたカードの画像があるツール
            out.append('    <li><a class="pkc-card" href="%s"><img src="%s" %s loading="lazy">%s</a></li>' % (
                href(t.get('url'), '#tools'), pic(t['front']), alt(ja, en), new if t.get('new') else ''))
            continue
        # 画像がないツール:絵 + タイトル。背景 = メインカラー、文字 = アクセントカラー
        c = {'main': t.get('main') or '#163f53', 'accent': t.get('accent') or '#ffffff', 'white': '#ffffff', 'black': '#000000'}
        sel = str(t.get('bg') or 'main')
        cbg = c.get(sel, c['main'])
        cfg = c['accent'] if sel == 'main' else (c['main'] if sel == 'accent' else max((c['main'], c['accent']), key=lambda x: _contrast(x, cbg)))
        art = ''
        if t.get('thumb') or t.get('image'):
            art = '<img class="pkc-shot" src="%s" alt="" loading="lazy">' % pic(t.get('thumb') or t.get('image'))
        elif t.get('key') == 'moji':   # トゥーパ(体と玉)
            art = '<span class="pkc-tupa"><img class="tb" src="%s" alt=""><img class="to" src="%s" alt=""></span>' % (pic('b_tupa_body.webp'), pic('b_tupa_orb.webp'))
        name = ('<img src="%s" %s loading="lazy">' % (pic(t['title_image']), alt(ja, en))) if t.get('title_image') else text(ja, en)
        out.append('    <li><a class="pkc-card pkc-tool" href="%s" style="background:%s;color:%s">%s<span class="pkc-name">%s</span>%s</a></li>' % (
            href(t.get('url'), '#tools'), e(cbg), e(cfg), art, name, new if t.get('new') else ''))
    jl = {'ja': '<small>コンテンツ</small>', 'class': '<small class="ja">コンテンツ</small>'}.get(mode, '<small lang="ja">コンテンツ</small>')   # 日本語名(英語表示では出ない)
    return (CONTENTS_CSS + '<p class="pkc-h" id="contents-title" role="heading" aria-level="2"><span class="pkc-ht">CONTENTS</span>%s</p>\n' % jl
            + '<ul class="pkc-row" aria-labelledby="contents-title">\n' + '\n'.join(out) + '\n</ul>\n' + CONTENTS_PAGER)

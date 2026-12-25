# -*- coding: utf-8 -*-
"""共通パーツ:どのページにも「同じ中身」で入るもの。直すのはここ1か所。

あるのは2つ。どちらも「CONTENTS → フッターの案内」の順で、セットで置く。
  ・CONTENTS(ほかのボードゲーム → ツールのカードの列)… contents(root, mode, here)
  ・フッターの案内(ご利用案内 / パンダキネマ の2列)…… footer_nav(root, mode)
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


# 見た目。どのページでも同じに見えるよう、色は直接書く(置かれる場所はどこも暗い地)
FOOTER_CSS = '''<style>
  /* 共通フッターの案内(build/parts.py)。2列(ご利用案内 / パンダキネマ)。PCは左寄せ、スマホは横いっぱいを半分ずつ */
  .pkf{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px 24px;max-width:480px;margin:0;padding:34px 0 32px;font-size:14px;line-height:1.5;text-align:left;color:#f3f2ee}
  .pkf-h{margin:0 0 6px;font-size:12px;font-weight:700;letter-spacing:.1em;color:#9aa3a9}
  .pkf ul{margin:0;padding:0;list-style:none}
  .pkf li{margin:0;padding:0}
  .pkf a{display:inline-block;padding:5px 0;color:inherit;font-weight:600;text-decoration:none}
  @media (hover:hover){.pkf a:hover{text-decoration:underline;text-underline-offset:4px}}
  .pkf i{margin-left:.35em;font-style:normal;font-size:.85em;opacity:.65}
  @media (max-width:650px){
    .pkf{gap:22px 16px;max-width:none;padding:28px 0 26px}
    .pkf a{padding:7px 0}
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
    .site-footer{flex-direction:column;gap:2px;text-align:center;padding-bottom:calc(14px + env(safe-area-inset-bottom,0px))}
    .site-footer>a{min-height:44px;padding:0 20px}   /* 指で押せる高さにする。文字だけだと高さ10pxほどで、すぐ上の注記のリンクとの間も10pxしかなかった */
  }
  /* ===== 押したときの反応(全ページ共通。2026-12 の監査から)=====
     ボタンは少し縮めて暗く、カードや動画の枠は縮みを小さく、文字のリンクは薄く。端末を問わず出る。
     ホバーの見た目は、各ページで @media (hover:hover) の中(マウスの端末だけ)。スマホで押したあとに浮いたまま残らないように。
     すぐ下の <script> は、iPhone で押している間の見た目(:active)がすぐ出るようにするための空の受け口 */
  .btn,.wb,.fab,.boxbtn,.guide,.tool,.bg-card,.pkc-card,.rb,.relCard,.vid,.vposter,.cnav,.gnav,.soc,.c-face,.tri,.pkc-tri,.menu-btn{-webkit-tap-highlight-color:transparent}
  /* :active は、押せないただの箱にも付く(押している間、その箱と親がすべて当てはまる)。だから a と button に限る。.guide は使い方ガイドの <main> にも使っているクラス */
  :is(a,button):is(.btn,.wb,.fab,.boxbtn,.cnav,.gnav,.soc,.tri,.pkc-tri):active:not([disabled],.off){scale:.97;filter:brightness(.93);transition:scale .08s ease,filter .08s ease}
  :is(a,button):is(.guide,.tool,.bg-card,.pkc-card,.rb,.relCard,.vid,.vposter):active:not([disabled]),.card:has(> .c-face:active){scale:.98;filter:brightness(.93);transition:scale .08s ease,filter .08s ease}
  :is(.site-nav a,.nav a,.news li a,.event li a,.news-more,.toc a,.pkf a,.mx-link,.rnote a):active{opacity:.6}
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

    groups = [
        (('ご利用案内', 'Support'), [
            inner('遊びかた説明書', 'How to Play', 'rules/'),
            outer('公式通販(BOOTH)', 'Shop (BOOTH)', site.get('booth')),
            '<a href="mailto:%s">%s</a>' % (e(site.get('mail')), T('お問い合わせ', 'Contact')),
        ]),
        (('パンダキネマ', 'Panda Kinema'), [
            inner('パンダキネマについて', 'About', '#about'),
            inner('新着情報', 'News', '#news'),   # トップの見出し「NEWS 新着情報」と同じ言葉(「お知らせ」は NEWS のカテゴリ名と重なるので使わない。2026-12-24)
        ] + ([inner('出展情報', 'Events', '#event')] if _has_event() else [])),
    ]
    label = ' aria-label="フッターの案内"' + (' aria-label-en="Footer"' if mode == 'class' else '')
    out = [FOOTER_CSS, '<nav class="pkf"%s>' % label]
    for (ja, en), links in groups:
        out.append('  <div class="pkf-g"><p class="pkf-h">%s</p><ul>%s</ul></div>' % (
            T(ja, en), ''.join('<li>%s</li>' % a for a in links)))
    out.append('</nav>')
    return '\n'.join(out)


# CONTENTS の列を送る ◀ ● ● ▶(トップの列と同じ動き)。列のすぐあとに置く。スクリプトは自分の前の2つ(列と、この箱)を見る
CONTENTS_PAGER = '''<div class="pkc-pg" hidden><button class="pkc-tri prev" type="button" aria-label="前へ"></button><div class="pkc-pd"></div><button class="pkc-tri next" type="button" aria-label="次へ"></button></div>
<script>(function(){var pg=document.currentScript.previousElementSibling,row=pg&&pg.previousElementSibling;if(!row||!pg)return;
  var pd=pg.querySelector(".pkc-pd"),prev=pg.querySelector(".prev"),next=pg.querySelector(".next"),items=[].slice.call(row.children),at=0;
  function left(it){return it.getBoundingClientRect().left-row.getBoundingClientRect().left+row.scrollLeft}
  function go(k){k=Math.max(0,Math.min(items.length-1,k));row.scrollTo({left:left(items[k]),behavior:window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"})}
  items.forEach(function(it,k){var b=document.createElement("button");b.type="button";b.addEventListener("click",function(){go(k)});pd.appendChild(b)});
  function lab(){var en=/^en/i.test(document.documentElement.lang||"");prev.setAttribute("aria-label",en?"Previous":"前へ");next.setAttribute("aria-label",en?"Next":"次へ");[].forEach.call(pd.children,function(b,k){b.setAttribute("aria-label",en?"Item "+(k+1):(k+1)+"番目")})}   /* 読み上げ用の言葉は、表示の言語に合わせる */
  lab();if(window.MutationObserver)new MutationObserver(lab).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
  function sync(){var end=row.scrollLeft+row.clientWidth>=row.scrollWidth-4;at=0;items.forEach(function(it,k){if(left(it)<=row.scrollLeft+8)at=k});if(end&&row.scrollLeft>4)at=items.length-1;
    [].forEach.call(pd.children,function(b,k){b.setAttribute("aria-current",k===at?"true":"false")});prev.disabled=row.scrollLeft<4;next.disabled=end;pg.hidden=!(row.scrollWidth>row.clientWidth+4)}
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
  /* 列の下の ◀ ● ● ▶(トップの列と同じ形。2026-12-25 本人の指示「将来のことも考えて矢印つける」)。列が入りきらないときだけ出る。スクリプトが動かないときは出ない */
  .pkc-pg{display:flex;justify-content:center;align-items:center;gap:8px;margin:10px 0 0}
  .pkc-pg[hidden]{display:none}
  .pkc-pd{display:flex;flex-wrap:wrap;justify-content:center;gap:16px}
  .pkc-pd button{position:relative;width:8px;height:8px;padding:0;border:0;border-radius:50%;background:rgba(255,255,255,.35);cursor:pointer;transition:background .2s,scale .2s}
  .pkc-pd button::after{content:"";position:absolute;inset:-12px -8px}
  .pkc-pd button[aria-current="true"]{background:#fff;scale:1.3}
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

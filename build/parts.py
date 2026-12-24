# -*- coding: utf-8 -*-
"""共通パーツ:どのページにも「同じ中身」で入るもの。直すのはここ1か所。

いまあるのは、フッターの案内(ご利用案内 / パンダキネマ の2列)だけ。
トップ(build.py)・作品ページ(game_pages.py)・遊びかた説明書と一覧(rules.py)が、同じ関数を呼ぶ。
手で作ってあるページ(404・ビビル文字ジェネレータ・カードモックツクールの使い方ガイド)には、build/sync_parts.py が同じ中身を差し込む。

役割の分け方(2026-12-24 に決定):
  ヘッダー  … サイト全体のナビゲーション
  CONTENTS … 作品や関連コンテンツの発見・回遊(カードの列。ここは残す)
  フッター  … サポートと、レーベルの公式情報への入口
作品への入口はヘッダーと CONTENTS にあるので、フッターには「作品」の列を置かない。

    parts.footer_nav(root, mode)
      root … そのページからサイトのトップへの相対パス。トップは ''、作品ページは '../../'。
             遊びかた説明書は '{{root}}' のまま渡す(あとで rules.py が置きかえる)
      mode … 'lang'  : <span lang="ja"> / <span lang="en">(トップ・作品ページ。その場で切り替わる)
             'class' : <span class="ja"> / <span class="en">(遊びかた説明書。言語ごとに別のページへ分ける)
             'ja'    : 日本語だけ(言語の切り替えがないページ。404 とビビル文字ジェネレータ)

リンク先はすべて今あるもの(トップの各欄、遊びかた説明書の一覧、BOOTH、メール)。フッターのためだけのページは作らない。
お知らせ・出展情報・パンダキネマについては、中身が増えたら独立したページを考える(それまではトップの欄へ)。
文言やならびを変えるときは、下の GROUPS を直す。見た目は FOOTER_CSS。
"""
import datetime
import html as H
import os

import yaml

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
  .pkf-h{margin:0 0 6px;font-size:11.5px;font-weight:700;letter-spacing:.1em;color:#9aa3a9}
  .pkf ul{margin:0;padding:0;list-style:none}
  .pkf li{margin:0;padding:0}
  .pkf a{display:inline-block;padding:5px 0;color:inherit;font-weight:600;text-decoration:none}
  .pkf a:hover{text-decoration:underline;text-underline-offset:4px}
  .pkf i{margin-left:.35em;font-style:normal;font-size:.85em;opacity:.65}
  @media (max-width:650px){
    .pkf{gap:22px 16px;max-width:none;padding:28px 0 26px}
    .pkf a{padding:7px 0}
  }
</style>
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
            inner('お知らせ', 'News', '#news'),
        ] + ([inner('出展情報', 'Events', '#event')] if _has_event() else [])),
    ]
    label = ' aria-label="フッターの案内"' + (' aria-label-en="Footer"' if mode == 'class' else '')
    out = [FOOTER_CSS, '<nav class="pkf"%s>' % label]
    for (ja, en), links in groups:
        out.append('  <div class="pkf-g"><p class="pkf-h">%s</p><ul>%s</ul></div>' % (
            T(ja, en), ''.join('<li>%s</li>' % a for a in links)))
    out.append('</nav>')
    return '\n'.join(out)

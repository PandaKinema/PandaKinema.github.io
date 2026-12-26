# -*- coding: utf-8 -*-
"""刷るURLの台帳(content/printed_urls.yml)に書いたURLが、全部まだあるかを確かめる。

印刷物に刷ったURLは、あとから直せない。ページを消したり、作品の key を変えたりして、刷ったURLが開けなくなるのを防ぐ。
GitHub Actions(build.yml)が、ほかの組み立てのあとに動かす。1つでも欠けていたら、ここで止まる(組み立て直したページは保存されない。
GitHub から「失敗」の知らせが届く)。直し方は、ページを元のURLに戻すか、本当に終えるなら「終了しました」の案内ページを同じURLに置く。

確かめること
  ・台帳の書き方(/ で始まる、ページは / で終わる、/preview/ ではない)
  ・そのURLのページのファイルがあること
  ・作品ページと遊びかた説明書は、元のデータ(content/games.yml、content/rules/<key>/)も残っていること
    (ファイルだけが古いまま残っていて、もう作り直されていない、という状態を見つけるため)
  ・「#〜」まで刷ったときは、その目印(id)がページにあること
"""
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, 'content', 'printed_urls.yml')
SITE = 'https://pandakinema.com'


def load(path):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f) or []


def check(entry, games):
    """1件を確かめる。問題があれば、その説明の一覧を返す(なければ空)"""
    url = str(entry.get('url') or '').strip()
    if url.startswith(SITE):
        url = url[len(SITE):]
    if not url.startswith('/'):
        return url, ['url は / で始めてください(例:/games/bibilu/rules/)']
    path, _, frag = url.partition('#')
    path = path.split('?', 1)[0]
    if path.startswith('/preview/'):
        return url, ['/preview/ のURLは刷れません(プレビューは消えるため)']
    last = path.rsplit('/', 1)[-1]
    if last and '.' not in last:
        return url, ['ページのURLは / で終えてください(%s/)' % path]
    rel = path.lstrip('/')
    f = os.path.join(ROOT, rel, 'index.html') if (rel == '' or rel.endswith('/')) else os.path.join(ROOT, rel)
    bad = []
    if not os.path.isfile(f):
        bad.append('ページがありません(%s)' % os.path.relpath(f, ROOT))
    m = re.match(r'^/games/([\w-]+)/(rules/(?:en/)?)?$', path)
    if m:
        key = m.group(1)
        if key not in games:
            bad.append('作品「%s」が content/games.yml にありません(key を変えた・消した?)' % key)
        elif m.group(2) and not os.path.isfile(os.path.join(ROOT, 'content', 'rules', key, 'meta.yml')):
            bad.append('遊びかた説明書の元(content/rules/%s/)がありません' % key)
        elif not m.group(2) and not games[key].get('page'):
            bad.append('作品「%s」の作品ページが、作らない設定になっています(games.yml の page が空)' % key)
    if frag and os.path.isfile(f):
        html = open(f, encoding='utf-8').read()
        if not re.search(r'\bid="%s"' % re.escape(frag), html):
            bad.append('ページの中に目印 #%s がありません' % frag)
    return url, bad


def main():
    if not os.path.isfile(LEDGER):
        print('check_urls: 台帳(content/printed_urls.yml)がありません(とばします)')
        return 0
    entries = load(LEDGER)
    games = {str(g.get('key')): g for g in load(os.path.join(ROOT, 'content', 'games.yml'))}
    ng = 0
    for e in entries:
        url, bad = check(e, games)
        if bad:
            ng += 1
            what = ' / '.join(str(e.get(k)) for k in ('work', 'edition', 'place', 'lang') if e.get(k))
            print('刷ったURLが開けなくなっています: %s%s  [%s]' % (SITE, url, what))
            for b in bad:
                print('    ・' + b)
    if ng:
        print('check_urls: %d 件のうち %d 件に問題があります。印刷物のURLは直せないので、ページを元のURLに戻してください。' % (len(entries), ng))
        return 1
    print('check_urls: 刷るURL %d 件、全部あります' % len(entries))
    return 0


if __name__ == '__main__':
    sys.exit(main())

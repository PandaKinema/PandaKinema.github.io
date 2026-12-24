# -*- coding: utf-8 -*-
"""手で作ってあるページに、共通パーツ(build/parts.py)を差し込む。

対象のページには、差し込む場所に次の2行の目印がある。この間だけを書きかえる(ほかは触らない)。
    <!-- pkf:start … -->
    <!-- pkf:end -->
目印がないページは、何もせずに知らせるだけ。GitHub Actions(build.yml)が、ほかの組み立てと一緒に動かす。
カードモックツクールの本体(card-mock-maker/index.html)は、道具の画面なので対象にしない。
"""
import os
import re

import parts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (ページ, トップへのパス, 言語の出し方)。どのページも、サイトの中へのリンクは / から書いてある
TARGETS = [
    ('404.html', '/', 'ja'),
    ('bibilu-moji/index.html', '/', 'ja'),
    ('card-mock-maker/guide/index.html', '/', 'lang'),
]
MARK = re.compile(r'(<!-- pkf:start[^\n]*-->\n).*?([ \t]*<!-- pkf:end -->)', re.S)


def main():
    changed = 0
    for rel, root, mode in TARGETS:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            print('sync_parts: %s がありません(とばします)' % rel)
            continue
        s = open(path, encoding='utf-8').read()
        if not MARK.search(s):
            print('sync_parts: %s に目印(pkf:start / pkf:end)がありません(とばします)' % rel)
            continue
        new = MARK.sub(lambda m: m.group(1) + parts.footer_nav(root, mode) + '\n' + m.group(2), s, count=1)
        if new != s:
            open(path, 'w', encoding='utf-8').write(new)
            changed += 1
    print('sync_parts: %d ページを更新' % changed)


if __name__ == '__main__':
    main()

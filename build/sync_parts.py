# -*- coding: utf-8 -*-
"""手で作ってあるページに、共通パーツ(build/parts.py)を差し込む。

対象のページには、差し込む場所に次の目印がある。この間だけを書きかえる(ほかは触らない)。
    <!-- pkc:start … -->  〜  <!-- pkc:end -->   CONTENTS(ほかのボードゲーム → ツールのカードの列)
    <!-- pkf:start … -->  〜  <!-- pkf:end -->   フッターの案内
目印がないページは、何もせずに知らせるだけ。GitHub Actions(build.yml)が、ほかの組み立てと一緒に動かす。
カードモックツクールの本体(card-mock-maker/index.html)は、道具の画面なので対象にしない。
"""
import os
import re

import parts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (ページ, トップへのパス, 言語の出し方, そのページ自身のツールの key)。どのページも、サイトの中へのリンクは / から書いてある
TARGETS = [
    ('404.html', '/', 'ja', None),
    ('bibilu-moji/index.html', '/', 'ja', 'moji'),
    ('card-mock-maker/guide/index.html', '/', 'lang', 'mockmaker'),
]


def mark(name):
    return re.compile(r'(<!-- %s:start[^\n]*-->\n).*?([ \t]*<!-- %s:end -->)' % (name, name), re.S)


def main():
    changed = 0
    for rel, root, mode, here in TARGETS:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            print('sync_parts: %s がありません(とばします)' % rel)
            continue
        s = new = open(path, encoding='utf-8').read()
        for name, html in (('pkc', parts.contents(root, mode, here)), ('pkf', parts.footer_nav(root, mode))):
            if not mark(name).search(new):
                print('sync_parts: %s に目印(%s:start / %s:end)がありません(とばします)' % (rel, name, name))
                continue
            new = mark(name).sub(lambda m: m.group(1) + html + '\n' + m.group(2), new, count=1)
        if new != s:
            open(path, 'w', encoding='utf-8').write(new)
            changed += 1
    print('sync_parts: %d ページを更新' % changed)


if __name__ == '__main__':
    main()

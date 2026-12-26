# -*- coding: utf-8 -*-
"""日本語と英語が対になっている欄で、日本語だけ変わったもの(と、英語がまだ無いもの)を知らせる。

編集画面(Pages CMS)では、英語の欄を隠してある。日本語だけ直すと、英語は古いまま残る。それに気づくための点検。
知らせは、組み立ての記録(手元の画面と、GitHub Actions の記録)に出すだけ。公開ページには何も出さない。
組み立ても止めない(この点検が動かなくても、サイトの保存は続く)。

しくみ
  ・「英語を確かめた時点の、日本語と英語の対」を、控え(build/en_synced.json)に持つ。文そのものではなく、短い目印(ハッシュ)で持つ
  ・いまの対が控えに無いとき、知らせる
      日本語だけ変わった  … 同じ英語が、別の日本語との対で控えにある(=英語が古いかもしれない)
      英語がまだ無い      … 日本語はあるのに、英語が空
      英語だけ変わった/新しい対 … 英語を書いたあと、控えを書きなおしていない
  ・並べかえや、項目の追加・削除では知らせない(場所ではなく、対の中身で見ているため)

使い方
  python build/en_check.py           … 点検して知らせる
  python build/en_check.py --stamp   … いまの対を「確かめた」として、控えを書きなおす
                                       (英語を直したあと。または、日本語の直しが英語に関係ないと確かめたあと)

見るもの
  ・content/*.yml、content/pages/*.yml、content/rules/*/meta.yml の「〜_ja と 〜_en」の対
    (name と name_en のように、日本語の側に _ja が付かない対も見る)
  ・content/rules/*/body.html の、class="ja" の要素と、すぐ後ろの class="en" の要素の対。
    それと、同じタグの中の属性の対(aria-label と aria-label-en、alt と alt-en など)
見ないもの
  ・プログラムやテンプレートの中に書いた言葉(build/*.py、build/*.html)。
    読み上げ用の言葉は、build/parts.py が別に知らせる(「英語がない読み上げ用の言葉」)
"""
import glob
import hashlib
import json
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, 'build', 'en_synced.json')

# build/rules.py と同じ読み方(タグ、閉じタグのいらない要素、class)
TAG = re.compile(r'<(/?)([a-zA-Z0-9]+)\b[^>]*?(/?)>')
VOID = {'br', 'img', 'wbr', 'meta', 'link', 'input', 'hr', 'source'}
CLS = re.compile(r'\bclass="([^"]*)"')
ATTR_EN = re.compile(r'(?<![\w-])([a-zA-Z][\w-]*)-en="([^"]*)"')
ID = re.compile(r'\bid="([^"]+)"')

# 一覧の中の1件を、番号ではなく名前で呼ぶための欄(記録を読みやすくするだけ。点検の結果には関係しない)
IDENT = ('key', 'id', 'date', 'yt', 'name', 'name_ja', 'title_ja', 'text_ja', 'role_ja')


def norm(v):
    """くらべる前の形:前後の空白を取り、空白の並びは1つにする(編集画面の保存で改行の入り方が変わっても、同じとみなす)"""
    if v is None:
        return ''
    return re.sub(r'\s+', ' ', str(v)).strip()


def mark(s):
    return hashlib.sha1(s.encode('utf-8')).hexdigest()[:10]


def short(s, n=46):
    s = re.sub(r'<[^>]+>', '', s)
    return s if len(s) <= n else s[:n] + '…'


# ---------- 対を集める ----------

def yml_pairs(path):
    """(欄の名前, 日本語, 英語, 場所) を順に返す"""
    with open(path, encoding='utf-8') as f:
        data = yaml.safe_load(f)
    out = []

    def label(item, i):
        if isinstance(item, dict):
            for k in IDENT:
                if item.get(k) not in (None, ''):
                    return short(norm(item[k]), 18)
        return str(i + 1)

    def walk(o, where):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(k, str) and k.endswith('_en'):
                    stem = k[:-3]
                    partner = stem + '_ja' if stem + '_ja' in o else stem if stem in o else None
                    if partner and not isinstance(v, (dict, list)) and not isinstance(o[partner], (dict, list)):
                        out.append((stem, norm(o[partner]), norm(v), (where + '.' + stem).lstrip('.')))
                walk(v, (where + '.' + str(k)) if isinstance(v, (dict, list)) else where)
        elif isinstance(o, list):
            for i, x in enumerate(o):
                walk(x, '%s[%s]' % (where, label(x, i)))

    walk(data, '')
    return out


def close_of(s, name, start):
    depth = 1
    for m in TAG.finditer(s, start):
        if m.group(2).lower() != name or name in VOID:
            continue
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.start(), m.end()
    raise ValueError('閉じタグがない: ' + name)


def html_pairs(path):
    """遊びかた説明書の本文。(欄の名前, 日本語, 英語, 場所) と、対になっていない所の一覧を返す"""
    with open(path, encoding='utf-8') as f:
        src = f.read()
    out, odd = [], []
    section, skip_to = '', 0
    jas, ens = [], []   # 日本語の並びと、そのあとに続く英語の並び(「日・英・日・英」も「日・日・英・英」もある)

    def flush():
        if len(jas) == len(ens):
            for (ja, where), (en, _) in zip(jas, ens):
                out.append(('text', ja, en, where))
        else:   # 数が合わないときは、ひとまとめにして1つの対として見る
            out.append(('text', ' / '.join(j for j, _ in jas), ' / '.join(e for e, _ in ens), jas[0][1]))
        del jas[:], ens[:]

    for m in TAG.finditer(src):
        if m.group(1):
            continue
        tag = m.group(0)
        line = src.count('\n', 0, m.start()) + 1
        i = ID.search(tag)
        if i and m.group(2).lower() in ('h2', 'h3', 'section'):
            section = i.group(1)
        where = '%s 行%d' % (('#' + section) if section else '', line)
        # 属性の対(〜 と 〜-en)
        for a in ATTR_EN.finditer(tag):
            ja = re.search(r'(?<![\w-])%s="([^"]*)"' % re.escape(a.group(1)), tag)
            if ja:
                out.append(('@' + a.group(1), norm(ja.group(1)), norm(a.group(2)), where.strip()))
        # 要素の対(class="ja" と、すぐ後ろの class="en")。入れ子の内側は見ない
        if m.start() < skip_to:
            continue
        c = CLS.search(tag)
        cls = c.group(1).split() if c else []
        lang = 'ja' if 'ja' in cls else 'en' if 'en' in cls else None
        if not lang:
            continue
        name = m.group(2).lower()
        if m.group(3) or name in VOID:
            inner, end = '', m.end()
        else:
            s, end = close_of(src, name, m.end())
            inner = src[m.end():s]
        skip_to = end
        if lang == 'ja':
            if ens:
                flush()
            jas.append((norm(inner), where.strip()))
        elif jas:
            ens.append((norm(inner), where.strip()))
        else:
            odd.append((where.strip(), '英語の前に日本語がない: ' + short(norm(inner))))
    if jas and ens:
        flush()
    for ja, where in jas:
        odd.append((where, '日本語の次に英語がない: ' + short(ja)))
    return out, odd


def collect():
    """{ファイル: [(欄, 日本語, 英語, 場所), …]} と、対になっていない所"""
    files, odd = {}, {}
    ymls = sorted(glob.glob(os.path.join(ROOT, 'content', '*.yml'))
                  + glob.glob(os.path.join(ROOT, 'content', 'pages', '*.yml'))
                  + glob.glob(os.path.join(ROOT, 'content', 'rules', '*', 'meta.yml')))
    for p in ymls:
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        ps = [x for x in yml_pairs(p) if x[1] or x[2]]
        if ps:
            files[rel] = ps
    for p in sorted(glob.glob(os.path.join(ROOT, 'content', 'rules', '*', 'body.html'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        ps, o = html_pairs(p)
        files[rel] = [x for x in ps if x[1] or x[2]]
        if o:
            odd[rel] = o
    return files, odd


# ---------- 控え ----------

def load_ledger():
    if not os.path.exists(LEDGER):
        return None
    with open(LEDGER, encoding='utf-8') as f:
        d = json.load(f)
    return {rel: set(tuple(x.split('|')) for x in rows) for rel, rows in d.get('files', {}).items()}


def save_ledger(files):
    d = {
        '_about': '日本語と英語の対を、英語を確かめた時点の形で控えたもの(欄|日本語の目印|英語の目印)。'
                  '手で直さない。python build/en_check.py --stamp で書きなおす。説明は build/en_check.py の先頭',
        'files': {},
    }
    n = 0
    for rel in sorted(files):
        rows = sorted(set('%s|%s|%s' % (stem, mark(ja), mark(en)) for stem, ja, en, _ in files[rel] if en))
        if rows:
            d['files'][rel] = rows
            n += len(rows)
    with open(LEDGER, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=0)
        f.write('\n')
    return n


# ---------- 点検 ----------

KINDS = [
    ('ja', '日本語だけ変わった(英語が古いかもしれません)'),
    ('none', '英語がまだ無い'),
    ('odd', '日本語と英語が対になっていない'),
    ('en', '英語だけ変わった(控えを書きなおしていません)'),
    ('new', '新しい対(控えにまだありません)'),
]


def check(files, odd, ledger):
    """知らせの一覧 [(種類, ファイル, 場所, 日本語, 英語)] を返す"""
    notes = []
    for rel, ps in files.items():
        known = ledger.get(rel, set())
        by_en = set((s, e) for s, _, e in known)
        by_ja = set((s, j) for s, j, _ in known)
        seen = set()
        for stem, ja, en, where in ps:
            key = (stem, mark(ja), mark(en))
            if key in known or key in seen:
                continue
            seen.add(key)
            if not en:
                kind = 'none'
            elif (stem, key[2]) in by_en:
                kind = 'ja'
            elif (stem, key[1]) in by_ja:
                kind = 'en'
            else:
                kind = 'new'
            notes.append((kind, rel, where, ja, en))
    for rel, o in odd.items():
        for where, msg in o:
            notes.append(('odd', rel, where, msg, ''))
    return notes


def report(files, notes):
    total = sum(len(v) for v in files.values())
    if not notes:
        print('en_check: 日本語と英語の対 %d 件。日本語だけ変わった欄はありません' % total)
        return
    print('en_check: 日本語と英語の対 %d 件。お知らせ %d 件(組み立ては止めません。公開ページには出ません)' % (total, len(notes)))
    for kind, title in KINDS:
        rows = [n for n in notes if n[0] == kind]
        if not rows:
            continue
        print('  お知らせ:%s %d 件' % (title, len(rows)))
        for _, rel, where, ja, en in rows:
            print('    %s  %s' % (rel, where))
            print('        日本語: %s' % short(ja, 70))
            if kind != 'odd':
                print('        英語  : %s' % (short(en, 70) if en else '(空)'))
    print('  → 英語を直すか、このままでよいと確かめたら  python build/en_check.py --stamp')
    if os.environ.get('GITHUB_ACTIONS'):
        stale = sum(1 for n in notes if n[0] in ('ja', 'none'))
        if stale:
            print('::warning title=英語が古いかもしれない欄があります::日本語だけ変わった欄・英語がまだ無い欄が %d 件。'
                  'この手順の記録に一覧があります(build/en_check.py)' % stale)


def main():
    files, odd = collect()
    ledger = load_ledger()
    if '--stamp' in sys.argv[1:]:
        if ledger is not None:
            notes = check(files, odd, ledger)
            report(files, notes)
        n = save_ledger(files)
        left = sum(1 for ps in files.values() for p in ps if not p[2])
        print('en_check: 控えを書きなおしました(%d 件)%s' % (n, ('。英語が空の %d 件は、控えに入れていません' % left) if left else ''))
        return
    if ledger is None:
        print('en_check: 控え(build/en_synced.json)がありません。python build/en_check.py --stamp で作ります')
        return
    report(files, check(files, odd, ledger))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:   # この点検のせいで、サイトの保存を止めない
        print('en_check: 点検そのものが動きませんでした(%s: %s)。組み立ては続けます' % (type(e).__name__, e))
    sys.exit(0)

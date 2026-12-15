"""命令入口：`build` 建置詞典與方案，`lookup` 查字詞讀音，`check` 用 librime 回放按鍵。"""

import argparse
import csv
from pathlib import Path

from swatow import check, phonology, rime, sandhi, sources
from swatow.chars import Chars
from swatow.forms import Forms
from swatow.words import Lexicon, is_han

def write_tsv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE, escapechar='\\')
        writer.writerow(header)
        writer.writerows(rows)

def build() -> None:
    sources.fetch()
    puj = phonology.Puj(sources.read('rules'))
    forms = Forms()
    chars = Chars(puj, forms)
    lexicon = Lexicon(chars, puj, forms)
    entries = lexicon.entries()
    single = [(char, tlo, weight) for char in sorted(chars.readings) if is_han(char) and forms.standard(char) for tlo, weight in lexicon.char_weights(char)]
    rime.write(sources.ROOT, single, entries)

    report = sources.BUILD
    write_tsv(report / 'index.tsv', ['詞', '讀音', '連讀', '權重', '依據'], [[c, t, '', w, '字表'] for c, t, w in single] + [[e.word, ' '.join(e.tlo), ' / '.join(e.notations), e.weight, e.basis] for e in entries])
    doubtful = sorted((e for e in entries if e.doubtful), key=lambda e: -e.weight)
    write_tsv(report / 'review.tsv', ['詞', '讀音', '八股文詞頻', '依據', '存疑字'], [[e.word, ' '.join(e.tlo), e.weight, e.basis, ''.join(e.doubtful)] for e in doubtful])
    write_tsv(report / 's2t.tsv', ['簡體', 'OpenCC', '出處'], [[form, converted, ' '.join(sorted(refs))] for form, (converted, refs) in sorted(forms.unchecked.items())])
    write_tsv(report / 'unaligned.tsv', ['詞', '原碼', '出處'], [[word, ex.code, f'{ex.origin}:{ex.line}'] for ex, word in lexicon.unaligned])
    write_tsv(report / 'missing.tsv', ['字', '八股文字頻'], [[char, weight] for char, weight in lexicon.missing.most_common()])
    # 非標準字形（如簡體字）不入詞典，其讀音不必判斷。
    write_tsv(report / 'uncertain.tsv', ['字', '暫定潮羅', '出處', '原碼', '粵拼'], [[char, tlo, origin, code, ' '.join(chars.jyutping.get(char, []))] for (char, tlo), (origin, code) in chars.uncertain.items() if forms.standard(char)])
    print(f'單字讀音 {len(single)}，多字詞 {len(entries)}；待判：拼合存疑 {len(doubtful)}，簡轉繁未校 {len(forms.unchecked)}，韻部未定 {sum(forms.standard(char) for char, _ in chars.uncertain)}')

def lookup(texts: list[str]) -> None:
    """列出讀音、連讀寫法與依據；有連讀寫法時按汕頭市區調值表推算各音節調值。"""
    accent = sandhi.Accent()
    rows = sources.table(sources.BUILD / 'index.tsv')
    for text in texts:
        matches = [row for row in rows if row['詞'] == text]
        if not matches:
            print(f'{text}\t詞典未收')
        for row in matches:
            pitches = ' / '.join('-'.join(map(str, accent.pitches(n))) for n in row['連讀'].split(' / ') if n)
            print('\t'.join([text, row['讀音'], row['連讀'], pitches, row['權重'], row['依據']]))

def main() -> None:
    parser = argparse.ArgumentParser(prog='python -m swatow')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('build', help='下載固定版本的來源，生成根目錄的方案與詞典，以及 build/ 下的待判報表')
    lookup_parser = commands.add_parser('lookup', help='查字詞的讀音、連讀寫法、推算調值與依據（需先建置）')
    lookup_parser.add_argument('texts', nargs='+')
    commands.add_parser('check', help='用 librime 部署根目錄的方案，回放 data/typing.tsv')
    args = parser.parse_args()
    if args.command == 'build':
        build()
    elif args.command == 'lookup':
        lookup(args.texts)
    else:
        check.run()

main()

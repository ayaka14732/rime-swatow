"""《潮汕方言白話字辭典》的連字符寫法：從寫法定出各音節的聲調地位，再按汕頭市區調值表推算調值。

寫法（見 https://pujdict.sourceforge.io/doc/hyphens.html）：連調組內讀前變調的字之後緊接單連字符，讀本調的字之後是空格；同一個詞內非首字之前緊接單連字符，與前一條重合時合為一個；輕聲從 `--` 開始，到空格為止。例如 `nang5--mo2`、`ham5-tsin5 -peng6`、`ua2 si6- tio5-suann1-nang5`。

聲調地位：X 本調，Y 前變調，W 重讀前變調（X 的前一字，與 X 同組同詞），Z 輕聲。
"""

import re

from swatow.sources import read

def split(notation: str) -> tuple[list[str], list[str]]:
    """拆成音節與分隔符。分隔符比音節多一個：第 i 個在第 i 個音節之前，最後一個在句末。"""
    syllables: list[str] = []
    separators: list[str] = []
    separator = ''
    for token in re.findall(r'[^- ]+|[- ]+', notation):
        if token[0] in '- ':
            separator += token
            continue
        syllables.append(token)
        separators.append(separator)
        separator = ''
    return syllables, separators + [separator]

def join(syllables: tuple[str, ...], separators: list[str]) -> str:
    return separators[0] + ''.join(syllable + separator for syllable, separator in zip(syllables, separators[1:]))

def positions(notation: str) -> list[str]:
    syllables, separators = split(notation)
    result = []
    neutral = '--' in separators[0]
    for i in range(len(syllables)):
        after = separators[i + 1]
        if neutral:
            result.append('Z')
            neutral = after.startswith('-')
        elif '--' in after:
            result.append('X')
            neutral = True
        elif after.startswith('-'):
            result.append('Y')
        else:
            result.append('X')
    for i in range(1, len(syllables)):
        if result[i] == 'X' and result[i - 1] == 'Y' and separators[i] == '-':
            result[i - 1] = 'W'
    return result

class Accent:
    """pujbase accents.yml 的汕頭市區（ShanTou_ShiQu）調值表。"""

    def __init__(self):
        block = read('accents').split('\nShanTou_ShiQu:\n', 1)[1].split('\n  rules:', 1)[0]
        self.tables = {name: [int(v) for v in values.split(',')] for name, values in re.findall(r'(citation|sandhi|sandhi_em|neutral): \[([^\]]+)\]', block)}
        self.groups = {pair: tuple(int(v) for v in values.split('-')) for pair, values in re.findall(r'(\d-\d): (\d+-\d+)', block)}

    def pitches(self, notation: str) -> list[int]:
        """各音節的五度調值。W 與 X 的調類組合列在 group 表時按組合取值。"""
        syllables, _ = split(notation)
        tones = [int(s[-1]) for s in syllables]
        table = {'X': 'citation', 'Y': 'sandhi', 'W': 'sandhi_em', 'Z': 'neutral'}
        marks = positions(notation)
        result = [self.tables[table[mark]][tone - 1] for mark, tone in zip(marks, tones)]
        for i in range(1, len(marks)):
            if marks[i - 1] == 'W' and (pair := f'{tones[i - 1]}-{tones[i]}') in self.groups:
                result[i - 1], result[i] = self.groups[pair]
        return result

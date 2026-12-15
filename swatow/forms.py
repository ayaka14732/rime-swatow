"""字形：詞典一律用 OpenCC 標準繁體（如「爲」「峯」「牀」）。簡體來源經 OpenCC 轉換，一簡對多繁的字由 data/s2t.tsv 人工校對。"""

import opencc

from swatow.sources import DATA, read, table

def _mapping(source_id: str) -> dict[str, list[str]]:
    result = {}
    for line in read(source_id).splitlines():
        if '\t' in line and not line.startswith('#'):
            key, values = line.split('\t')
            result[key] = values.split()
    return result

class Forms:
    def __init__(self):
        self.s2t = opencc.OpenCC('s2t.json')
        self.t2s = opencc.OpenCC('t2s.json')
        # 查讀音時用來找異體的轉換：標準字形與台、港、日字形互查。
        self.variant_converters = [opencc.OpenCC(f'{name}.json') for name in ('t2tw', 't2hk', 'tw2t', 'hk2t', 'jp2t')]
        self.st_chars = _mapping('stchars')
        self.ambiguous = {key for key, values in self.st_chars.items() if len(values) > 1}
        self.checked = {row['簡體']: row['繁體'] for row in table(DATA / 's2t.tsv')}
        self.unchecked: dict[str, tuple[str, set[str]]] = {}

    def standard(self, char: str) -> bool:
        simplified = self.t2s.convert(char)
        return char in self.st_chars.get(simplified, [simplified])

    def variants(self, char: str) -> list[str]:
        return [c.convert(char) for c in self.variant_converters]

    def traditional(self, form: str, reference: str) -> str:
        """簡體詞形轉繁體。含一簡對多繁字的詞先查人工校對表，未校對的照 OpenCC 轉換並記下待校。"""
        if not any(ch in self.ambiguous for ch in form):
            return self.s2t.convert(form)
        if form in self.checked:
            return self.checked[form]
        converted = self.s2t.convert(form)
        self.unchecked.setdefault(form, (converted, set()))[1].add(reference)
        return converted

    def normalize(self, word: str, reference: str) -> str:
        """繁體詞形換成 OpenCC 標準：各字都是標準字形時照舊，否則轉成簡體再按 `traditional()` 轉回。

        字形以 OpenCC 對整詞的轉換結果為準，所以「粽子」作「糉子」、「巔峰」作「巔峯」，「倒霉」「恒大」則照 OpenCC 的詞組表保留。
        """
        if all(self.standard(ch) for ch in word):
            return word
        return self.traditional(self.t2s.convert(word), reference)

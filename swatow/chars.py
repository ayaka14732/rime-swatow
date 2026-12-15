"""單字讀音表：以 dieghv 汕頭表為市區讀音依據，以 pujbase 字條取潮羅韻部、文白與常用度，再套用 data/chars.tsv 的判斷。"""

import re
from dataclasses import dataclass, field

from swatow import phonology
from swatow.forms import Forms
from swatow.sources import DATA, read, table

# pujbase 的文白標記與使用頻率標記，見其 README。
COLLOQUIAL, LITERARY, CONVENTIONAL, UNKNOWN = 1, 2, 3, -1
FREQUENCY_PRIOR = {0: 10.0, 1: 3.0, 2: 1.0, 3: 0.3}

@dataclass
class Reading:
    tlo: str
    category: int
    frequency: int
    origins: set[str] = field(default_factory=set)

    @property
    def key(self) -> str:
        return phonology.shantou(self.tlo)

@dataclass
class Example:
    word: str
    code: str
    origin: str
    line: int

class Chars:
    def __init__(self, puj: phonology.Puj, forms: Forms):
        self.forms = forms
        self.readings: dict[str, list[Reading]] = {}
        self.defaults: dict[str, str] = {}
        # 只在詞尾生效的預設讀音，如「X中」的「中」取 tang1。
        self.final_defaults: dict[str, str] = {}
        self.examples: list[Example] = []
        # 韻部推不出的讀音，鍵為（字, 暫定潮羅），值為（出處, 原碼）。
        self.uncertain: dict[tuple[str, str], tuple[str, str]] = {}
        self.optional_nasal: list[tuple[str, Reading, Reading]] = []
        self.jyutping: dict[str, list[str]] = {}
        self.fucheng = {char: codes.split('|') for char, codes in (line.split('#') for line in read('chars').splitlines() if '#' in line)}
        for line in read('jyutping').split('\n...\n', 1)[1].splitlines():
            fields = line.split('\t')
            if len(fields) >= 2:
                self.jyutping.setdefault(fields[0], []).append(fields[1])
        # pujbase 字條的簡體字頭對應的繁體字頭。
        self.traditional: dict[str, str] = {}
        # 借用異體讀音的字及其所借的字。
        self.borrowed: dict[str, str] = {}
        self._load_pujbase(puj)
        self._load_dieghv()
        self._resolve_optional_nasal()
        self._apply_decisions()

    def get(self, char: str, key: str) -> Reading | None:
        return next((r for r in self.readings.get(char, ()) if r.key == key), None)

    def _add(self, char: str, reading: Reading) -> Reading:
        if (old := self.get(char, reading.key)) is None:
            self.readings.setdefault(char, []).append(reading)
            return reading
        old.origins |= reading.origins
        if old.category == UNKNOWN:
            old.category = reading.category
        old.frequency = min(old.frequency, reading.frequency)
        return old

    def _add_pujbase(self, char: str, variants: list[str], category: int, frequency: int) -> list[Reading]:
        stored = [self._add(char, Reading(tlo, category, frequency, {'pujbase'})) for tlo in variants]
        if len(stored) == 2 and stored[0] is not stored[1]:
            self.optional_nasal.append((char, stored[0], stored[1]))
        return stored

    def _load_pujbase(self, puj: phonology.Puj) -> None:
        """字條格式：`- 繁,簡:`，其下每行 `聲,韻,調,文白,頻率,假借字:`，再下為釋義與例詞，或 aka／aka_replace 的口音異讀。"""
        char = ''
        current: list[Reading] = []
        accent_block = ''
        for number, line in enumerate(read('entries').splitlines(), 1):
            if m := re.fullmatch(r'- (.+?),(.+?):\s*', line):
                char = m.group(1)
                self.traditional.setdefault(m.group(2), char)
                current = []
                continue
            if m := re.fullmatch(r'   ([a-z0-9]+),([^,]*),(\d),(-?\d),(-?\d),[^:]*:\s*', line):
                initial, final, tone, category, frequency = m.groups()
                accent_block = ''
                # 頻率 -1 表示各地有口音差，按「常用」處理。頻率 3（罕用）的多是文讀，成語、書面詞會用到，照收但權重最低。
                current = self._add_pujbase(char, puj.tlo('' if initial == '0' else initial, final, tone), int(category), 1 if frequency == '-1' else int(frequency))
                continue
            if m := re.fullmatch(r'    (aka|aka_replace):\s*', line):
                accent_block = m.group(1)
                continue
            if accent_block and current and (m := re.fullmatch(r'     ShanTou_ShiQu: (.+)', line)):
                if accent_block == 'aka_replace':
                    self.readings[char] = [r for r in self.readings[char] if all(r is not c for c in current)]
                for code in m.group(1).split('/'):
                    initial, final, tone = code.split(',')
                    self._add_pujbase(char, puj.tlo('' if initial == '0' else initial, final, tone), current[0].category, current[0].frequency)
                continue
            for word, code in re.findall(r'\["([^"]+)", "([^"]+)"', line):
                self.examples.append(Example(word, code, 'entries', number))

    def _resolve_optional_nasal(self) -> None:
        """可鼻化可不鼻化的兩讀按 dieghv 的汕頭實讀取捨（如「潮」tio5、「愛」ainn3），dieghv 未收的只留鼻化讀法。"""
        for char, nasal, oral in self.optional_nasal:
            if 'dieghv' in nasal.origins and 'dieghv' in oral.origins:
                continue
            drop = nasal if 'dieghv' in oral.origins else oral
            self.readings[char] = [r for r in self.readings[char] if r is not drop]

    def _load_dieghv(self) -> None:
        for number, line in enumerate(read('dieghv').splitlines(), 1):
            fields = line.split('\t')
            if len(fields) < 2 or line.startswith('#') or not re.fullmatch(r'[a-z]+[1-8]( [a-z]+[1-8])*', fields[1]):
                continue
            word, code = fields[0], fields[1]
            if len(word) == 1:
                phonetic = phonology.from_dieghv(code)
                if (old := self.get(word, phonology.shantou(phonetic))) is not None:
                    old.origins.add('dieghv')
                else:
                    tlo, certain = phonology.guess_tlo(phonetic, self.rhymes(word), self.tlos(word))
                    self._add(word, Reading(tlo, UNKNOWN, 0, {'dieghv'}))
                    if not certain:
                        self.uncertain[word, tlo] = (f'dieghv:{number}', code)
            else:
                self.examples.append(Example(word, code, 'dieghv', number))

    def _apply_decisions(self) -> None:
        """兩份汕頭字表都沒有的字，先借異體讀音或取府城字音，再套用判斷；這些字排在最後，借來的讀音才是判斷後的。"""
        for row in sorted(table(DATA / 'chars.tsv'), key=lambda row: row['字'] not in self.readings):
            self.ensure(row['字'])
            {'增': self._decide_add, '刪': self._decide_drop, '預設': self._decide_default, '詞尾預設': self._decide_final_default}[row['處理']](row['字'], row['讀音'])

    def _decide_add(self, char: str, tlo: str) -> None:
        if (old := self.get(char, phonology.shantou(tlo))) is None:
            self._add(char, Reading(tlo, UNKNOWN, 0, {'chars.tsv'}))
            return
        self.uncertain.pop((char, old.tlo), None)
        old.tlo = tlo
        old.origins.add('chars.tsv')

    def _decide_drop(self, char: str, tlo: str) -> None:
        self.readings[char] = [r for r in self.readings[char] if r.tlo != tlo]
        self.uncertain.pop((char, tlo), None)

    def _decide_default(self, char: str, tlo: str) -> None:
        self.defaults[char] = tlo

    def _decide_final_default(self, char: str, tlo: str) -> None:
        self.final_defaults[char] = tlo

    def rhymes(self, char: str) -> set[str]:
        """推定潮羅韻部用的粵拼韻攝組。粵拼字表以繁體為字頭，簡體字查其 OpenCC 繁體。"""
        codes = self.jyutping.get(char) or self.jyutping.get(self.forms.s2t.convert(char), ())
        return {phonology.rhyme_group(code) for code in codes} - {''}

    def tlos(self, char: str) -> list[str]:
        return [r.tlo for r in self.readings.get(char, ())]

    def ensure(self, char: str) -> bool:
        """字表沒有的字先借異體讀音，再試府城字音。"""
        return char in self.readings or self.borrow(char, self.forms.variants(char)) or self.from_fucheng(char)

    def borrow(self, char: str, variants: list[str]) -> bool:
        """字表沒有的字借用異體的讀音，如「爲」借「為」、「峯」借「峰」。"""
        candidates = [self.traditional.get(char, char)] + variants
        variant = next((v for v in candidates if v != char and v in self.readings), None)
        if variant is None:
            return False
        self.readings[char] = [Reading(r.tlo, r.category, r.frequency, {f'異體:{variant}'}) for r in self.readings[variant]]
        self.borrowed[char] = variant
        return True

    def from_fucheng(self, char: str) -> bool:
        """兩份汕頭字表與異體都查不到的罕用字，取 teochew-g2p 的府城字音換算，韻部按粵拼推定。"""
        codes = self.fucheng.get(char) or self.fucheng.get(self.forms.t2s.convert(char))
        if not codes:
            return False
        for code in codes:
            tlo, certain = phonology.guess_tlo(phonology.from_fucheng(code), self.rhymes(char), self.tlos(char))
            self._add(char, Reading(tlo, UNKNOWN, 2, {'府城'}))
            if not certain:
                self.uncertain[char, tlo] = ('府城字表', code)
        return True

    def prior(self, reading: Reading) -> float:
        bonus = 2.0 if 'dieghv' in reading.origins else 1.0
        return FREQUENCY_PRIOR[reading.frequency] * bonus

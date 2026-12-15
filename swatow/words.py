"""整詞讀音。

各詞表的整詞讀音逐字對齊到字音表，取得潮羅寫法；八股文（rime-essay）的書面詞形先查這些整詞證據，查不到時按已知詞切分拼合，剩下的字取該字在詞中的預設讀音。人工判斷記在 data/words.tsv，優先於一切自動結果。
"""

import csv
import logging
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import jieba

from swatow import phonology, sandhi
from swatow.chars import LITERARY, Chars, Example
from swatow.forms import Forms
from swatow.sources import DATA, read, table

jieba.setLogLevel(logging.WARNING)

# 用《潮汕方言白話字辭典》連字符寫法記錄連讀分組的來源，見 swatow/sandhi.py。
HYPHENATED = ('entries', 'phrases', 'swatow2', 'swatow3')

# 證據層級：汕頭本地記錄優先，其次是按汕頭規則換算的 pujbase，最後是府城音的 teochew-g2p 詞表。
TIERS = {
    'dieghv': 0,
    'idioms': 0,
    'swatow2': 0,
    'swatow3': 0,
    'entries': 1,
    'phrases': 1,
    'common': 2,
    'teochew': 2,
    'place': 2,
    'history': 2,
    'reign': 2,
}
FUCHENG = ('common', 'teochew', 'place', 'history', 'reign')
TRADITIONAL = ('dieghv',)

# 八股文沒有收的方言詞，按證據層級給權重；八股文詞頻為 0（只收詞形、未見用例）的詞同樣處理。八股文二字詞（詞頻 100 以上）的中位數約 540，
# 30000 約為第 99.3 百分位；汕頭本地詞要能勝過普通話說法（「食飯」對「喫飯」詞頻 31690），所以第 0 層取 30000。
DIALECT_WEIGHTS = (30000, 10000, 3000)
ESSAY_MIN_WEIGHT = 100

# 行政區劃資料中潮汕四市（汕頭、汕尾、潮州、揭陽）的區縣與鄉鎮街道名。八股文沒有的按此權重收。
PLACE_CITIES = ('4405', '4415', '4451', '4452')
PLACE_WEIGHT = 3000
# 開發區、試驗區、農林場等行政單位的名稱，平常不會照打，不收。
PLACE_EXCLUDED = r'开发|试验|工业园|管理|苗圃|农场|林场|茶场'

@dataclass
class Evidence:
    word: str
    tlo: tuple[str, ...]
    origin: str
    line: int
    notation: str | None

    @property
    def tier(self) -> int:
        return TIERS[self.origin]

@dataclass
class Entry:
    word: str
    tlo: tuple[str, ...]
    weight: int
    basis: str
    doubtful: list[str] = field(default_factory=list)
    notations: list[str] = field(default_factory=list)

def is_han(text: str) -> bool:
    return all(unicodedata.name(ch, '').startswith('CJK') for ch in text)

def _raw_examples(chars: Chars) -> list[Example]:
    """各來源的原始詞條：詞形（可能是簡體）、原碼、來源與行號。"""
    examples = list(chars.examples)
    for number, line in enumerate(read('idioms').splitlines(), 1):
        if m := re.match(r'\{P \d+\}【(.+?)】\s*(.+)', line):
            examples.append(Example(m.group(1), m.group(2).strip(), 'idioms', number))
    for origin in ('swatow2', 'swatow3', 'phrases'):
        for number, line in enumerate(read(origin).splitlines(), 1):
            if m := re.match(r'- ([^|]+)\|([^|]+)\|', line):
                examples.append(Example(m.group(1), m.group(2), origin, number))
            # 例句只取四字以內的短語，較長的是句子，不宜收作詞條。
            for word, code in re.findall(r'- \[ ?([^,\]]{2,4}?), ([^,\]]+?),', line):
                examples.append(Example(word, code, origin, number))
    for origin in FUCHENG:
        for number, line in enumerate(read(origin).splitlines(), 1):
            if '#' in line:
                word, code = line.split('#', 1)
                examples.append(Example(word, code, origin, number))
    return examples

def _readings(example: Example) -> list[tuple[list[str], list[str] | None]]:
    """一條原碼可含多讀，每讀拆成音節與分隔符。白話字以「/」分讀，保留連字符寫法；府城詞表以「|」標出單一音節的又讀，沒有分組資訊。"""
    if example.origin in FUCHENG:
        options = [syllable.split('|') for syllable in example.code.split()]
        combos: list[list[str]] = [[]]
        for option in options:
            combos = [combo + [choice] for combo in combos for choice in option]
        return [(combo, None) for combo in combos]
    readings = [sandhi.split(code) for code in example.code.split('/')]
    return [(codes, separators if example.origin in HYPHENATED else None) for codes, separators in readings]

def _place_names() -> list[tuple[str, str]]:
    """潮汕四市的區縣、鄉鎮街道名（簡體）及其代碼。全稱之外另收去掉「鎮」「街道」等後綴的主幹（如「甲東鎮」「甲東」）。"""
    names = []
    for source_id in ('divisions_areas', 'divisions_streets'):
        for row in csv.DictReader(read(source_id).splitlines()):
            if row['cityCode'] in PLACE_CITIES and not re.search(PLACE_EXCLUDED, row['name']):
                names.append((row['name'], row['code']))
                stem = re.sub(r'(街道|镇|乡|区|县|市)$', '', row['name'])
                if stem != row['name'] and len(stem) > 1:
                    names.append((stem, row['code']))
    return names

class Lexicon:
    def __init__(self, chars: Chars, puj: phonology.Puj, forms: Forms):
        self.chars = chars
        self.puj = puj
        self.forms = forms
        self.missing: Counter[str] = Counter()
        self.evidence: dict[str, list[Evidence]] = defaultdict(list)
        self.unaligned: list[tuple[Example, str]] = []
        for example in _raw_examples(chars):
            self._collect(example)
        self.essay = self._essay()
        for word, weight in self.essay.items():
            for char in word:
                if not self.chars.ensure(char):
                    self.missing[char] += weight
        self.places: set[str] = set()
        for name, code in _place_names():
            reference = f'divisions:{code}'
            place = forms.normalize(forms.traditional(name, reference), reference)
            if all(self.chars.ensure(char) for char in place):
                self.places.add(place)
        self.usage = self._usage()
        self.decisions = self._decisions()

    def _essay(self) -> dict[str, int]:
        """八股文的詞形與詞頻。八股文夾有非標準字形的詞（如「巔峰」「粽子」），換成標準字形；它們的詞頻照抄自標準字形的同一詞，所以兩者取較大者，不相加。

        單字不換：一簡對多繁的單字（如「并」）無從按上下文定字，單字頻次只用來分攤讀音權重。
        """
        essay: dict[str, int] = {}
        for line in read('essay').splitlines():
            word, weight = line.split('\t')
            if len(word) > 1:
                word = self.forms.normalize(word, f'essay:{word}')
            essay[word] = max(essay.get(word, 0), int(weight))
        return essay

    def _collect(self, example: Example) -> None:
        forms = example.word.split('/')
        readings = _readings(example)
        if len(forms) == len(readings) > 1:
            pairs = list(zip(forms, readings))
        else:
            pairs = [(form, reading) for form in forms for reading in readings if len(form) == len(reading[0])]
        for form, (codes, separators) in pairs:
            if len(form) < 2 or not is_han(form):
                continue
            reference = f'{example.origin}:{example.line}'
            word = form if example.origin in TRADITIONAL else self.forms.traditional(form, reference)
            try:
                tlo = self._align(word, codes, example.origin, reference)
            except ValueError:
                tlo = None
            if tlo is None:
                self.unaligned.append((example, word))
            else:
                # 讀音按來源原字對齊（如「拚命」的「拚」piann3），詞形換成標準字形（「拼命」）。
                notation = sandhi.join(tlo, separators) if separators else None
                standard = self.forms.normalize(word, reference)
                self.evidence[standard].append(Evidence(standard, tlo, example.origin, example.line, notation))

    def _align(self, word: str, codes: list[str], origin: str, reference: str) -> tuple[str, ...] | None:
        if len(word) != len(codes):
            return None
        result = []
        for char, code in zip(word, codes):
            if origin == 'dieghv':
                variants = [phonology.from_dieghv(code)]
            elif origin == 'idioms':
                variants = [phonology.from_1960(code)]
            elif origin in FUCHENG:
                variants = [phonology.from_fucheng(code)]
            else:
                variants = self.puj.syllable(code)
            self.chars.ensure(char)
            options = self.chars.readings.get(char, [])
            if reading := next((r for v in variants if (r := self.chars.get(char, phonology.shantou(v))) is not None), None):
                result.append(reading.tlo)
            elif origin in FUCHENG:
                close = [r for r in options if phonology.similar(r.key, phonology.shantou(variants[0]))]
                if len(close) != 1:
                    return None
                result.append(close[0].tlo)
            elif origin in ('dieghv', 'idioms'):
                tlo, certain = phonology.guess_tlo(variants[0], self.chars.rhymes(char), self.chars.tlos(char))
                result.append(tlo)
                if not certain:
                    self.chars.uncertain.setdefault((char, tlo), (reference, code))
            else:
                result.append(variants[0])
        return tuple(result)

    def _usage(self) -> dict[str, Counter[str]]:
        """各字讀音在整詞證據中的使用量，以八股文詞頻加權，用來定多音字在詞中的預設讀音與單字排序。"""
        usage: dict[str, Counter[str]] = defaultdict(Counter)
        for word, items in self.evidence.items():
            for tlo in self.best(word):
                for char, syllable in zip(word, tlo):
                    usage[char][syllable] += self.essay.get(word, 0) + 10
        return usage

    def _decisions(self) -> dict[str, list[tuple[tuple[str, ...] | None, int | None, str | None]]]:
        """讀音含連字符時按《潮汕方言白話字辭典》寫法記下連讀分組，只用空格分隔時分組未定。"""
        decisions: dict[str, list[tuple[tuple[str, ...] | None, int | None, str | None]]] = defaultdict(list)
        for row in table(DATA / 'words.tsv'):
            text, weight = row['讀音'], int(row['權重']) if row['權重'] else None
            if text == '刪':
                decisions[row['詞']].append((None, weight, None))
            else:
                decisions[row['詞']].append((tuple(sandhi.split(text)[0]), weight, text if '-' in text else None))
        return decisions

    def notations(self, word: str, tlo: tuple[str, ...]) -> list[str]:
        """整詞證據中與這個讀音相同的連字符寫法，可有多種（如「人孬」`nang5--mo2`、`nang5-mo2`）。"""
        return list(dict.fromkeys(e.notation for e in self.evidence.get(word, ()) if e.tlo == tlo and e.notation))

    def best(self, word: str) -> list[tuple[str, ...]]:
        """取最高層級證據的讀音，按出現次數排序。"""
        items = self.evidence[word]
        tier = min(e.tier for e in items)
        counts = Counter(e.tlo for e in items if e.tier == tier)
        return [tlo for tlo, _ in counts.most_common()]

    def known(self, word: str) -> list[tuple[str, ...]]:
        """已定的整詞讀音：人工判斷優先，其次是整詞證據。拼合長詞時以此為片段。"""
        if word in self.decisions:
            return [tlo for tlo, _, _ in self.decisions[word] if tlo is not None]
        if word in self.evidence:
            return self.best(word)
        return []

    def default(self, char: str) -> str:
        if char in self.chars.defaults:
            return self.chars.defaults[char]
        options = self.chars.readings[char]
        counts = self.usage.get(char, Counter())
        return max(options, key=lambda r: (counts[r.tlo], self.chars.prior(r), r.category == LITERARY)).tlo

    def doubtful(self, char: str) -> bool:
        """多音字的預設讀音在整詞證據中佔不到九成，且未經人工指定時，拼合結果列入待判。"""
        if char in self.chars.defaults or len(self.chars.readings[char]) < 2:
            return False
        counts = self.usage.get(char, Counter())
        total = sum(counts.values())
        return total == 0 or counts[self.default(char)] / total < 0.9

    def compose(self, word: str) -> Entry:
        """按已定讀音的詞切分（偏好長的片段，以片段長度的平方計分），其餘逐字取預設讀音。

        切分以 jieba 切出的普通話詞界為準：片段只能落在一個詞之內，或剛好由完整的詞組成，否則「四個人」會切出「個人」（ko6 zin5），「報名人數」會切出「名人」。但 jieba 切出的單字詞，常是動詞、介詞或形容詞帶下一個詞（「上｜樓梯」「爲｜我們」「大｜路上」），這時跨入下一詞的已知片段（「上樓」「爲我」「大路」）正好說明這個字的讀法，所以切分後仍是單字的單字詞，取從它開始的最長已知片段中這個字的讀音。反方向（片段在單字詞結束）不取，以免「四個｜人」從「個人」取 zin5。

        詞尾預設在 jieba 詞的末尾也生效（「聽證會｜上」的「會」讀 hue6，「途中｜的」的「中」讀 tang1）。
        """
        bounds = self._word_bounds(word)
        best: list[tuple[float, list[str]]] = [(0.0, [])]
        for end in range(1, len(word) + 1):
            candidates = [(best[end - 1][0] - 0.1, best[end - 1][1] + [word[end - 1]])]
            for start in range(end - 1):
                piece = word[start:end]
                aligned = start in bounds and end in bounds or not any(start < b < end for b in bounds)
                if piece != word and aligned and self.known(piece):
                    candidates.append((best[start][0] + len(piece) ** 2 - 0.1, best[start][1] + [piece]))
            best.append(max(candidates, key=lambda c: c[0]))
        tlo: list[str] = []
        doubtful = []
        pieces = best[-1][1]
        position = 0
        for index, piece in enumerate(pieces):
            if len(piece) > 1:
                tlo.extend(self.known(piece)[0])
                position += len(piece)
                continue
            if lead := self._lead(word, position, bounds):
                tlo.append(lead)
            elif piece in self.chars.final_defaults and (index == len(pieces) - 1 or position + 1 in bounds and position not in bounds):
                tlo.append(self.chars.final_defaults[piece])
            else:
                tlo.append(self.default(piece))
                if self.doubtful(piece):
                    doubtful.append(piece)
            position += 1
        return Entry(word, tuple(tlo), self._weight(word, 0), '拼合：' + '｜'.join(pieces), doubtful)

    def _lead(self, word: str, position: int, bounds: set[int]) -> str | None:
        """單字詞跨入下一詞的最長已知片段中，該字的讀音；不是單字詞或沒有這種片段時為 None。"""
        if position not in bounds or position + 1 not in bounds:
            return None
        for end in range(len(word) - (position == 0), position + 1, -1):
            if known := self.known(word[position:end]):
                return known[0][0]
        return None

    def _word_bounds(self, word: str) -> set[int]:
        """jieba（關閉 HMM 新詞識別，結果只取決於其詞表）對簡體詞形切出的詞界位置。"""
        simplified = self.forms.t2s.convert(word)
        bounds, position = {0}, 0
        for token in jieba.cut(simplified, HMM=False):
            position += len(token)
            bounds.add(position)
        return bounds

    def entries(self) -> list[Entry]:
        result = []
        words = set(self.evidence) | self.places | {w for w in self.decisions if len(w) > 1}
        words |= {w for w, weight in self.essay.items() if len(w) > 1 and weight >= ESSAY_MIN_WEIGHT and all(ch in self.chars.readings for ch in w)}
        for word in sorted(words):
            if word in self.decisions:
                readings = [(tlo, weight, notation) for tlo, weight, notation in self.decisions[word] if tlo is not None]
                # 八股文沒有的詞，有整詞證據時按證據層級給權重，沒有證據的人工判斷按第 0 層（方言詞）給。
                tier = min((e.tier for e in self.evidence.get(word, ())), default=0)
                for rank, (tlo, weight, notation) in enumerate(readings):
                    notations = [notation] if notation else self.notations(word, tlo)
                    result.append(Entry(word, tlo, self._weight(word, tier) // (rank + 1) if weight is None else weight, '人工判斷', notations=notations))
                continue
            if word in self.evidence:
                tier = min(e.tier for e in self.evidence[word])
                origins = sorted({f'{e.origin}:{e.line}' for e in self.evidence[word] if e.tier == tier})
                for rank, tlo in enumerate(self.best(word)):
                    result.append(Entry(word, tlo, self._weight(word, tier) // (rank + 1), '整詞：' + ' '.join(origins), notations=self.notations(word, tlo)))
                continue
            result.append(self.compose(word))
        return result

    def _weight(self, word: str, tier: int) -> int:
        if word in self.places:
            return max(self.essay.get(word, 0), PLACE_WEIGHT)
        return self.essay.get(word) or DIALECT_WEIGHTS[tier]

    def char_weights(self, char: str) -> list[tuple[str, int]]:
        """單字各讀的權重：八股文單字頻次按讀音分攤，一半看整詞證據中的使用量，一半看字典的常用度標記。

        八股文是普通話書面語，潮汕口語常用字（如「汝」「伊」）的頻次偏低，由 data/words.tsv 的單字行直接指定權重。
        """
        options = self.chars.readings[char]
        counts = self.usage.get(char, Counter())
        total = sum(counts.values())
        priors = {r.tlo: self.chars.prior(r) for r in options}
        prior_total = sum(priors.values())
        frequency = self.essay.get(char, 1)
        fixed = {tlo[0]: weight for tlo, weight, _ in self.decisions.get(char, []) if tlo is not None and weight is not None}
        result = []
        for reading in options:
            share = priors[reading.tlo] / prior_total
            if total:
                share = (share + counts[reading.tlo] / total) / 2
            result.append((reading.tlo, fixed.get(reading.tlo, max(1, round(frequency * share)))))
        return result

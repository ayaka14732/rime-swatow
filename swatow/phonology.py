"""潮羅音節的拆分、各來源拼法的換算，以及按汕頭市區實際讀音比對用的鍵。

音節一律寫成「聲母＋韻母＋調號」，調號 1–8 不省略。潮羅按韻部區分 -n/-ng、-t/-k 與 -m（如「觀」kuan、「光」kuang、「凡」huam），汕頭市區口語已合流，所以比對時先換成 `shantou()` 的鍵。
"""

import re

INITIALS = ('tsh', 'ts', 'ph', 'th', 'kh', 'ng', 'p', 'b', 'm', 't', 'n', 'l', 'k', 'g', 'h', 's', 'z', 'j', '')
NASAL_INITIALS = ('m', 'n', 'ng')
SYLLABIC = ('m', 'ng', 'mh', 'ngh')

def split(syllable: str) -> tuple[str, str, str]:
    body, tone = syllable[:-1], syllable[-1]
    for initial in INITIALS:
        if body.startswith(initial):
            final = body[len(initial):]
            if re.match(r'[aeiou]', final) or final in SYLLABIC:
                return initial, final, tone
    raise ValueError(syllable)

def shantou(syllable: str) -> str:
    """換成汕頭市區讀音的比對鍵：韻尾按市區合流，鼻聲母後的鼻化不另計。"""
    initial, final, tone = split(syllable)
    final = re.sub(r'^uam$', 'uang', final)
    final = re.sub(r'^uap$', 'uak', final)
    final = re.sub(r'urn$', 'urng', final)
    final = re.sub(r'urt$', 'urk', final)
    final = re.sub(r'([aeiou])n$', r'\1ng', final)
    final = re.sub(r'([aeiou])t$', r'\1k', final)
    if final == 'ng' and initial not in ('', 'h'):
        final = 'urng'
    if initial in NASAL_INITIALS:
        final = final.replace('hnn', 'h').removesuffix('nn')
    return initial + final + tone

# dieghv 與 1960 年《潮州話拼音方案》共用的聲母寫法。
DIEGHV_INITIALS = {
    'b': 'p',
    'p': 'ph',
    'bh': 'b',
    'm': 'm',
    'd': 't',
    't': 'th',
    'n': 'n',
    'l': 'l',
    'g': 'k',
    'k': 'kh',
    'gh': 'g',
    'ng': 'ng',
    'h': 'h',
    'z': 'ts',
    'c': 'tsh',
    'r': 'z',
    's': 's',
    '': '',
}

def _split_dieghv(code: str) -> tuple[str, str, str]:
    m = re.fullmatch(r'(bh|gh|ng|[bpmdtnlgkhzcrs])?([a-zê]*)([1-8])', code)
    if m is None:
        # 熟語整理本與府城詞表中有 OCR 殘字與缺調的音節。
        raise ValueError(code)
    initial, final, tone = m.group(1) or '', m.group(2), m.group(3)
    if final == '' or final == 'h':
        initial, final = '', initial + final
    return DIEGHV_INITIALS[initial], final, tone

def _nasal(final: str) -> str:
    """dieghv 與 1960 方案以韻尾 n 標鼻化，nh 為鼻化喉塞；換成潮羅的 nn、hnn。"""
    if final.endswith('nh'):
        return final[:-2] + 'hnn'
    if re.search(r'[aeiou]n$', final):
        return final + 'n'
    return final

def from_dieghv(code: str) -> str:
    initial, final, tone = _split_dieghv(code)
    final = _nasal(final.replace('v', 'ur'))
    return initial + final + tone

def from_1960(code: str) -> str:
    # 府城的 iê、iou、iêng、uêng 等韻先換成汕頭的對應韻，其餘差異由逐字比對時的 similar() 容許。
    initial, final, tone = _split_dieghv(code)
    for old, new in (('iêng', 'iang'), ('uêng', 'uang'), ('iêg', 'iak'), ('uêg', 'uak'), ('iou', 'iau'), ('iê', 'io')):
        final = final.replace(old, new)
    final = final.replace('ê', 'E').replace('e', 'ur').replace('E', 'e').replace('ao', 'au')
    final = re.sub(r'b$', 'p', final)
    final = re.sub(r'(?<!n)g$', 'k', final)
    final = _nasal(final)
    return initial + final + tone

def _load_rules(text: str) -> dict[str, list[tuple[str, str, str]]]:
    rules: dict[str, list[tuple[str, str, str]]] = {}
    name = ''
    for line in text.splitlines():
        if m := re.fullmatch(r'([A-Za-z0-9_]+):\s*', line):
            name = m.group(1)
            rules[name] = []
        elif m := re.fullmatch(r'\s+- (initial\+final|final)/(.*)/(.*)/\s*', line):
            rules[name].append((m.group(1), m.group(2), re.sub(r'\$(\d)', r'\\\1', m.group(3))))
    return rules

# pujbase 的汕頭市區口音規則（accents.yml 的 ShanTou_ShiQu），去掉三條韻尾合流規則。
# 合流後的讀音由 shantou() 得出，潮羅寫法保留韻部。
TLO_RULES = (
    'OR_As_O',
    'ORH_As_OH',
    'EU_As_IU',
    'UOINN_As_UINN',
    'HN_As_HURN',
    'IURN_As_IN',
    'IURM_As_IAM',
    'UENG_As_ENG_UANG',
    'UONG_As_ONG',
    'IUONG_As_IONG',
    'L_As_N_For_NN_NG',
    'MU_As_BU_ForNasalEnding',
    'NG_As_UNG',
    'IONG_As_ONG',
    'JIONG_As_JONG',
    'NGU_As_U',
)

class Puj:
    """pujbase 以人工設計的「老潮音」記音，套用汕頭市區的口音規則後即為潮羅寫法。"""

    def __init__(self, rules_text: str):
        rules = _load_rules(rules_text)
        self.steps = [step for name in TLO_RULES for step in rules[name]]

    def tlo(self, initial: str, final: str, tone: str) -> list[str]:
        """韻母帶 `nn'` 的字可鼻化可不鼻化（見 pujbase README「韻母後綴」），兩讀都給，鼻化的在前。"""
        for kind, pattern, replacement in self.steps:
            if kind == 'final':
                final = re.sub(pattern, replacement, final)
                continue
            whole = re.sub(pattern, replacement, initial + final)
            if whole != initial + final:
                initial, final, _ = split(whole + tone)
        initial = 'z' if initial == 'j' else initial
        final = final.replace('nnh', 'hnn')
        if "'" not in final:
            return [initial + final + tone]
        nasal = final.replace("'", '')
        return [initial + nasal + tone, initial + nasal.replace('nn', '') + tone]

    def syllable(self, code: str) -> list[str]:
        return self.tlo(*split(code))

MERGED_FINALS = {'ang': 'an', 'ak': 'at', 'iang': 'ian', 'iak': 'iat', 'uang': 'uan', 'uak': 'uat'}

def coda(syllable: str) -> str:
    """潮羅音節的韻尾類別：-m/-p 為 m，-n/-t 為 n，-ng/-k 為 ng，其餘為空。"""
    final = split(syllable)[1]
    if re.search(r'[aeiou][mp]$', final):
        return 'm'
    if re.search(r'[aeiou]n$|urn$|t$', final):
        return 'n'
    if re.search(r'[aeiou]ng$|k$', final):
        return 'ng'
    return ''

def jyutping_coda(code: str) -> str:
    """粵拼保留中古 -m/-n/-ng/-p/-t/-k 韻尾，用來推定潮羅的韻部。"""
    m = re.search(r'[aeiouy](m|n|ng|p|t|k)\d$', code)
    return {'m': 'm', 'p': 'm', 'n': 'n', 't': 'n', 'ng': 'ng', 'k': 'ng'}[m.group(1)] if m else ''

def guess_tlo(phonetic: str, codas: set[str]) -> tuple[str, bool]:
    """把只知汕頭讀音的音節寫成潮羅，第二項表示韻部是否確定。

    -ing/-ik 一律是潮羅 in/it。-ang、-ak 一類按 codas（同字其他讀音或粵拼的韻尾類別）推定，只有 -n/-t（或 -m/-p）一類時取該類；推不出時暫取 -ng/-k，須在 data/chars.tsv 判斷。
    """
    initial, final, tone = split(phonetic)
    final = {'ing': 'in', 'ik': 'it', 'uk': 'ut', 'urk': 'urt'}.get(final, final)
    if final == 'ung' and initial not in ('p', 'ph', 'm', 'b'):
        final = 'un'
    if final == 'urng':
        final = 'urn' if initial in ('', 'h', 'k', 'kh', 'g', 'ng') else 'ng'
    if final not in MERGED_FINALS:
        return initial + final + tone, True
    codas = codas - {''}
    if codas == {'n'}:
        final = MERGED_FINALS[final]
    elif codas == {'m'} and final in ('uang', 'uak'):
        final = {'uang': 'uam', 'uak': 'uap'}[final]
    return initial + final + tone, len(codas) == 1

def similar(a: str, b: str) -> bool:
    """府城音換算後與汕頭讀音仍可能差一兩個韻母字母（如 ie/io 以外的零星對應），聲母、聲調相同即視為同一讀音。"""
    ai, af, at = split(a)
    bi, bf, bt = split(b)
    return ai == bi and at == bt and _distance(af, bf) <= 2

def _distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]

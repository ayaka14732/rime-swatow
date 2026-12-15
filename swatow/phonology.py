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

# 府城韻母中能定潮羅韻部的：an/ang 雖合流，-ian、-uan 類讀 iêng、uêng（入聲 iêg、uêg），與 -iang、-uang 類的 iang、uang 仍分；
# 「飯」「門」一類府城仍讀 png、mng，所以府城的 ung、ug 只能是潮羅 un、ut（汕頭唇音聲母後 -ung 的歧義在府城不存在）。
FUCHENG_FINALS = {'iêng': 'ian', 'uêng': 'uan', 'iêg': 'iat', 'uêg': 'uat', 'ung': 'un', 'ug': 'ut'}

def from_fucheng(code: str) -> str:
    """teochew-g2p 的府城音換成潮羅：FUCHENG_FINALS 的韻母直接寫成潮羅韻部，其餘同 from_1960()。"""
    initial, final, tone = _split_dieghv(code)
    if final in FUCHENG_FINALS:
        return initial + FUCHENG_FINALS[final] + tone
    return from_1960(code)

def from_1960(code: str) -> str:
    """1960 年《潮州話拼音方案》的音節換成潮羅：iê、iou 換成汕頭的 io、iau，其餘差異由逐字比對時的 similar() 容許。"""
    initial, final, tone = _split_dieghv(code)
    for old, new in (('iou', 'iau'), ('iê', 'io')):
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
LABIALS = ('p', 'ph', 'b', 'm')

def rhyme_group(code: str) -> str:
    """粵拼音節所屬的韻攝組，用來推定潮羅韻部；推不出時為空。

    韻尾本身不足以定潮羅韻部（見 docs/design.md「推定潮羅韻部」），所以看整個韻母：-ong、-oeng、-ung 及其入聲為「宕江通」；-ang、-aang、-eng、-ing 及其入聲為「曾梗」；-m/-p 為「咸深」；-n/-t 為「臻山」，其中 -an/-at 多屬臻攝開口，另記為「臻開」；唇音聲母的 -aan/-aat/-an/-at 可能是中古 -m 韻異化而來（「凡」faan4、「法」faat3），另記為「唇化」。
    """
    m = re.fullmatch(r'(gw|kw|ng|[bpmfdtnlgkhwzcsj]?)([a-z]+?)(\d)', code)
    if m is None:
        return ''
    initial, final = m.group(1), m.group(2)
    if re.fullmatch(r'(o|oe|u)(ng|k)', final):
        return '宕江通'
    if re.fullmatch(r'(aa?|e|i)(ng|k)', final):
        return '曾梗'
    if re.search(r'[mp]$', final):
        return '咸深'
    if re.search(r'[nt]$', final):
        if initial in ('b', 'p', 'm', 'f') and final in ('aan', 'aat', 'an', 'at'):
            return '唇化'
        return '臻開' if final in ('an', 'at') else '臻山'
    return ''

def guess_tlo(phonetic: str, groups: set[str], others: list[str]) -> tuple[str, bool]:
    """把只知汕頭讀音的音節寫成潮羅，第二項表示韻部是否確定；不確定的須在 data/chars.tsv 判斷。groups 是該字各粵拼讀音的韻攝組，others 是該字已有讀音的潮羅寫法。

    依據與準確率見 docs/design.md「推定潮羅韻部」：
    - 同字已有汕頭韻母相同的讀音（只差聲母或聲調，如「凡」huam5 之於 huam6）時，照抄其韻部。唇音聲母的 -ung 例外，見下。
    - -ing/-ik、-uk、-urk 一律是 in/it、ut、urt（潮羅沒有 ing、uk 等韻母）。
    - -ung 是 un；唇音聲母後也可能是潮羅 B62 飯部的 ung（「飯」pung7、「門」mung5），不確定。
    - -urng：零聲母與 h 聲母一律是 urn，k 組以外的聲母一律是聲母加 ng（「村」tshng1）；k 組聲母按韻攝，臻開、唇化（「根」gan1）是 urn，宕江通、其餘臻山（「岡」gong1、「管」gun2）是 ng。
    - -ang 一類：宕江通是 -ng，臻山是 -n。唇音聲母的 -uang/-uak 可能是 B31 凡部的 -m（「凡」「法」），不確定。曾梗攝的 -uang/-uak 是 -ng；-ang、-iang 一類文白不一，不確定：唇音聲母暫取 -ng（「北」pak4、「崩」pang1），其餘暫取 B43 等部的 -n（「等」tan2、「力」lat8）。
    """
    initial, final, tone = split(phonetic)
    if not (final == 'ung' and initial in LABIALS):
        same = {initial + split(other)[1] + tone for other in others if split(shantou(other))[1] == final}
        same = {tlo for tlo in same if shantou(tlo) == phonetic}
        if len(same) == 1:
            return same.pop(), True
    if final in ('ing', 'ik', 'uk', 'urk'):
        return initial + {'ing': 'in', 'ik': 'it', 'uk': 'ut', 'urk': 'urt'}[final] + tone, True
    if final == 'ung':
        return initial + 'un' + tone, initial not in LABIALS
    if final == 'urng':
        # shantou() 不把 hng、ng 換成 urng，所以零聲母與 h 聲母的 -urng 只能來自 urn；潮羅 urn 只見於這兩者與 k 組聲母之後。
        if initial in ('', 'h'):
            return initial + 'urn' + tone, True
        if initial not in ('k', 'kh', 'g', 'ng'):
            return initial + 'ng' + tone, True
        if groups and groups <= {'臻開', '唇化'}:
            return initial + 'urn' + tone, True
        if groups and groups <= {'宕江通', '臻山'}:
            return initial + 'ng' + tone, True
        return initial + 'urn' + tone, False
    if final not in MERGED_FINALS:
        return phonetic, True
    coronal = initial + MERGED_FINALS[final] + tone
    if groups and groups <= {'臻山', '臻開'}:
        return coronal, True
    if groups and groups <= {'臻山', '臻開', '唇化'}:
        return coronal, final not in ('uang', 'uak')
    if '宕江通' in groups and groups <= {'宕江通', '曾梗'}:
        return phonetic, True
    if groups == {'曾梗'} and final in ('uang', 'uak'):
        return phonetic, True
    if groups == {'咸深'} and final in ('uang', 'uak'):
        return initial + {'uang': 'uam', 'uak': 'uap'}[final] + tone, False
    return (coronal if '曾梗' in groups and initial not in LABIALS else phonetic), False

def similar(a: str, b: str) -> bool:
    """府城音換算後與汕頭讀音仍可能差一兩個韻母字母，聲母、聲調相同即視為同一讀音。

    差異不限元音：鼻化在兩地也不一致（「幽」汕頭 iunn1、府城 iu1）。限定韻尾相同會丟掉這類正確的對應，而詞中讀音與字表讀音韻尾相同的錯配（「磚」府城口語 tsng1 配到汕頭文讀 tsuang1）照樣攔不住，所以不加限制；只在該字恰有一個相近讀音時採用。
    """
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

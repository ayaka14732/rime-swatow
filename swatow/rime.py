"""寫出 Rime 方案與詞典。詞典碼保存完整潮羅本調；按鍵與候選提示按汕頭市區實際讀音，由拼寫運算與提示格式換算。"""

from pathlib import Path

from swatow.words import Entry

VERSION = '1.0.0'

DICT_HEADER = f'''# Rime dictionary
# encoding: utf-8
#
# 汕頭話潮羅輸入法詞典，由 rime-swatow 建置生成，請勿直接修改。
# 讀音為汕頭市區音，以《潮州話羅馬字注音方案》第二版拼寫，逐音節標本調。
# 本詞典以 GPL-3.0 授權（見 LICENSE-GPL-3.0），來源見 NOTICE.md。
---
name: swatow
version: "{VERSION}"
sort: by_weight
use_preset_vocabulary: false
...
'''

# 潮羅按韻部拼寫，汕頭市區讀音已合流。詞典保存潮羅寫法，按鍵和候選提示都換成實際讀音：
# 拼寫運算用 xform 替換（不保留潮羅寫法），提示由 comment_format 套用同一組規則。
# 規則以前後的非字母、調號定音節邊界，所以既適用於單個音節的拼寫，也適用於以空格分隔的整詞提示。
MERGE = (
    r'xform/uam(?=[1-8])/uang/',
    r'xform/uap(?=[1-8])/uak/',
    r'xform/urn(?=[1-8])/urng/',
    r'xform/urt(?=[1-8])/urk/',
    r'xform/([aeiou])n(?=[1-8])/$1ng/',
    r'xform/([aeiou])t(?=[1-8])/$1k/',
    r'xform/(?<![a-z])(p|ph|b|m|t|th|n|l|k|kh|g|ng|ts|tsh|s|z)ng(?=[1-8])/$1urng/',
)

# 鼻聲母後的鼻化由聲母帶出，nn 寫不寫是同一個音，兩種按法都收。
NASAL = (
    r'derive/^(m|n|ng)([aeiou]+)nn([1-8])$/$1$2$3/',
    r'derive/^(m|n|ng)([aeiou]+)hnn([1-8])$/$1$2h$3/',
    r'derive/^(m|n|ng)([aeiou]+)([1-8])$/$1$2nn$3/',
    r'derive/^(m|n|ng)([aeiou]+)h([1-8])$/$1$2hnn$3/',
)

# 聲調鍵：數字留給選字，用潮羅不用的字母。v、x、q 分別為平、上、去，單按為陰調、雙按為陽調；
# 入聲音節必以 p、t、k、h 收尾，只有 4、8 兩調，與平聲共用 v、vv 不會混淆（潮羅數字寫法同樣省略 1、4 調）。
TONES = (
    r'xform/[14]$/v/',
    r'xform/[58]$/vv/',
    r'xform/2$/x/',
    r'xform/6$/xx/',
    r'xform/3$/q/',
    r'xform/7$/qq/',
)

# 預編輯區把聲調鍵還原成調號。
TONE_PREEDIT = (
    r'xform/(hnn|[ptkh])vv/${1}8/',
    r'xform/(hnn|[ptkh])v/${1}4/',
    r'xform/vv/5/',
    r'xform/v/1/',
    r'xform/xx/6/',
    r'xform/x/2/',
    r'xform/qq/7/',
    r'xform/q/3/',
)

ABBREVIATIONS = (
    r'abbrev/^([a-z]).+$/$1/',
    r'abbrev/^(tsh|ts|ph|th|kh|ng)[aeiou].*$/$1/',
)

# 候選提示按潮羅數字寫法：省略第 1、4 調的調號，詞內以連字符相連。
HINT_FORMAT = (
    r'xform/([a-z])[14](?= |$)/$1/',
    r'xform/ /-/',
)

def rules(*groups: tuple[str, ...]) -> str:
    return '\n'.join(f'    - {rule}' for group in groups for rule in group)

SCHEMA = f'''# Rime schema
# encoding: utf-8
#
# 汕頭話潮羅輸入法，由 rime-swatow 建置生成，請勿直接修改。以 MIT 授權（見 LICENSE）。

schema:
  schema_id: swatow
  name: 汕頭話
  version: "{VERSION}"
  description: |
    汕頭市區音，以潮州話羅馬字注音方案第二版的字母按實際讀音輸入。
    聲調可打可不打：v 平、x 上、q 去，單按陰調、雙按陽調，入聲用 v、vv。
    ` 普通話拼音反查，r 粵語兩分反查，/ 輸入符號。
  dependencies:
    - luna_pinyin
    - loengfan

switches:
  - name: ascii_mode
    reset: 0
    states: [ 中文, 西文 ]
  - name: full_shape
    states: [ 半角, 全角 ]
  - name: simplification
    states: [ 漢字, 汉字 ]
  - name: ascii_punct
    states: [ 。，, ．， ]

engine:
  processors:
    - ascii_composer
    - recognizer
    - key_binder
    - speller
    - punctuator
    - selector
    - navigator
    - express_editor
  segmentors:
    - ascii_segmentor
    - matcher
    - affix_segmentor@luna_pinyin
    - affix_segmentor@loengfan
    - abc_segmentor
    - punct_segmentor
    - fallback_segmentor
  translators:
    - punct_translator
    - script_translator
    - script_translator@luna_pinyin
    - script_translator@loengfan
  filters:
    - simplifier
    - uniquifier
    - reverse_lookup_filter@swatow_reverse_lookup

speller:
  alphabet: zyxwvutsrqponmlkjihgfedcba
  delimiter: " '"
  algebra:
{{spelling}}

translator:
  dictionary: swatow
  spelling_hints: 5
  preedit_format:
{{preedit}}
  comment_format:
{{hint}}

luna_pinyin:
  tag: luna_pinyin
  dictionary: luna_pinyin
  prefix: "`"
  suffix: ";"
  tips: 〔普通話〕
  preedit_format:
    - xform/([nl])v/$1ü/
    - xform/([nl])ue/$1üe/
    - xform/([jqxy])v/$1u/

loengfan:
  tag: loengfan
  dictionary: loengfan
  prefix: "r"
  suffix: ";"
  tips: 〔粵語兩分〕

swatow_reverse_lookup:
  tags: [ luna_pinyin, loengfan ]
  dictionary: swatow
  overwrite_comment: true
  comment_format:
{{reverse}}

punctuator:
  import_preset: symbols

key_binder:
  import_preset: default

recognizer:
  import_preset: default
  patterns:
    punct: "^/([0-9]0?|[a-z]+)$"
    luna_pinyin: "^`[a-z']*;?$"
    loengfan: "^r[a-z']*;?$"
'''

def write(root: Path, chars: list[tuple[str, str, int]], entries: list[Entry]) -> None:
    lines = [f'{char}\t{tlo}\t{weight}' for char, tlo, weight in chars]
    lines += [f"{e.word}\t{' '.join(e.tlo)}\t{e.weight}" for e in entries]
    (root / 'swatow.dict.yaml').write_text(DICT_HEADER + '\n'.join(lines) + '\n', encoding='utf-8')
    schema = SCHEMA.format(
        spelling=rules(MERGE, NASAL, (r'derive/[1-8]$//',), ABBREVIATIONS, TONES),
        preedit=rules(TONE_PREEDIT),
        hint=rules(MERGE, HINT_FORMAT),
        # 反查時一字多讀、一詞多音節都以空格分隔，不轉成連字符。
        reverse=rules(MERGE, HINT_FORMAT[:1]),
    )
    (root / 'swatow.schema.yaml').write_text(schema, encoding='utf-8')

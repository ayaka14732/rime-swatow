"""用 librime 部署根目錄的方案，回放 data/typing.tsv 的按鍵，報告目標字詞的候選位置；「提示」欄非空時同時核對候選提示。

librime 的位置由環境變數 RIME_PREFIX 指定（含 include/rime_api.h 與 lib/librime.so），預設為 /usr。
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from swatow.sources import CACHE, DATA, ROOT, fetch, table

SHARED_DATA = (
    ('prelude_default', 'default.yaml'),
    ('prelude_key_bindings', 'key_bindings.yaml'),
    ('prelude_punctuation', 'punctuation.yaml'),
    ('prelude_symbols', 'symbols.yaml'),
    ('luna_schema', 'luna_pinyin.schema.yaml'),
    ('luna_dict', 'luna_pinyin.dict.yaml'),
    ('luna_pinyin_yaml', 'pinyin.yaml'),
    ('loengfan_schema', 'loengfan.schema.yaml'),
    ('loengfan_dict', 'loengfan.dict.yaml'),
    ('essay', 'essay.txt'),
)

def run() -> None:
    prefix = Path(os.environ.get('RIME_PREFIX', '/usr'))
    # 測試目錄的共享資料取自來源快取，未建置過也能直接跑。
    fetch()
    cases = table(DATA / 'typing.tsv')
    with tempfile.TemporaryDirectory() as work:
        work_dir = Path(work)
        shared, user = work_dir / 'shared', work_dir / 'user'
        shared.mkdir()
        user.mkdir()
        # 共享目錄放 rime-prelude、反查用的朙月拼音與粵語兩分、八股文及 OpenCC 資料，用戶目錄放本方案。
        for source_id, name in SHARED_DATA:
            shutil.copy(CACHE / source_id, shared / name)
        shutil.copytree(prefix / 'share' / 'opencc', shared / 'opencc')
        (user / 'default.custom.yaml').write_text('patch:\n  schema_list:\n    - schema: swatow\n', encoding='utf-8')
        for path in ROOT.glob('swatow*.yaml'):
            shutil.copy(path, user)
        binary = work_dir / 'check'
        subprocess.run(['cc', '-O2', '-o', binary, Path(__file__).with_suffix('.c'), f'-I{prefix}/include', f'-L{prefix}/lib', '-lrime', f'-Wl,-rpath,{prefix}/lib'], check=True)
        args = [str(binary), str(shared), str(user)]
        for case in cases:
            args += [case['方案'], case['按鍵']]
        # librime 依賴的其他函式庫與它放在同一目錄。
        env = dict(os.environ, LD_LIBRARY_PATH=f'{prefix}/lib')
        # librime 的錯誤日誌直接寫到 stderr，部署失敗時可見。
        output = subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True, env=env).stdout.splitlines()
    first = 0
    for case, line in zip(cases, output):
        candidates = [item.split('\x1f') for item in line.split('\t')] if line else []
        texts = [text for text, _ in candidates]
        rank = texts.index(case['期望']) + 1 if case['期望'] in texts else None
        hint = candidates[rank - 1][1] if rank else ''
        passed = rank == 1 and case['提示'] in ('', hint)
        first += passed
        if not passed:
            print(f"{case['方案']}\t{case['按鍵']}\t期望 {case['期望']} {case['提示']}\t位置 {rank or '十名外'} {hint}\t前五：{' '.join(texts[:5])}")
    print(f'通過 {first}／{len(cases)}（首選為期望字詞，且提示相符）')

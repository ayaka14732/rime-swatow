"""按 data/sources.tsv 下載並核對固定版本的上游檔案。"""

import csv
import hashlib
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
BUILD = ROOT / 'build'
CACHE = BUILD / 'sources'

def table(path: Path) -> list[dict[str, str]]:
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))

def fetch() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for source in table(DATA / 'sources.tsv'):
        path = CACHE / source['id']
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']:
            continue
        # 路徑可含中文（如熟語辭典的「熟语合并版.txt」），須先百分號編碼。
        url = f"https://raw.githubusercontent.com/{source['repo']}/{source['commit']}/{urllib.parse.quote(source['path'])}"
        data = urllib.request.urlopen(url, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != source['sha256']:
            raise RuntimeError(f'{url} 的 SHA-256 與 data/sources.tsv 不符')
        path.write_bytes(data)

def read(source_id: str) -> str:
    return (CACHE / source_id).read_text(encoding='utf-8')

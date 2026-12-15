# 維護 rime-swatow

給維護本倉庫的 AI agent 與人看的規則。原理見 [docs/design.md](docs/design.md)。

## 目標與範圍

做一套能日常輸入汕頭市區話的 Rime 方案：讀音以汕頭市區音為準，拼寫用潮羅第二版，輸出 OpenCC 標準繁體字。其他口音（府城、澄海、潮陽等）的材料只用來選取汕頭字音，不直接當作汕頭讀音。

## 倉庫結構

| 路徑 | 內容 | 是否入庫 |
|---|---|---|
| `swatow.schema.yaml`、`swatow.dict.yaml` | 建置生成的 Rime 方案與詞典 | 入庫（使用者直接複製這兩個檔） |
| `swatow/` | 建置程式 | 入庫 |
| `data/sources.tsv` | 上游來源的倉庫、提交、路徑與 SHA-256 | 入庫 |
| `data/chars.tsv`、`data/words.tsv`、`data/s2t.tsv` | 人工判斷 | 入庫 |
| `data/typing.tsv` | librime 試打用例；方案欄可寫 `swatow+選項` 先開啟選項（如 `swatow+simplification`），「提示」欄非空時同時核對候選提示 | 入庫 |
| `build/` | 來源快取、待判報表、查詢索引 | 不入庫 |

生成的 YAML 不手改；要改讀音或字形，改 `data/` 再重新建置，把兩個 YAML 與 `data/` 的改動放在同一個提交。

## 建置與驗證

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m swatow build
RIME_PREFIX=/path/to/librime/usr .venv/bin/python -m swatow check
```

用 pip 與 venv，不用 uv。`build` 最後一行列出各類待判數目；`check` 列出首選未命中的用例與首選命中率。本機的 librime 1.18.0 在 `~/.cache/rime-swatow/librime/usr`。

## 人工判斷

凡是要靠語言知識決定的事（多音字選讀、韻部、簡轉繁、口語權重），判斷一次，記進 `data/` 的 TSV，以後建置直接沿用，不再重判。每行都要有「說明」欄交代依據，用港式書面語。三個表的格式：

- `data/chars.tsv`（`字	讀音	處理	說明`）
  - `增`：加入或改寫一個字音。與現有讀音的汕頭實際讀音相同時，改寫其潮羅寫法（用於定韻部）；不同時新增。
  - `刪`：刪去一個字音。
  - `預設`：該字在沒有整詞證據的詞中取的讀音。
- `data/words.tsv`（`詞	讀音	權重	說明`）：讀音為空格分隔的完整潮羅本調。
  - 多字詞：列出的讀音取代該詞一切自動讀音；同一詞可有多行，表示多種讀音。讀音可用《潮汕方言白話字辭典》的連字符寫法記連讀分組（如 `nang5--mo2`、`ham5-tsin5 -peng6`，見 docs/design.md），只用空格分隔表示分組未定。讀音寫 `刪` 表示不收該詞。權重留空時沿用八股文詞頻（無則按證據層級給值）。
  - 單字：只改該讀音的權重，用於普通話詞頻低估的潮汕口語常用字（如「汝」「伊」）。加字音用 `data/chars.tsv`。
- `data/s2t.tsv`（`簡體	繁體	說明`）：簡體來源中含一簡對多繁字（依 OpenCC `STCharacters.txt`）的詞形，逐條校對後的 OpenCC 標準繁體。OpenCC 原樣正確時說明留空。

`build/` 下的待判報表：

| 報表 | 內容 | 怎樣處理 |
|---|---|---|
| `review.tsv` | 按字拼合、含未定多音字的詞，按詞頻排序 | 錯的在 `words.tsv` 列正確讀音；同一字反覆出錯時在 `chars.tsv` 改 `預設` |
| `s2t.tsv` | 未校對的簡轉繁 | 校對後併入 `data/s2t.tsv` |
| `uncertain.tsv` | 推不出潮羅韻部的 dieghv 字音 | 在 `chars.tsv` 以 `增` 寫定 |
| `unaligned.tsv` | 對不上汕頭字表的整詞證據 | 有價值的詞在 `words.tsv` 補 |
| `missing.tsv` | 八股文中字表沒有的字 | 需要時在 `chars.tsv` 以 `增` 補字音 |
| `index.tsv` | 詞典全部條目及其依據 | `lookup` 命令讀這個檔 |

判斷時：只用該字的已知汕頭讀音，確信需要表外讀音時在說明中交代來源；拿不準就保留現狀並註明存疑，不臆造。大批判斷可分批交給子代理並行，工作檔放 `~/notepad/` 下的子目錄，合併前檢查格式與字數。

## 慣例

- 文檔一律用繁體中文港式書面語（不是粵語口語），原文、書名、記音、程式識別碼照錄。Markdown 段內不折行。
- 詞典字形一律用 OpenCC 標準（如「爲」「裏」「着」「峯」「牀」「麪」），不用台灣或香港標準；八股文本身是 OpenCC 標準，不再轉換。判定方法見 `swatow/forms.py`。
- 詞典碼一律寫完整潮羅本調（如 `ka1 ki7 nang5`），韻尾按潮羅韻部。按鍵與候選提示一律按汕頭實際讀音：韻尾合流用 `xform`（不保留潮羅韻部的拼法），提示由 `comment_format` 套用同一組規則；只有鼻聲母後的 `nn` 寫不寫屬同一讀音，用 `derive` 兩種都收。
- 來源版本固定在 `data/sources.tsv`；升級來源時改提交與 SHA-256，重新建置，檢查待判報表的變化。
- 不加相容舊格式的分支或開關；一件事只保留一種做法。只在要求時加測試，不為想像中的錯誤加檢查。
- Python 代碼：4 格縮排；不連續出現兩個空行；長行通常不折；函式簽名寫型別標註；括號內容跨行時括號後立即換行並以固定縮排逐項列出、保留尾逗號；註釋只寫代碼表達不了的理由與約束。
- 授權：`swatow.dict.yaml` 為 GPL-3.0（受 dieghv 等來源約束），其餘內容為 MIT。新增來源時核對其授權能否併入 GPL-3.0 的詞典，並登記於 NOTICE.md。
- 提交說明用英文，標題一行、不超過 72 個字元，只說改了甚麼。

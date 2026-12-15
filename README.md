# 汕頭話潮羅輸入法

[Rime](https://rime.im) 輸入方案。按汕頭市區的實際讀音，用潮正會《潮州話羅馬字注音方案》第二版（下稱「潮羅」）的字母輸入，輸出 OpenCC 標準繁體字。詞典碼照潮羅寫法保存。詞典有 14,288 條單字讀音、256,508 個多字詞。

## 安裝

把根目錄的兩個檔案複製到 Rime 用戶目錄：`swatow.schema.yaml`（方案）與 `swatow.dict.yaml`（詞典）。

用戶目錄的位置：小狼毫（Windows）為 `%APPDATA%\Rime`，鼠鬚管（macOS）為 `~/Library/Rime`，fcitx5-rime 為 `~/.local/share/fcitx5/rime`，ibus-rime 為 `~/.config/ibus/rime`。然後在同一目錄的 `default.custom.yaml` 加入方案（已有這個檔案的話，把這一項併入原有的 `patch`），再重新部署：

```yaml
patch:
  schema_list/+:
    - schema: swatow
```

反查要用到朙月拼音（[rime-luna-pinyin](https://github.com/rime/rime-luna-pinyin)，多數 Rime 發行版已附）和粵語兩分（[rime-loengfan](https://github.com/CanCLID/rime-loengfan)，把 `loengfan.schema.yaml`、`loengfan.dict.yaml` 放進用戶目錄）。沒有安裝時，其餘功能照常可用。

## 打法

逐字母打汕頭話讀音，連打成句即可，不必打空格或連字符。空格上屏首選，數字鍵選字，`-`、`=` 翻頁，單引號 `'` 可手動分隔音節。

| 想打 | 不打聲調 | 打聲調 |
|---|---|---|
| 汕頭 | `suannthau` | `suannvthauvv` |
| 家己人 | `kakinang` | `kavkiqqnangvv`，也可只打部分，如 `kakinangvv` |
| 今日 | `kimzik` | `kimvzikvv` |
| 食飯 | `tsiahpung` | `tsiahvvpungqq` |
| 觀光 | `kuangkuang` | `kuangvkuangv` |
| 夜市 | `menntshi` 或 `metshi` | `mennvvtshixx` |
| 我是汕頭人 | `uasisuannthaunang` | `uaxsixxsuannvthauvvnangvv` |

- **聲調可打可不打**，每個音節各自決定。聲調用字母鍵，不佔數字鍵：

  | 鍵 | 陰調 | 陽調（雙按） |
  |---|---|---|
  | `v` 平 | 1 陰平 | `vv` 5 陽平 |
  | `x` 上 | 2 陰上 | `xx` 6 陽上 |
  | `q` 去 | 3 陰去 | `qq` 7 陽去 |
  | 入聲（以 `p t k h` 收尾）用 `v` | 4 陰入 | `vv` 8 陽入 |

  預編輯區會把聲調鍵顯示成調號，例如 `kimvzikvv` 顯示為 `kim1zik8`。免調連打出錯時，給關鍵的音節加聲調即可區分，例如 `suannthaunangkangxsuannthauue`（「講」陰上）打出「汕頭人講汕頭話」，不打聲調則是「汕頭人工汕頭話」。
- **首字母簡拼**：可只打每個音節的聲母，例如 `kkn` 打「家己人」、`tshk` 打「手機」。`tsh`、`ts`、`ph`、`th`、`kh`、`ng` 可整個打出，也可只打首字母。
- **按汕頭實際讀音打。** 潮羅按韻部區分 `an`／`ang`、`at`／`ak`、`in`、`un`、`urn`、`uam` 等（如「觀」`kuan1`、「光」`kuang1`、「凡」`huam5`），汕頭市區已經合流，所以一律打合流後的讀音：「觀」`kuang`、「玄」`hiang`、「分」`hung`、「銀」`ngurng`、「凡」`huang`、「日」`zik`、「酸」`surng`。照潮羅韻部打的 `kuan`、`zit`、`sng` 找不到這些字。
- **鼻聲母後的 `nn` 可寫可不寫。** `m`、`n`、`ng` 開頭的音節，`menn`／`me`、`ninn`／`ni` 通用。
- 候選旁邊的提示是該詞的汕頭實際讀音，寫法沿用潮羅的數字調格式：省略第 1、4 調的調號，詞內以連字符相連，例如「家己人」顯示 `ka-ki7-nang5`，「觀光」顯示 `kuang-kuang`。潮羅寫法可用 `python -m swatow lookup` 查。

## 反查、符號與簡體

- **普通話拼音反查**：先按 `` ` ``，再打普通話拼音，例如 `` `ren `` 查「人」，候選旁顯示汕頭讀音 `nang5 zing5`。以 `;` 結束反查。librime 只為單字反查讀音，詞組沒有提示。
- **粵語兩分反查**：先按 `r`，再按兩分法打字的兩個部件的粵拼，例如 `rseoisaan`（氵＋山）查「汕」。
- **符號**：先按 `/`，再打符號代碼，例如 `/jt` 出箭頭，代碼見 rime-prelude 的 [symbols.yaml](https://github.com/rime/rime-prelude/blob/master/symbols.yaml)。
- **簡體輸出**：在方案選單（通常是 <kbd>Ctrl</kbd>＋<kbd>`</kbd> 或 <kbd>F4</kbd>）切換「漢字／汉字」。預設輸出 OpenCC 標準繁體字。

## 已知限制

- 書面詞的讀音大多按字拼合推定，詳見[設計說明](docs/design.md)。高頻詞與多音字已逐一判斷，罕用詞仍可能讀錯。
- 詞頻取自普通話書面語語料，免調連打時普通話常見詞有時會壓過潮汕話說法，例如 `ikhurhakhau` 首選「移去學校」而非「伊去學校」。給關鍵音節打聲調即可解決（`ivkhurqhakhau`）。
- 只在 Linux 的 librime 1.18.0 上實測，未在 Windows、macOS 的前端試用。

## 自行建置

需要 Python 3.11 以上。以下命令下載固定版本的來源，重新生成根目錄的兩個 YAML，並在 `build/` 輸出待判報表：

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m swatow build
.venv/bin/python -m swatow lookup 家己人 人孬
```

`lookup` 列出潮羅讀音、連讀寫法（按《潮汕方言白話字辭典》的連字符規則，如「人孬」`nang5--mo2`）及按汕頭市區調值表推算的調值。

用 librime 回放 [data/typing.tsv](data/typing.tsv) 的試打用例（需要 C 編譯器與 librime 開發檔；librime 不在 `/usr` 時以 `RIME_PREFIX` 指定）：

```bash
RIME_PREFIX=/path/to/librime/usr .venv/bin/python -m swatow check
```

建置的原理、人工判斷的記錄方式和現時的驗證結果見[設計說明](docs/design.md)；維護規則見 [AGENTS.md](AGENTS.md)；來源見 [NOTICE.md](NOTICE.md)。

## 授權

詞典 `swatow.dict.yaml` 以 [GPL-3.0](LICENSE-GPL-3.0) 授權，因為它由 GPL-3.0 的 dieghv 汕頭表等來源加工而成；其他內容（程式、方案、人工判斷表、文檔）以 [MIT](LICENSE) 授權。

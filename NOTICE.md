# 來源與授權

詞典 `swatow.dict.yaml` 以 GPL-3.0 授權（見 [LICENSE-GPL-3.0](LICENSE-GPL-3.0)）：它由下列來源加工而成，其中 dieghv 汕頭表為 GPL-3.0、pujbase 資料為 CC BY-SA 4.0（允許改以 GPL-3.0 發佈），其餘來源的授權都與 GPL-3.0 相容。倉庫中其他內容（程式、方案、人工判斷表、文檔）以 MIT 授權（見 [LICENSE](LICENSE)）。

各來源版本固定在 [data/sources.tsv](data/sources.tsv)，建置時下載到 `build/sources/` 並核對 SHA-256，倉庫不附來源檔。

| 來源 | 用途 | 授權 |
|---|---|---|
| [kahaani/dieghv](https://github.com/kahaani/dieghv) 的汕頭表 `suantau.dict.yaml`（騰達據吳華重、林適民主編《潮州音字典》的音序檢字表錄入，另有錄入者增補的字音與詞語） | 汕頭市區字音的主要依據，以及少量整詞讀音 | GPL-3.0 |
| [pujdict/pujbase](https://github.com/pujdict/pujbase) 的字表 `entries.yml`、詞表 `phrases.yml`、口音規則 `fuzzy_rules.yml` | 潮羅韻部（-n/-ng 等）、文白讀與常用度標記、例詞與詞條讀音、汕頭市區口音規則 | 資料 CC BY-SA 4.0 |
| [pujdict/pujcorpora](https://github.com/pujdict/pujcorpora) 的《汕頭方言詞彙（二）（三）》整理本 | 汕頭口語詞的整詞讀音 | 隨 pujbase 資料發佈，未另附授權 |
| [p1an-lin-jung/Dictionary_of_Teochew_Dialect_Phraseology](https://github.com/p1an-lin-jung/Dictionary_of_Teochew_Dialect_Phraseology)（林倫倫《潮汕方言熟語辭典》整理本） | 熟語詞頭的汕頭讀音 | 整理本未附授權，原書版權屬作者及出版社 |
| [p1an-lin-jung/teochew-g2p](https://github.com/p1an-lin-jung/teochew-g2p) 的詞表與字表 | 府城音的通用詞、口語詞、地名、歷史詞、年號讀音，用來選取汕頭字音；罕用字的府城字音 | BSD-3-Clause，Copyright (c) 2024, lim_iong_puan |
| [modood/Administrative-divisions-of-China](https://github.com/modood/Administrative-divisions-of-China) 的 `areas.csv`、`streets.csv` | 汕頭、汕尾、潮州、揭陽四市的區縣與鄉鎮街道名 | WTFPL |
| [rime/rime-essay](https://github.com/rime/rime-essay)（八股文） | 書面詞形、字頻與詞頻 | LGPL-3.0 |
| [rime/rime-cantonese](https://github.com/rime/rime-cantonese) 的 `jyut6ping3.chars.dict.yaml` | 只取粵拼韻母所屬的韻攝，輔助推定潮羅韻部（見 docs/design.md「推定潮羅韻部」） | CC BY 4.0 |
| [fxsjy/jieba](https://github.com/fxsjy/jieba)（Python 套件 `jieba` 0.42.1） | 拼合書面詞時切出普通話詞界，不入詞典 | MIT |
| [BYVoid/OpenCC](https://github.com/BYVoid/OpenCC)（Python 套件 `opencc` 1.4.2 及 `STCharacters.txt`、`TWVariants.txt`、`HKVariants.txt`） | 簡轉繁、判斷 OpenCC 標準字形、查異體 | Apache-2.0 |
| [rime/rime-prelude](https://github.com/rime/rime-prelude)、[rime/rime-luna-pinyin](https://github.com/rime/rime-luna-pinyin)、[CanCLID/rime-loengfan](https://github.com/CanCLID/rime-loengfan) | 只在 `check` 回放時放進測試目錄，測試反查與符號；不入詞典 | LGPL-3.0、LGPL-3.0、CC BY 4.0 |
| 潮正會《潮州話羅馬字注音方案》第二版（內部版本 20170114001） | 拼寫規範 | 僅限學術交流，倉庫不附原件 |

人工判斷（`data/` 各表的說明欄）另參考下列字典，不入建置：

| 字典 | 用途 | 授權 |
|---|---|---|
| 吳華重、林適民主編《潮州音字典》普通話對照（廣東人民出版社，1983），[掃描本](https://www.mogher.com/docs/潮州音字典%20普通话对照（吴华重1983）.pdf) | 按義項定讀音，說明欄引用頁碼 | 版權屬作者及出版社，只引用，不收錄原文 |
| Fielde《汕頭方言音義字典》（A Pronouncing and Defining Dictionary of the Swatow Dialect，1883）、Duffus《汕頭方言英漢詞彙》（English-Chinese Vocabulary of the Vernacular or Spoken Language of Swatow，1883）、《汕頭話讀本》（Handbook of the Swatow Vernacular） | 十九世紀汕頭口語讀法的佐證；用 [hokkien-writing/dataset](https://github.com/hokkien-writing/dataset) 的整理本 | 原書已入公有領域，整理本 MIT |
| 周耀文《潮汕話同音字彙》（2010）、蔡俊明《潮州方言詞滙》（1991）、陳恩泉《潮·普雙言語詞典》（2010）、劉堯咨《說潮州話》（1995）等 | 口語讀音與按義選讀的佐證，說明欄引用頁碼 | 版權屬作者及出版社，只引用，不收錄原文 |
| 陳復衡《潮汕注音字集》（汕頭大潮社，1928）、鳴平《潮汕十五音》（1938） | 汕頭已合流的韻尾（-m/-n/-ng）按韻書定潮羅韻部，說明欄引用頁碼 | 只引用，不收錄原文 |

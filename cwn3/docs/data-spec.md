# CWN 3.0 資料規格 v0.1

2026-12-07 更新。狀態：底本已凍結（§1）；共時核心資料已建出（§8）；規格可審。發布目標改為 12/11。

## 1. 底本

| 項目 | 值 |
|---|---|
| 標籤 | `v.2022.08.01` |
| 檔案 | `cwn-graph-v.2022.08.01.pyobj`（pickle 的 `(V, E, meta)`） |
| 來源 | CwnGraph `develop` 分支 `etc/manifest.json`，Google Drive id `1znQexFItQsALVz6hZmBfR5uvcNdhclOZ` |
| 大小 | 31,603,085 bytes（Drive 中繼資料，建立於 2022-08-01） |
| sha256 | `d3d8b7000041fdf28b4b7fb6a15f3a1dfed8e6f0f0e15e96f87ec137e6079029` |
| 內容雜湊 | `62b5ad21d063660f04dac053fd68b6c06e933d16edf98a3216b76f079161bdf1`（節點與邊排序後序列化，與檔案格式無關） |
| image_id | `63f7e0038b2edde12095fcc458859354992af6f1`（圖檔自帶的中繼資料） |

凍結程序：執行 `tools/freeze_base.py <pyobj> --tag v.2022.08.01`，產出 `BASE.json`，內含檔案 sha256、與格式無關的內容雜湊、節點與邊的清點、完整性檢查。`BASE.json` 進版控；之後每個資料檔與每一層都記 `base: "v.2022.08.01"` 與內容雜湊前 12 碼。

已確認（2026-12-07）：`v.2022.08.01` 可對外引用。manifest 的 `beta` 標籤指向同一個檔並附註「auditing version, don't cite」，該附註只適用於 `beta` 標籤。

### 凍結結果（2026-12-07）

圖檔是純資料的 pickle（三個 dict，不含任何類別或程式參照）。

- 節點：sense 29,619、lemma 29,386、glyph 26,549、synset 19,913、facet 6,599、pwn_synset 5,012
- 結構邊：has_sense 30,571、is_synset 29,696、has_lemma 28,789、has_facet 6,607
- 語意關係邊：synonym 35,212、generic 7,518、nearsynonym 6,184、antonym 5,854、hypernym 4,835、hyponym 3,669、varword 3,291、holonym 281、meronym 270、variant 104
- 例句 109,283 句；沒有例句的義項 3,171
- 指向 PWN 的邊 10,877，涉及 8,418 個義項
- 完整性：懸空邊 1、自連 542、沒有詞條的義項 44、沒有釋義的義項 1、格式不合的 PWN 節點 6、編號為 10 碼的 sense 節點 136（形似義面卻標為 sense）

完整清單在 `BASE.json`。

## 2. 識別碼與網址

| 物件 | 格式 | 例 |
|---|---|---|
| 詞條 lemma | 6 位數字 | `052291` |
| 義項 sense | 詞條碼＋2 碼；第 7 碼在義項超過 99 個時用字母 | `05229102`、`052291b3` |
| 義面 facet | 義項碼＋2 位數字 | `0300040101` |
| 同義詞集 synset | `syn_` ＋ 6 位數字 | `syn_000001` |
| 對外寫法 | `cwn:` 前綴 | `cwn:05229102` |

規則：

1. 編號一經發布不重用、不改義。重建資料新增的義項取新號；被合併或撤下的義項保留編號，標 `deprecated` 並指向取代者。
2. 永久網址沿用現站已被外部連結使用的參數：`https://lopentu.github.io/CwnWeb/?cwnid=05229102`、`?query=打&pos=VC`。現站程式註明 E-HowNet 等外站依賴這三個參數名，不可更動。
3. 義面是第一級物件。底本約有 1.4 萬條語意關係邊有一端是義面，各層都必須能掛在義面上。
4. 136 個 sense 節點的編號是 10 碼。建置時照底本輸出，並在紀錄上標 `id_form: "facet-like"`，不改號。

## 3. 發布檔案

靜態 JSON，放 GitHub Pages：

```
data/BASE.json                     底本凍結紀錄
data/index/forms.json              詞形 → [詞條碼]、分片號
data/lemma/{分片}.json             共時核心，依詞形分片
data/layers/diachrony/{詞形}.json  歷時層（有資料的詞才有檔）
data/layers/corpus.json            義項的語料頻率與短例句
data/layers/ili.tsv                義項／同義詞集 → PWN → ILI
export/cwn-3.0.xml                 WN-LMF
```

## 4. 共時核心紀錄

```json
{
  "id": "05229102", "lemma": "052291", "form": "打", "zhuyin": "ㄉㄚˇ",
  "pos": ["nom", "VC"], "def": "用手或手持物打後述對象……", "domain": "",
  "examples": ["我跟我姐也是從小<打>到大……"],
  "facets": ["…"], "synset": "syn_…",
  "relations": [{"type": "synonym", "target": "09102901", "form": "揍"}],
  "base": "v.2022.08.01"
}
```

例句中的目標詞沿用現行的 `<…>` 標記。關係不補反向邊，照底本原樣輸出。

## 5. 各層紀錄

每一層的每筆紀錄都有四個共同欄位：`sense`（或 `facet`）、`state`、`source`、`base`。

### 5.1 歷時層：三種紀錄分開存

```json
{"state": "attested", "occ": "T0263:0078c29:18", "work": "T0263", "locator": "0078c29",
 "text": "……瓦石打擲……", "offset": 18, "date": [286, 286], "corpus": "CBETA 2026.R2"}

{"state": "proposed", "occ": "T0263:0078c29:18", "sense": "05229102",
 "method": "DottedWSD", "model": "lopentu/ckiplab-bert-base-chinese-DottedWSD",
 "score": 0.10, "score_rule": "softmax", "passes_threshold": false, "reviewed": null}

{"state": "inferred", "sense": "05229102", "quantity": "earliest_midpoint",
 "value": 286, "interval": [286, 286], "n_links": 210,
 "assumptions": "取樣每時代至多 45 例；未排除 T1985"}
```

規則：

1. 後一種狀態不得寫成前一種。介面顯示「最早年代」時，必須同時顯示狀態標籤與年代區間。
2. 年代是作品層級的歸屬區間 `[下界, 上界]`，不是單字的時間。
3. `reviewed` 留給專家審定：`accept`、`reject`、`uncertain`，未審為 `null`。
4. 粗粒度分組另存，組的最早年代不回寫到組內義項。

### 5.2 語料層

```json
{"sense": "05229102", "state": "proposed", "count": 0, "corpus": "ASBC",
 "model": "…-DottedWSD", "examples": []}
```

公開範圍待授權確認；預設只放次數與短例句。

### 5.3 全球連結層

```tsv
cwn_id    cwn_synset    relation   pwn_version   pwn_offset_pos   ili    map_type   provenance
```

`provenance` 為 `base`（底本原有）或日後的新增來源。底本的 PWN 邊原編號、方向、標籤都保留。

### 5.4 認知與多模態

保留命名空間 `data/layers/grounding/`，本版不產出。

## 6. WN-LMF 匯出（12/7 實作，beta1）

`tools/build_ili.py` 產出 `data/layers/ili.tsv`；`tools/export_wnlmf.py` 產出 `export/cwn-3.0.xml.xz`（WN-LMF 1.1）與 `data/layers/ili.json`。

| CWN | WN-LMF |
|---|---|
| （詞條節點, 詞類） | `LexicalEntry`，`id="cwn-<詞條碼>-<詞類>"` |
| sense | `Sense`，`id="cwn-<義項碼>"`；中研院詞類標記放 `dc:subject` |
| synset | `Synset`，`id="cwn-syn000153"`；沒有 synset 的義項各自成一個 `cwn-ss<義項碼>` |
| 釋義 | 每個義項一個 `Definition sourceSense=…` |
| 例句（含義面的） | `Sense` 下的 `Example`，去掉 `<…>` 標記 |
| hypernym、hyponym、holonym、meronym | `SynsetRelation` |
| antonym | `SenseRelation relType="antonym"` |
| 跨同義詞集的 synonym、nearsynonym | `SenseRelation relType="similar"`，`dc:type` 記原類型 |
| varword、variant、paranym | `SenseRelation relType="other"`，`dc:type` 記原類型 |
| 詞類 | N*→n（Ne*、Nf→x）、V*→v、A→a、D*→r、P→p、C*→c、其餘→x |

ILI 規則：只取底本中類型為 `generic` 的 PWN 對映；同義詞集內恰有一個候選，且該 ILI 在 CWN 內只被一個同義詞集主張，才寫入（`--ili-policy unique`）。

結果：15,003 個詞條、29,573 個義項、20,809 個同義詞集、93,351 個例句、義項關係 16,910、同義詞集關係 4,981。10,877 條 PWN 對映中 8,684 條查得到 ILI（2,083 條只有舊編號，110 條的 3.0 名稱查不到）。寫入 ILI 的同義詞集 2,434 個；另 1,444 個因共用 ILI、71 個因多候選而未寫入。

驗證：wn 1.1.1 可直接 `wn.add("cwn-3.0.xml.xz")`；`wn.validate` 回報 0 個錯誤，警告為 W404 缺反向關係 1,331（底本如此，不補）、W307 重複釋義 4,970、W501 上位詞類不同 330、W203 20、W202 12。

待定：`generic` 是否等同「同義對映」；ILI 規則採 unique 或 all；`email` 與 `license` 屬性（現用佔位信箱與現站條款網址）；詞網代碼 `cwn` 與版本字串。

## 7. 第 1 天發現的問題

1. **PWN 對映：底本已帶 WordNet 3.0 名稱。** PWN 節點的編號（`pwn_00960484V` 這類）是 Sinica BOW 沿用的舊版位移碼，但 5,012 個節點中有 4,145 個另有 `wn30_name`、`wn30_lemmas`、`wn30_def` 欄位（例：`hit.v.03`）。換算到邊：10,869 條掛在詞條下的 PWN 對映，有 8,792 條（81%）可直接用 WordNet 3.0 名稱查 ILI，不需另做轉版。其餘 2,077 條只有舊編號，3.0 版先不輸出 ILI，列入待補清單。
2. **「詞條數」的口徑。** 底本有 29,386 個詞條節點，其中 11,839 個帶義項，合為 9,623 個不同詞形（與現站查詢資料相符）。建議對外分列「有義項的詞形 9,623」「義項 29,619」，不再以詞條節點數當「收錄詞條」。
3. 自連 542、孤兒義項 44、懸空邊 1、無釋義義項 1、格式不合的 PWN 節點 6：本版照底本輸出並在 `BASE.json` 列明，不在 3.0 入口修正，留給重建計畫。

## 8. 待辦

- 已完成（12/7）：`data/index/forms.json` 與 `data/lemma/00–63.json` 由 `tools/build_site_data.py` 建出，9,623 個詞形、29,573 個義項、55,773 條語意關係。
- 其餘 2,077 條只有舊編號的 PWN 對映如何補。
- 語料層的公開範圍（平衡語料庫授權）。

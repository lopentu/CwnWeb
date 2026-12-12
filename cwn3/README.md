# CWN 3.0（開發中）

`cwn3/` 是 CWN 3.0 新站的預覽，與現站互不影響。合併到 `master` 後可在 `https://lopentu.github.io/CwnWeb/cwn3/` 開啟。

- `index.html`：新站單頁（查詢、語意關係網路、詞義標記、歷時、全球連結）
- `data/BASE.json`：底本 v.2022.08.01 的凍結紀錄
- `data/index/forms.json`、`data/lemma/NNN.json`（256 片）：由底本建出的查詢資料
- `data/layers/demo.json`：示範用的歷時與標記層，未經審定
- `docs/data-spec.md`：資料規格
- `data/mock/search.json`：語料查詢的示範資料（`?mock=1`），由 `tools/build_search_fixture.py` 產生
- `tools/`：凍結與建置腳本，只用 Python 標準函式庫

重建資料：目前的查詢資料是「底本加上 2026-12 修訂的程式修正」，版本記在 `data/REVISION-2026-12.json`。
模型的釋義改寫、新增詞意與關係變動是提議，未經專家審定，不併入查詢資料，放在 `data/layers/revision-2026-12/`，
詞意頁把它們列在原本的釋義與關係旁邊。

查詢資料應與「只套用程式修正的圖」直接建出的結果相同：

```
python tools/build_site_data.py cwn-graph-stage1.pyobj --base data/REVISION-2026-12.json --out data
```

手邊沒有那個圖檔時，可以從兩份已建好的資料拆出來（這次就是這樣做的）：

```
python tools/split_revision.py <只由底本建出的 data> <由修訂主副本建出的 data> --rev data/layers/revision-2026-12 --out data
python tools/build_revision_layer.py data/layers/revision-2026-12
```

`sources/withheld.tsv` 列出不顯示的提議與原因；審定後要採用某個提議，請改查詢資料的來源圖檔，不要只改這一層。

要回到只用底本的資料，改用底本檔與 `data/BASE.json` 重建即可：

```
python tools/build_site_data.py cwn-graph-v.2022.08.01.pyobj --base data/BASE.json --out data
```

WN-LMF 匯出檔（`export/`）與 ILI 對映（`data/layers/ili.*`）仍由底本產生，尚未依程式修正更新。

## 語料查詢（`#search`）

語料查詢頁的外觀、文字和操作全部在本 repo 的 `cwn3/index.html`，改這個檔案就好。檢索服務在另一個 repo
[`lopentu/CwnWeb-search`](https://github.com/lopentu/CwnWeb-search)（私有），只提供資料（API），不決定頁面長相。

| 要改的東西 | 位置 |
|---|---|
| 版面、顏色、間距 | `index.html` 的 CSS 段落 `/* ---- 語料查詢 #search ---- */` |
| 全站共用的顏色與字型 | `index.html` 開頭 `:root{…}` 的變數（`--accent`、`--ink`、`--display` 等）；改了會影響所有頁面 |
| 頁面上的標題與說明文字（中英） | `index.html` 的 `<section id="v-search">`；每段文字都有 `class="zh"` 與 `class="en"` 兩個版本，兩者都要改 |
| 查詢結果怎麼排列、顯示哪些欄位 | `index.html` 的程式段落 `/* ---- 語料查詢 #search… ---- */`（狀態物件 `CS`、初始化 `searchInit`） |
| 導覽列的「語料查詢」連結 | `index.html` 頂端的 `<a href="#search">` |
| API 位址 | `index.html` 的 `window.CWN_SEARCH_API` |

### 在自己電腦上預覽

檢索 API 只接受來自 `https://lopentu.github.io` 的網頁，因此本機預覽請用示範資料：

```
cd cwn3
python3 -m http.server 8000
```

然後開啟 `http://localhost:8000/?mock=1#search`。示範資料只有少數詞，例如「打」「拍」「敲」「誠品」（見 `data/mock/search.json`）。
`?mock=error` 模擬服務中斷，`?mock=empty` 模擬查無資料，可用來檢查錯誤與空白狀態的畫面。
請同時檢查桌面寬度與手機寬度（約 390 px）。

### 上線

合併到 `master` 後，GitHub Pages 約一兩分鐘內更新 `https://lopentu.github.io/CwnWeb/cwn3/#search`，
這時會使用真正的 API。不需要動伺服器。

### 什麼時候需要改 `lopentu/CwnWeb-search`

只有要 API 回傳不同的資料時，例如新的欄位、新的篩選條件或新的統計。頁面與 API 之間的約定寫在該 repo 的
`docs/spec.md`，三方（資料、API、本頁）要一起改。受 ASBC 授權限制，ASBC 與 SemCor 的文字只能以命中詞前後各
12 字以內的短窗顯示，每個詞或義項最多 2,000 筆；頁面與 API 都不可放寬這個限制。

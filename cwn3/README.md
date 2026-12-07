# CWN 3.0（開發中）

`cwn3/` 是 CWN 3.0 新站的預覽，與現站互不影響。合併到 `master` 後可在 `https://lopentu.github.io/CwnWeb/cwn3/` 開啟。

- `index.html`：新站單頁（查詢、語意關係網路、詞義標記、歷時、全球連結）
- `data/BASE.json`：底本 v.2022.08.01 的凍結紀錄
- `data/index/forms.json`、`data/lemma/NN.json`：由底本建出的查詢資料
- `data/layers/demo.json`：示範用的歷時與標記層，未經審定
- `docs/data-spec.md`：資料規格
- `tools/`：凍結與建置腳本，只用 Python 標準函式庫

重建資料：

```
python tools/build_site_data.py cwn-graph-v.2022.08.01.pyobj --base data/BASE.json --out data
```

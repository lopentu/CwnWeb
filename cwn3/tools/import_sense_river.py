#!/usr/bin/env python3
"""把 Sense River 頁面內嵌的資料拆成每字一檔，供 CWN 3.0「歷時語意」頁載入。

用法：
    python import_sense_river.py sense-river.html --out ../data/layers/sense-river

來源是 SinDia 的 Sense River（https://lopentu.github.io/sindia/ciwn/sense-river/）頁面中
<script id="data" type="application/json"> 的內容。每個用例帶 DottedWSD 對該字全部 CWN 義項的機率分布；
這些都是機器提議（proposed），不是審定結果。reference 是少量人工參考標記，GAP 表示沒有合適的當代義項。
"""
import argparse, json, re
from pathlib import Path

def strip(node):
    out = {"id": node["id"], "height": round(node.get("height", 0), 4)}
    if node.get("children"):
        out["children"] = [strip(c) for c in node["children"]]
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("page", type=Path); ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    D = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', a.page.read_text(encoding="utf-8"), re.S).group(1))
    a.out.mkdir(parents=True, exist_ok=True)
    eras, index = D["eras"], {}
    for w, v in D["words"].items():
        ids = [s["id"] for s in v["senses"]]
        rec = {
            "word": w, "state": "proposed", "model": D["meta"]["model"], "corpus": "CBETA", "eras": eras,
            "senses": [{"id": i, **{k: v["labels"].get(i, {}).get(k, "") for k in ("zh", "en")}} for i in ids],
            "hierarchy": {k: strip(t) for k, t in v["hierarchy"].items()},
            "clusterNames": v.get("clusterNames", []), "reference": v.get("reference", {}),
            "tokens": [{"id": t["id"], "work": t["work"], "title": t["title"], "byline": t.get("byline", ""), "era": eras.index(t["era"]),
                        "year": t["year"], "lb": t["lb"], "text": t["text"], "offset": t["offset"],
                        "probs": [round(p, 4) for p in t["probs"]]} for t in v["tokens"]],
        }
        name = "u%04x.json" % ord(w)
        (a.out / name).write_text(json.dumps(rec, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        index[w] = {"file": name, "senses": len(ids), "tokens": len(rec["tokens"]), "works": len({t["work"] for t in rec["tokens"]}), "reference": len(rec["reference"])}
    (a.out / "index.json").write_text(json.dumps({"source": "https://lopentu.github.io/sindia/ciwn/sense-river/", "model": D["meta"]["model"], "words": index}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(index, ensure_ascii=False))

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""建出 2026-12 修訂的逐詞意標記 data/layers/revision-2026-12/senses.json。只用標準函式庫；輸出是決定性的。

用法：
    python tools/build_revision_layer.py data/layers/revision-2026-12

輸入（都在該資料夾內）：
    changes.tsv                  修訂主副本的逐筆變動（取原本的釋義與詞類）
    sources/senses_in.tsv        被改到的詞意：改動種類、模型自評信心
    sources/example_flags.tsv    被標記待查的例句（含沒有改釋義的詞意）
    sources/reviewer_notes.tsv   審閱意見（中英）
    sources/withheld.tsv         不顯示的提議與原因

模型的變動是「提議」，不併入查詢資料：詞意頁顯示原本的釋義，提議列在旁邊。
新增詞意（new）與掛回詞條（attach）的詞意不在查詢資料裡，這裡不列；見 changes.tsv。
sources/withheld.tsv 列出審查時發現明顯錯誤的提議（錯置、簡體字、事實錯誤、改成另一個詞意等），不顯示。

每個詞意一筆：
    k    提議種類：def 釋義改寫｜tpl 模板釋義改寫｜cand 模板題待補證的候選釋義｜pos 補詞類｜kept 沒有釋義提議，只有例句被標記
    new  模型提議的釋義（補詞類時是提議的詞類）
    c    模型自評信心 high／medium／low（題型沒有這一欄時省略）
    cand 是否標為「候選釋義」：模型判例句不足而留下候選釋義（k=cand），或有審閱意見
    q    被標記待查的例句：[[例句原文, 標記種類], …]；標記種類 both 兩義皆可｜misplaced 可能屬於別的詞意｜nofit 和釋義不合｜unclear 看不出指哪一面
    rn   審閱意見 {zh, en}
"""
import csv, json, sys
from pathlib import Path


def tsv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main():
    d = Path(sys.argv[1]); s = d / "sources"; out = {}
    new = {}
    for r in tsv(d / "changes.tsv"):
        if r["動作"] == "set_field" and r["欄位或終點"] in ("def", "pos"):
            new[r["節點或起點"]] = r["新值"]
    held = {r["sense_id"] for r in tsv(s / "withheld.tsv")}
    for r in tsv(s / "senses_in.tsv"):
        if r["kind"] in ("new", "attach") or r["sense_id"] in held:
            continue
        v = {"k": r["kind"], "new": new[r["sense_id"]]}
        if r["model_confidence"]:
            v["c"] = r["model_confidence"]
        if r["kind"] == "cand":
            v["cand"] = True
        out[r["sense_id"]] = v
    for r in tsv(s / "example_flags.tsv"):
        v = out.setdefault(r["sense_id"], {"k": "kept"})
        v.setdefault("q", []).append([r["example"], r["flag"]])
    for r in tsv(s / "reviewer_notes.tsv"):
        if r["sense_id"] not in out:
            continue
        v = out[r["sense_id"]]
        v["rn"] = {"zh": r["note_zh"], "en": r["note_en"]}
        v["cand"] = True
    doc = {"note": "2026-12 修訂中模型提議的釋義與被標記待查的例句。提議未經專家審定，未併入查詢資料。由 tools/build_revision_layer.py 產生。", "senses": dict(sorted(out.items()))}
    (d / "senses.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    ks = {}
    for v in out.values():
        ks[v["k"]] = ks.get(v["k"], 0) + 1
    print(json.dumps({"senses": len(out), "kinds": dict(sorted(ks.items())), "withheld": len(held), "candidates": sum(1 for v in out.values() if v.get("cand")),
                      "with_flagged_examples": sum(1 for v in out.values() if v.get("q")), "medium_or_low": sum(1 for v in out.values() if v.get("c") in ("medium", "low"))}, ensure_ascii=False))


if __name__ == "__main__":
    main()

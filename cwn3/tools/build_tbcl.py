#!/usr/bin/env python3
"""把 TBCL 華語文詞表 2026 修訂版的等級對上 CWN 的詞，寫出 data/layers/tbcl.json。

用法：
    python build_tbcl.py levels.txt --out ../data/layers/tbcl.json

levels.txt 是一串數字，第 i 個數字是 data/index/forms.json 中第 i 個詞形的 TBCL 等級（0＝詞表未收）。
它由國教院公開的 xlsx 主詞表（欄位：詞語、等級、注音、漢語拼音、參考詞）對詞形產生：
「爸爸／爸」這類並列詞形與「參考詞（異形詞）」都算；同一詞形對到多筆時取最低等級。
詞表來源：https://coct.naer.edu.tw/page.jsp?ID=41 ，CC BY 4.0（國家教育研究院）。
等級屬於「詞」，不是個別詞意。
"""
import argparse, json, glob, collections
from pathlib import Path
TOTAL = {1: 400, 2: 402, 3: 467, 4: 1440, 5: 2642, 6: 3854, 7: 4085}
BAND = {1: "基礎", 2: "基礎", 3: "基礎", 4: "進階", 5: "進階", 6: "精熟", 7: "精熟"}
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("levels", type=Path); ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(); root = a.out.parent.parent
    ix = json.loads((root / "index/forms.json").read_text(encoding="utf-8"))
    forms = list(ix["forms"]); digits = a.levels.read_text().strip()
    assert len(digits) == len(forms), (len(digits), len(forms))
    nsense, sid_form = {}, {}
    for f in sorted(glob.glob(str(root / "lemma/*.json"))):
        for form, recs in json.loads(Path(f).read_text(encoding="utf-8"))["entries"].items():
            nsense[form] = len(recs)
            for r in recs: sid_form[r["id"]] = form
    illus = collections.Counter()
    p = root / "layers/illustrations.json"
    if p.exists():
        for sid in json.loads(p.read_text(encoding="utf-8"))["senses"]: illus[sid_form.get(sid)] += 1
    out, lv = {}, collections.defaultdict(list)
    for form, d in zip(forms, digits):
        if d != "0":
            out[form] = [int(d), nsense[form]] + ([illus[form]] if illus[form] else [])
            lv[int(d)].append(nsense[form])
    levels = {str(k): {"band": BAND[k], "total": TOTAL[k], "in_cwn": len(lv[k]),
                       "mean_senses": round(sum(lv[k]) / len(lv[k]), 2), "polysemous5": sum(1 for n in lv[k] if n >= 5)} for k in sorted(lv)}
    doc = {"source": "TBCL 華語文詞表 2026 修訂版（國家教育研究院）", "url": "https://coct.naer.edu.tw/page.jsp?ID=41",
           "license": "CC BY 4.0", "file": "TBCL華語文詞表2026修訂版(含主詞表與附錄)_1130.xlsx", "state": "attested",
           "note": "等級屬於詞，不是個別詞意。forms: 詞形 → [等級, CWN 詞意數, 已配圖詞意數?]", "base": ix["base"],
           "levels": levels, "forms": out}
    a.out.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(levels, ensure_ascii=False)); print(len(out), "forms;", "CWN 9623 中未收於 TBCL：", len(forms) - len(out))
    top = sorted(((n[1], f) for f, n in out.items() if n[0] <= 3 and n[1] >= 5), reverse=True)
    print("1–3 級且詞意數≥5：", len(top), [f"{f}{n}" for n, f in top[:25]])
if __name__ == "__main__": main()

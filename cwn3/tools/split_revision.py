#!/usr/bin/env python3
"""把 2026-12 修訂拆成兩部分：程式修正併入查詢資料，模型的變動留作「提議」。只用標準函式庫；輸出是決定性的。

用法：
    python tools/split_revision.py BASE_DATA REVISED_DATA --rev data/layers/revision-2026-12 --out data

    BASE_DATA     只由底本建出的 data/（含 index/、lemma/），即併入修訂前的資料
    REVISED_DATA  由修訂主副本建出的 data/（含 index/、lemma/）

輸出的 data/index、data/lemma：
    - 取自修訂（程式修正）：注音、例句欄格式、義面釋義開頭重複的詞類、121 個壞編號的新編號
    - 維持底本：釋義、詞類、語意關係、詞意的有無（模型新增或掛回的詞意不放進查詢資料）
這應與「只套用程式修正的圖」（summary.json 的 stage1_program_fixes.graph_sha256）直接建出的結果相同。

另寫出 REV/relations.json：模型對語意關係的提議，依起點詞意分組，供詞意頁顯示。
    每筆 [動作, 關係, 終點編號, 終點詞形, 原關係]；動作 add 新增｜ren 改名｜del 移除
"""
import argparse, csv, glob, hashlib, json
from pathlib import Path

dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def load(root):
    ix = json.loads((root / "index/forms.json").read_text(encoding="utf-8")); ent = {}
    for f in sorted(glob.glob(str(root / "lemma/*.json"))):
        ent.update(json.loads(Path(f).read_text(encoding="utf-8"))["entries"])
    return ix, ent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path); ap.add_argument("revised", type=Path)
    ap.add_argument("--rev", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    bix, base = load(a.base); rix, rev = load(a.revised)
    idmap = json.loads((a.rev / "id_old_to_new.json").read_text(encoding="utf-8"))
    m = lambda i: idmap.get(i, i)
    R = {r["id"]: r for recs in rev.values() for r in recs}
    RF = {f["id"]: f for r in R.values() for f in r.get("facets", [])}
    out = {}; n_s = n_rel = n_pwn = n_fac = 0
    for form, recs in base.items():
        new = []
        for b in recs:
            r = R[m(b["id"])]
            assert set(b) ^ set(r) <= {"relations", "id_form", "synset"}, (b["id"], set(b) ^ set(r))
            o = dict(b); o["id"] = m(b["id"])
            if o["id"] != b["id"]: o.pop("id_form", None)  # 壞編號已改號，不再需要這個記號
            for k in ("zhuyin", "examples", "synset"):
                if k in r: o[k] = r[k]
                elif k == "synset": o.pop(k, None)
            o["relations"] = [{**e, "target": m(e["target"])} for e in b.get("relations", [])]
            fs = []
            for f in b.get("facets", []):
                g = dict(f); rf = RF[m(f["id"])]; g["id"] = m(f["id"])
                for k in ("def", "examples", "zhuyin"):
                    if k in rf: g[k] = rf[k]
                g["relations"] = [{**e, "target": m(e["target"])} for e in f.get("relations", [])]
                if "relations" not in f: g.pop("relations")
                fs.append(g)
            if "facets" in b: o["facets"] = fs
            if "relations" not in b: o.pop("relations")
            new.append(o); n_s += 1; n_fac += len(fs)
            for x in [o] + fs:
                n_rel += len(x.get("relations", [])); n_pwn += len(x.get("pwn", []))
        out[form] = new
    N = bix["shards"]; W = len(str(N - 1))
    so = lambda s: int(hashlib.sha1(s.encode("utf-8")).hexdigest()[:8], 16) % N
    tag = {"base": bix["base"] + "+fix.2026-12", "base_sha256": bix["base_sha256"]}
    sh = {}
    for form, recs in out.items(): sh.setdefault(so(form), {})[form] = recs
    (a.out / "lemma").mkdir(parents=True, exist_ok=True)
    for i in range(N):
        (a.out / "lemma" / f"{i:0{W}d}.json").write_text(dump({**tag, "entries": dict(sorted(sh.get(i, {}).items()))}), encoding="utf-8")
    stats = {"forms": len(out), "senses": n_s, "relations": n_rel, "pwn_links": n_pwn, "facets": n_fac}
    (a.out / "index/forms.json").write_text(dump({**tag, "shards": N, "stats": stats, "forms": {f: so(f) for f in sorted(out)}}), encoding="utf-8")
    lem = json.loads((a.revised / "index/lemmas.json").read_text(encoding="utf-8"))
    (a.out / "index/lemmas.json").write_text(dump({k: v for k, v in lem.items() if v in out}), encoding="utf-8")

    ids = {x["id"] for recs in out.values() for r in recs for x in [r] + r.get("facets", [])}
    rel = {}
    with open(a.rev / "changes.tsv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["動作"] not in ("set_edge", "del_edge") or "has_sense" in (r["舊值"], r["新值"]): continue
            s, t, o, n = r["節點或起點"], r["欄位或終點"], r["舊值"], r["新值"]
            if s not in ids: continue
            op = "del" if r["動作"] == "del_edge" else ("ren" if o else "add")
            rel.setdefault(s, []).append([op, n or o, t, r["終點的詞"], o if op == "ren" else ""])
    doc = {"note": "2026-12 修訂中模型對語意關係的提議，依起點詞意分組；未經專家審定，未併入查詢資料。由 tools/split_revision.py 產生。",
           "senses": {k: sorted(v) for k, v in sorted(rel.items())}}
    (a.rev / "relations.json").write_text(dump(doc), encoding="utf-8")
    print(json.dumps({"stats": stats, "relation_proposals": sum(len(v) for v in rel.values()), "senses_with_relation_proposals": len(rel)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

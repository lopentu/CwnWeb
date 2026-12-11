#!/usr/bin/env python3
"""從凍結的底本建出網站用的共時核心資料（規格 §3、§4）。

用法：
    python build_site_data.py cwn-graph-v.2022.08.01.pyobj --base ../data/BASE.json --out ../data

產出：
    data/index/forms.json     詞形 → 分片號
    data/index/lemmas.json    詞條碼 → 詞形（供 ?cwnid= 反查）
    data/lemma/NNN.json       依詞形分片的義項紀錄
只用標準函式庫；輸出是決定性的（同一底本重跑，位元組相同）。
"""
import argparse
import collections
import hashlib
import json
import pickle
from pathlib import Path

N_SHARDS = 256  # 每片約 25 KB（gzip 後）；查一個詞只下載一片，片越小越快
WIDTH = len(str(N_SHARDS - 1))
SEM = {"synonym", "nearsynonym", "antonym", "hypernym", "hyponym",
       "holonym", "meronym", "varword", "variant", "paranym", "generic",
       "instance_of", "has_instance"}  # 2026-12 修訂加入的實例關係


def shard_of(form: str) -> int:
    return int(hashlib.sha1(form.encode("utf-8")).hexdigest()[:8], 16) % N_SHARDS


def as_list(x):
    if isinstance(x, list):
        return [e for e in x if e]
    return [x] if x else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", type=Path)
    ap.add_argument("--base", type=Path, required=True, help="BASE.json")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    base = json.loads(args.base.read_text(encoding="utf-8"))
    with args.image.open("rb") as f:
        V, E, _ = pickle.load(f)
    nt = lambda n: V.get(n, {}).get("node_type")

    sense_lemma, facet_sense, sense_synset = {}, {}, {}
    lemma_senses = collections.defaultdict(list)
    sense_facets = collections.defaultdict(list)
    out_edges = collections.defaultdict(list)
    for (a, b), d in sorted(E.items()):
        if a not in V or b not in V:
            continue
        t = d.get("edge_type")
        if t == "has_sense" and nt(a) == "lemma":
            lemma_senses[a].append(b)
            sense_lemma.setdefault(b, a)
        elif t == "has_facet":
            sense_facets[a].append(b)
            facet_sense.setdefault(b, a)
        elif t == "is_synset":
            sense_synset.setdefault(a, b)
        elif t in SEM and a != b:          # 自連不輸出，數量記在 BASE.json
            out_edges[a].append((t, b))

    def form_of(node):
        t = nt(node)
        if t == "lemma":
            return V[node]["lemma"]
        if t == "facet":
            node = facet_sense.get(node)
        lem = sense_lemma.get(node)
        return V[lem]["lemma"] if lem else None

    def links(node):
        rel, pwn = [], []
        for t, b in out_edges.get(node, []):
            if nt(b) == "pwn_synset":
                p = {"type": t, "id": b, "word": (V[b].get("synset_word1") or "").strip()}
                if V[b].get("wn30_name"):
                    p["wn30"] = V[b]["wn30_name"]
                pwn.append(p)
            else:
                r = {"type": t, "target": b, "form": form_of(b)}
                if nt(b) != "sense":
                    r["kind"] = nt(b)
                rel.append(r)
        return rel, pwn

    def core(node):
        v = V[node]
        rec = {"id": node, "pos": [p for p in (v.get("pos") or "").split(",") if p],
               "def": v.get("def") or "", "examples": as_list(v.get("examples"))}
        if v.get("domain"):
            rec["domain"] = v["domain"]
        rel, pwn = links(node)
        if rel:
            rec["relations"] = rel
        if pwn:
            rec["pwn"] = pwn
        return rec

    by_form = collections.defaultdict(list)
    for lem, senses in lemma_senses.items():
        L = V[lem]
        for s in sorted(set(senses)):
            rec = core(s)
            rec.update(lemma=lem, form=L["lemma"], zhuyin=L.get("zhuyin") or "", sno=L.get("lemma_sno") or 0)
            if s in sense_synset:
                rec["synset"] = sense_synset[s]
            facets = [core(f) for f in sorted(set(sense_facets.get(s, [])))]
            if facets:
                rec["facets"] = facets
            if len(s) != 8:
                rec["id_form"] = "facet-like"
            by_form[L["lemma"]].append(rec)

    shards = collections.defaultdict(dict)
    for form, recs in by_form.items():
        recs.sort(key=lambda r: (r["sno"], r["lemma"], r["id"]))
        shards[shard_of(form)][form] = recs

    tag = {"base": base["tag"], "base_sha256": base["files"][0]["sha256"][:12]}
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    (args.out / "lemma").mkdir(parents=True, exist_ok=True)
    (args.out / "index").mkdir(parents=True, exist_ok=True)
    for i in range(N_SHARDS):
        (args.out / "lemma" / f"{i:0{WIDTH}d}.json").write_text(
            dump({**tag, "entries": dict(sorted(shards[i].items()))}), encoding="utf-8")
    n_senses = sum(len(r) for r in by_form.values())
    n_rel = sum(len(r.get("relations", [])) + sum(len(f.get("relations", [])) for f in r.get("facets", []))
                for recs in by_form.values() for r in recs)
    n_pwn = sum(len(r.get("pwn", [])) + sum(len(f.get("pwn", [])) for f in r.get("facets", []))
                for recs in by_form.values() for r in recs)
    index = {**tag, "shards": N_SHARDS,
             "stats": {"forms": len(by_form), "senses": n_senses, "relations": n_rel, "pwn_links": n_pwn,
                       "facets": sum(len(r.get("facets", [])) for recs in by_form.values() for r in recs)},
             "forms": {f: shard_of(f) for f in sorted(by_form)}}
    (args.out / "index" / "forms.json").write_text(dump(index), encoding="utf-8")
    # 詞條碼 → 詞形：供 ?cwnid= 永久網址反查
    lemmas = {r["lemma"]: f for f, recs in by_form.items() for r in recs}
    (args.out / "index" / "lemmas.json").write_text(dump({r["id"][:6]: f for f, recs in by_form.items() for r in recs} | lemmas), encoding="utf-8")
    print(json.dumps({**tag, **index["stats"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""把底本的 PWN 對映接到 ILI，寫出 data/layers/ili.tsv（規格 §5.3）。

用法：
    python build_ili.py cwn-graph-v.2022.08.01.pyobj --cili ili-map-pwn30.tab --out ../data/layers/ili.tsv

需要 nltk 與 WordNet 3.0 語料（把 wn30 名稱如 hit.v.03 換成位移碼），
以及 CILI 的 ili-map-pwn30.tab（https://github.com/globalwordnet/cili）。
底本的 PWN 節點編號是舊版位移碼，本腳本只使用節點上的 wn30_name。
"""
import argparse
import csv
import pickle
from pathlib import Path

from nltk.corpus import wordnet as wn

SEM = {"synonym", "nearsynonym", "antonym", "hypernym", "hyponym", "holonym", "meronym", "generic"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", type=Path)
    ap.add_argument("--cili", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    ili_of = {}
    for line in a.cili.read_text().splitlines():
        ili, key = line.split("\t")
        ili_of[key] = ili
    with a.image.open("rb") as f:
        V, E, _ = pickle.load(f)
    nt = lambda n: V.get(n, {}).get("node_type")
    synset_of = {x: y for (x, y), d in E.items() if d["edge_type"] == "is_synset"}
    parent = {y: x for (x, y), d in E.items() if d["edge_type"] == "has_facet"}

    resolved = {}
    def resolve(name):
        if name not in resolved:
            try:
                s = wn.synset(name)
                key = f"{s.offset():08d}-{s.pos()}"
                resolved[name] = (key, ili_of.get(key, ""))
            except Exception:
                resolved[name] = ("", "")
        return resolved[name]

    rows = []
    for (x, y), d in sorted(E.items()):
        if nt(y) != "pwn_synset" or d["edge_type"] not in SEM or nt(x) not in ("sense", "facet"):
            continue
        sense = x if nt(x) == "sense" else parent.get(x, "")
        name = V[y].get("wn30_name") or ""
        key, ili = resolve(name) if name else ("", "")
        status = "ok" if ili else ("unresolved_wn30_name" if name else "old_offset_only")
        rows.append([x, nt(x), sense, synset_of.get(sense, ""), d["edge_type"], y,
                     (V[y].get("synset_word1") or "").strip(), name, key, ili, status, "base"])

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["cwn_id", "kind", "cwn_sense", "cwn_synset", "relation", "pwn_node", "pwn_word",
                    "wn30_name", "wn30_key", "ili", "status", "provenance"])
        w.writerows(rows)
    import collections
    print(len(rows), dict(collections.Counter(r[10] for r in rows)))


if __name__ == "__main__":
    main()

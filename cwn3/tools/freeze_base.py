#!/usr/bin/env python3
"""凍結 CWN 底本：算雜湊、清點、做完整性檢查，寫出 BASE.json。

用法：
    python freeze_base.py cwn-graph-v.2022.08.01.pyobj --tag v.2022.08.01 --out BASE.json
    python freeze_base.py nodes.json edges.json --tag dryrun --out BASE.dryrun.json

輸入可以是 CwnGraph 的 .pyobj（pickle 的 (V, E, meta)），或一對 JSON（節點、邊）。
只用標準函式庫。.pyobj 是 pickle，請只載入自己實驗室釋出的檔案。
"""
import argparse
import collections
import hashlib
import json
import pickle
import re
import sys
from pathlib import Path

ID_PATTERNS = {
    "lemma": r"^\d{6}$",
    "sense": r"^\d{6}[0-9a-z]\d$",          # 末兩碼第 1 位可為字母：義項超過 99 個時使用
    "facet": r"^\d{6}[0-9a-z]\d\d{2}$",
    "synset": r"^syn_\d{6}$",
    "pwn_synset": r"^pwn_\d{8}[NVAR]$",
    "glyph": r"^G\d+$",
}
SEM_RELATIONS = {"synonym", "nearsynonym", "antonym", "hypernym", "hyponym",
                 "holonym", "meronym", "varword", "variant", "paranym", "generic"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(paths):
    """回傳 (V, E, meta)；E 的鍵統一成 (from, to)。"""
    if len(paths) == 1:
        with paths[0].open("rb") as f:
            V, E, meta = pickle.load(f)
    else:
        V = json.loads(paths[0].read_text(encoding="utf-8"))
        raw = json.loads(paths[1].read_text(encoding="utf-8"))
        meta, E = {}, {}
        for key, data in raw.items():
            a, _, b = key.partition("-")
            E[(a, b)] = data
    return V, {tuple(k): v for k, v in E.items()}, meta


def content_hash(V, E) -> str:
    """與檔案格式無關的內容雜湊：節點、邊各自排序後序列化。"""
    h = hashlib.sha256()
    for nid in sorted(V):
        h.update(json.dumps([nid, V[nid]], ensure_ascii=False, sort_keys=True).encode("utf-8"))
    for a, b in sorted(E):
        h.update(json.dumps([a, b, E[(a, b)]], ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return h.hexdigest()


def check(V, E):
    ntype = lambda nid: V.get(nid, {}).get("node_type")
    nodes = collections.Counter(v.get("node_type") for v in V.values())
    edges = collections.Counter(v.get("edge_type") for v in E.values())

    bad_ids = collections.defaultdict(list)
    for nid, v in V.items():
        pat = ID_PATTERNS.get(v.get("node_type"))
        if pat and not re.match(pat, nid):
            bad_ids[v.get("node_type")].append(nid)

    dangling = [f"{a}-{b}" for a, b in E if a not in V or b not in V]
    self_loops = [f"{a}-{b}" for a, b in E if a == b]

    has_parent = {b for (a, b), d in E.items() if d.get("edge_type") == "has_sense"}
    orphan_senses = [n for n, v in V.items() if v.get("node_type") == "sense" and n not in has_parent]
    in_synset = {a for (a, b), d in E.items() if d.get("edge_type") == "is_synset"}
    senses = [n for n, v in V.items() if v.get("node_type") == "sense"]
    no_example = [n for n in senses if not V[n].get("examples")]
    no_def = [n for n in senses if not (V[n].get("def") or "").strip()]

    sem = [(a, b, d["edge_type"]) for (a, b), d in E.items() if d.get("edge_type") in SEM_RELATIONS]
    sem_endpoint = collections.Counter(f"{ntype(a)}->{ntype(b)}" for a, b, _ in sem)
    to_pwn = sum(1 for a, b, _ in sem if ntype(b) == "pwn_synset")
    senses_with_pwn = len({a for a, b, _ in sem if ntype(b) == "pwn_synset" and ntype(a) == "sense"})

    return {
        "nodes": dict(nodes.most_common()),
        "edges": dict(edges.most_common()),
        "checks": {
            "id_pattern_violations": {k: {"n": len(v), "sample": v[:5]} for k, v in bad_ids.items()},
            "dangling_edges": {"n": len(dangling), "sample": dangling[:5]},
            "self_loops": {"n": len(self_loops), "sample": self_loops[:5]},
            "senses_without_lemma": {"n": len(orphan_senses), "sample": orphan_senses[:5]},
            "senses_without_definition": {"n": len(no_def), "sample": no_def[:5]},
            "senses_without_example": {"n": len(no_example)},
            "senses_in_a_synset": len(in_synset & set(senses)),
            "semantic_edge_endpoints": dict(sem_endpoint.most_common()),
            "edges_to_pwn": to_pwn,
            "senses_with_pwn_link": senses_with_pwn,
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", type=Path, help=".pyobj，或 nodes.json edges.json")
    ap.add_argument("--tag", required=True, help="底本標籤，例如 v.2022.08.01")
    ap.add_argument("--out", type=Path, default=Path("BASE.json"))
    args = ap.parse_args()
    if len(args.inputs) not in (1, 2):
        sys.exit("輸入一個 .pyobj，或兩個 JSON（節點、邊）。")

    V, E, meta = load(args.inputs)
    report = {
        "tag": args.tag,
        "files": [{"name": p.name, "bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in args.inputs],
        "content_sha256": content_hash(V, E),
        "image_meta": meta,
        **check(V, E),
    }
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

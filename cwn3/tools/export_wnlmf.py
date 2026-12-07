#!/usr/bin/env python3
"""把底本匯出成 WN-LMF 1.1（規格 §6）。只用標準函式庫。

用法：
    python export_wnlmf.py cwn-graph-v.2022.08.01.pyobj --ili ../data/layers/ili.tsv \
        --version 3.0-beta1 --email <聯絡信箱> --site-layer ../data/layers/ili.json --out ../export/cwn-3.0.xml.xz

對映原則
- 詞條：每個（詞條節點, 詞類）一個 LexicalEntry；中研院詞類標記保留在 Sense 的 dc:subject。
- 同義詞集：沿用底本的 synset；沒有 synset 的義項各自成一個。
- 釋義：每個義項的釋義都以 <Definition sourceSense=…> 保留。
- 義面：例句與關係併入所屬義項。
- 關係：上下位、整體部分 → SynsetRelation；反義 → SenseRelation antonym；
  跨同義詞集的同義、近義 → SenseRelation similar（dc:type 記原類型）；
  異體詞、變體等 → SenseRelation other（dc:type 記原類型）。
- ILI：只取底本中類型為 generic 的 PWN 對映；一個同義詞集恰有一個候選時才填。
  預設（--ili-policy unique）另要求該 ILI 在 CWN 內只被一個同義詞集主張；
  多個同義詞集共用同一 ILI 的情形留在 ili.tsv，不寫進 WN-LMF。
"""
import argparse
import collections
import csv
import gzip
import lzma
import json
import pickle
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

SYNSET_REL = {"hypernym", "hyponym", "holonym", "meronym"}
SENSE_REL = {"antonym": ("antonym", None), "synonym": ("similar", "synonym"),
             "nearsynonym": ("similar", "nearsynonym"), "varword": ("other", "varword"),
             "variant": ("other", "variant"), "paranym": ("other", "paranym")}


def lmf_pos(tag: str) -> str:
    t = tag.strip()
    if not t:
        return "u"
    if t == "nom" or (t[0] == "N" and not t.startswith(("Ne", "Nf"))):
        return "n"
    if t[0] == "V" or t == "SHI":
        return "v"
    if t == "A":
        return "a"
    if t[0] == "D":
        return "r"
    if t == "P":
        return "p"
    if t[0] == "C":
        return "c"
    return "x"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", type=Path)
    ap.add_argument("--ili", type=Path, required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--email", required=True)
    ap.add_argument("--license", default="https://lopentu.github.io/CwnWeb/#licence")
    ap.add_argument("--ili-policy", choices=["unique", "all"], default="unique")
    ap.add_argument("--site-layer", type=Path, help="另寫一份 義項→ILI 的 JSON 給網站用")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    with a.image.open("rb") as f:
        V, E, meta = pickle.load(f)
    nt = lambda n: V.get(n, {}).get("node_type")

    sense_lemma, sense_syn, facet_parent = {}, {}, {}
    facets = collections.defaultdict(list)
    sem = []
    for (x, y), d in sorted(E.items()):
        if x not in V or y not in V:
            continue
        t = d["edge_type"]
        if t == "has_sense" and nt(x) == "lemma":
            sense_lemma.setdefault(y, x)
        elif t == "is_synset":
            sense_syn.setdefault(x, y)
        elif t == "has_facet":
            facet_parent.setdefault(y, x)
            facets[x].append(y)
        elif t in SYNSET_REL or t in SENSE_REL:
            sem.append((x, y, t))

    senses = sorted(sense_lemma)                      # 只匯出掛在詞條下的義項
    sid = lambda s: f"cwn-{s}"
    syn_id = {s: (f"cwn-{sense_syn[s].replace('_', '')}" if s in sense_syn else f"cwn-ss{s}") for s in senses}
    to_sense = lambda n: n if nt(n) == "sense" else facet_parent.get(n)

    def first_pos(s):
        for n in [s] + sorted(facets.get(s, [])):
            for p in (V[n].get("pos") or "").split(","):
                if p.strip():
                    return p.strip()
        return ""

    ckip = {s: first_pos(s) for s in senses}
    pos = {s: lmf_pos(ckip[s]) for s in senses}

    def examples(s):
        out = []
        for n in [s] + sorted(facets.get(s, [])):
            ex = V[n].get("examples")
            for e in (ex if isinstance(ex, list) else [ex] if ex else []):
                if e:
                    out.append(e.replace("<", "").replace(">", ""))
        return out

    # 關係
    sense_rel = collections.defaultdict(set)
    syn_rel = collections.defaultdict(set)
    skipped = collections.Counter()
    exported = set(senses)
    for x, y, t in sem:
        s, o = to_sense(x), to_sense(y)
        if s not in exported or o not in exported:
            skipped["endpoint_not_exported"] += 1
            continue
        if s == o:
            skipped["self"] += 1
            continue
        if t in SYNSET_REL:
            if syn_id[s] != syn_id[o]:
                syn_rel[syn_id[s]].add((t, syn_id[o]))
            else:
                skipped["same_synset"] += 1
        else:
            if t == "synonym" and syn_id[s] == syn_id[o]:
                skipped["synonym_within_synset"] += 1
                continue
            rel, dc = SENSE_REL[t]
            sense_rel[s].add((rel, sid(o), dc))

    # ILI：只取 generic，且同義詞集內恰有一個候選
    cand = collections.defaultdict(set)
    with a.ili.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["relation"] == "generic" and r["ili"] and r["cwn_sense"] in exported:
                cand[syn_id[r["cwn_sense"]]].add(r["ili"])
    ili = {k: next(iter(v)) for k, v in cand.items() if len(v) == 1}
    ambiguous = sum(1 for v in cand.values() if len(v) > 1)
    claims = collections.Counter(ili.values())
    shared = sum(1 for v in ili.values() if claims[v] > 1)
    if a.ili_policy == "unique":
        ili = {k: v for k, v in ili.items() if claims[v] == 1}

    members = collections.defaultdict(list)
    for s in senses:
        members[syn_id[s]].append(s)
    entries = collections.defaultdict(list)
    for s in senses:
        entries[(sense_lemma[s], pos[s])].append(s)

    w = []
    w.append('<?xml version="1.0" encoding="UTF-8"?>')
    w.append('<!DOCTYPE LexicalResource SYSTEM "http://globalwordnet.github.io/schemas/WN-LMF-1.1.dtd">')
    w.append('<LexicalResource xmlns:dc="https://globalwordnet.github.io/schemas/dc/">')
    w.append(f'  <Lexicon id="cwn" label="Chinese Wordnet (CWN)" language="cmn-Hant" email={quoteattr(a.email)} '
             f'license={quoteattr(a.license)} version={quoteattr(a.version)} url="https://lopentu.github.io/CwnWeb/" '
             f'citation="Huang, C.-R. et al. (2010). Chinese Wordnet: Design, implementation, and application of an '
             f'infrastructure for cross-lingual knowledge processing. Journal of Chinese Information Processing 24(2)." '
             f'dc:source={quoteattr("CwnGraph image " + str(meta.get("label")) + " " + str(meta.get("image_id")))}>')
    for (lem, p), ss in sorted(entries.items()):
        form = V[lem]["lemma"]
        w.append(f'    <LexicalEntry id="cwn-{lem}-{p}">')
        w.append(f'      <Lemma writtenForm={quoteattr(form)} partOfSpeech="{p}"/>')
        for s in ss:
            attrs = f'id="{sid(s)}" synset="{syn_id[s]}"' + (f' dc:subject={quoteattr(ckip[s])}' if ckip[s] else "")
            rels, exs = sorted(sense_rel.get(s, []), key=str), examples(s)
            if not rels and not exs:
                w.append(f'      <Sense {attrs}/>')
                continue
            w.append(f'      <Sense {attrs}>')
            for rel, tgt, dc in rels:
                w.append(f'        <SenseRelation relType="{rel}" target="{tgt}"' + (f' dc:type="{dc}"' if dc else "") + '/>')
            for e in exs:
                w.append(f'        <Example>{escape(e)}</Example>')
            w.append('      </Sense>')
        w.append('    </LexicalEntry>')
    for syn, ms in sorted(members.items()):
        ps = collections.Counter(pos[s] for s in ms).most_common(1)[0][0]
        w.append(f'    <Synset id="{syn}" ili="{ili.get(syn, "")}" partOfSpeech="{ps}" members="{" ".join(sid(s) for s in ms)}">')
        for s in ms:
            d = (V[s].get("def") or "").strip()
            if d:
                w.append(f'      <Definition sourceSense="{sid(s)}">{escape(d)}</Definition>')
        for rel, tgt in sorted(syn_rel.get(syn, [])):
            w.append(f'      <SynsetRelation relType="{rel}" target="{tgt}"/>')
        w.append('    </Synset>')
    w.append('  </Lexicon>')
    w.append('</LexicalResource>')

    data = ("\n".join(w) + "\n").encode("utf-8")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.out.suffix == ".xz":            # wn 套件可直接載入 .xml.xz
        a.out.write_bytes(lzma.compress(data, preset=6))
    elif a.out.suffix == ".gz":
        with open(a.out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as g:
            g.write(data)
    else:
        a.out.write_bytes(data)
    report = {
        "version": a.version, "entries": len(entries), "senses": len(senses), "synsets": len(members),
        "synsets_with_ili": len(ili), "distinct_ili": len(set(ili.values())), "synsets_ili_ambiguous": ambiguous, "synsets_sharing_an_ili": shared, "ili_policy": a.ili_policy,
        "sense_relations": sum(len(v) for v in sense_rel.values()),
        "synset_relations": sum(len(v) for v in syn_rel.values()),
        "examples": sum(len(examples(s)) for s in senses),
        "pos": dict(collections.Counter(pos.values()).most_common()),
        "skipped_relations": dict(skipped), "bytes_uncompressed": len(data),
    }
    if a.site_layer:
        layer = {s: ili[syn_id[s]] for s in senses if syn_id[s] in ili}
        a.site_layer.write_text(json.dumps(layer, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    a.out.with_name("cwn-3.0.report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()

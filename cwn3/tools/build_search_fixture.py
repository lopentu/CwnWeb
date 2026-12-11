#!/usr/bin/env python3
"""建出語料查詢頁的示範資料 data/mock/search.json（供 index.html?mock=1 使用）。

用法：
    python build_search_fixture.py --data ../data --out ../data/mock/search.json

回應格式依 cwn-search 的 docs/spec.md（API v1，規格 v0.3 的 Response details）。義項編號與釋義取自本站的底本資料；
用例文字全部是為示範而寫的句子，不是 ASBC 或 SemCor 的原文，計數也只是這些示範句的計數。
兩個語料的用例都經 window() 輸出（左右各至多 12 字，且不重現完整句子），與 API 相同。
只用標準函式庫；輸出是決定性的。
"""
import argparse
import json
from pathlib import Path

DATA_VERSION = "fixture-2026-12-10"

# (sense_id, left, right, pos, prob, genre, medium, year)；左右窗各不超過 12 字
ASBC_DA = [
    ("05229101", "他氣得用拳頭", "了一下桌子，茶杯都翻了", "VC", .91, "小說", "書", 1994),
    ("05229101", "老師拿起板擦", "黑板，要大家安靜", "VC", .84, "散文", "雜誌", 1996),
    ("05229101", "蚊子停在手臂上，他一掌", "下去", "VC", .62, "小說", "書", 1992),
    ("05229102", "那名男子在街上", "人，被警方當場逮捕", "VC", .88, "報導", "報紙", 1997),
    ("05229102", "小時候犯錯，常被父親", "手心", "VC", .79, "散文", "書", 1993),
    ("05229102", "兩名學生因細故互相", "，雙雙掛彩", "VC", .83, "報導", "報紙", 1995),
    ("05229102", "嫌犯坦承曾經", "過被害人，但否認", "VC", .74, "報導", "報紙", 1998),
    ("05229102", "球員在場上", "架，雙方都被判出場", "VC", .52, "報導", "報紙", 1996),
    ("05229126", "那一年他在前線", "了三個月的仗", "VC", .95, "傳記", "書", 1991),
    ("05229126", "兩國若真的", "起來，受害的是百姓", "VC", .86, "評論", "報紙", 1996),
    ("05229131", "下課後我們常到操場", "籃球", "VC", .97, "散文", "雜誌", 1994),
    ("05229131", "他從小就喜歡", "棒球，國中時入選校隊", "VC", .96, "報導", "雜誌", 1997),
    ("05229131", "每週六早上和朋友去", "網球，風雨無阻", "VC", .95, "會話", "視聽媒體", 1998),
    ("05229131", "球隊這一季", "得很辛苦，連輸五場", "VC", .68, "報導", "報紙", 1996),
    ("05229133", "弟弟整個暑假都在家裡", "電動", "VC", .81, "散文", "雜誌", 1995),
    ("05229133", "晚上幾個同事約了", "麻將，一直到半夜", "VC", .77, "小說", "書", 1993),
    ("05229139", "她一分鐘可以", "八十個中文字", "VC", .93, "報導", "雜誌", 1997),
    ("05229139", "報告寫好後請用電腦", "出來再交", "VC", .58, "會話", "視聽媒體", 1998),
    ("05229179", "回到家第一件事就是", "電話給母親", "VB", .98, "散文", "書", 1996),
    ("05229179", "有問題可以直接", "這支專線查詢", "VB", .94, "廣告", "報紙", 1997),
    ("05229179", "他昨晚", "了好幾通電話都沒人接", "VB", .97, "小說", "書", 1995),
    ("05229119", "醫生建議老人家每年", "流感疫苗", "VC", .92, "報導", "報紙", 1998),
    ("05229119", "孩子一看到護士要", "針就哭了起來", "VC", .89, "散文", "雜誌", 1994),
    ("05229176", "出國前一晚才開始", "行李", "VC", .82, "散文", "書", 1995),
    ("05229193", "暑假他在餐廳", "零工，存點學費", "VC", .85, "報導", "雜誌", 1996),
    ("05229121", "校工每天準時", "鐘，提醒學生上課", "VC", .90, "散文", "書", 1992),
    ("052291b8", "百貨公司週年慶全面", "八折", "VC", .96, "廣告", "報紙", 1997),
    ("052291b8", "老闆看我們是熟客，又", "了個折扣", "VC", .88, "會話", "視聽媒體", 1998),
    ("07021701", "", "小就住在這條巷子裡", "P", .81, "小說", "書", 1993),
    ("07021701", "他們", "台北一路開車南下", "P", .76, "小說", "書", 1991),
    ("05229104", "先在碗裡", "兩顆蛋，加少許鹽", "VC", .80, "說明", "書", 1996),
    ("05229154", "不少業者", "著環保的旗號促銷", "VC", .72, "評論", "報紙", 1997),
    ("05229152", "遊行隊伍", "著各色旗幟走上街頭", "VC", .69, "報導", "報紙", 1995),
    ("05229148", "舞台上的燈光", "在她身上", "VC", .75, "小說", "書", 1994),
    ("05229171", "他一連", "了三個噴嚏", "VC", .94, "小說", "書", 1992),
    ("05229172", "坐在公車上就開始", "瞌睡", "VC", .90, "散文", "雜誌", 1996),
    ("05229196", "獵人朝天空", "了一槍", "VC", .67, "小說", "書", 1991),
    ("05229169", "在走廊上和他", "了個照面", "VC", .78, "小說", "書", 1995),
    ("052291c0", "進門記得先跟長輩", "招呼", "VC", .91, "會話", "視聽媒體", 1998),
    ("05229187", "新來的同事很快就和大家", "成一片", "VC", .73, "散文", "雜誌", 1997),
    ("05229111", "小學階段要先把基礎", "好", "VC", .86, "評論", "雜誌", 1996),
    ("05229114", "當年他們一起", "下這片江山", "VC", .70, "評論", "雜誌", 1993),
    ("05229164", "他越想越亂，思緒都", "結了", "VA", .47, "小說", "書", 1994),
    (None, "兩隊", "成平手，比數三比三", "VJ", None, "報導", "報紙", 1996),
    (None, "這筆帳不知該從何", "起", "VJ", None, "評論", "雜誌", 1995),
]

ASBC_CP = [
    ("RP:organization", "", "今年營收成長兩成", .86, "報導", "報紙", 1998),
    ("RP:organization", "據了解，", "已決定在南部增設據點", .83, "報導", "報紙", 1997),
    ("RP:organization", "他擔任", "企劃部經理多年", .79, "報導", "雜誌", 1996),
    ("RP:organization", "雜誌社與", "合辦了一系列講座", .74, "報導", "雜誌", 1995),
    ("RP:organization", "董事長表示，", "未來將持續推廣閱讀", .90, "報導", "報紙", 1998),
    ("RP:location", "週末下午我常到", "看書，一待就是一下午", .81, "散文", "雜誌", 1996),
    ("RP:location", "約好六點在", "門口碰面", .92, "小說", "書", 1997),
    ("RP:location", "新開的", "裡有一間咖啡店", .66, "散文", "雜誌", 1998),
    ("RP:location", "從", "出來後，我們沿著河堤", .71, "小說", "書", 1995),
]

# SemCor：人工標記。SemCor 收有 ASBC 的句子，所以和 ASBC 一樣經 window() 輸出。
SEMCOR_DA = [
    ("05229131", "每天放學後，他都會和同學在學校的球場", "一個小時的籃球才回家。", "VC"),
    ("05229131", "我", "網球已經十年了，最近膝蓋不太舒服。", "VC"),
    ("05229179", "如果明天下雨，我會先", "電話通知大家改期。", "VB"),
    ("05229179", "她每個星期都會", "電話回家，跟媽媽聊聊近況。", "VB"),
    ("05229102", "那個孩子在學校被同學", "了，回家後一句話也不說。", "VC"),
    ("05229101", "他生氣地", "了桌子一下，大家都嚇了一跳。", "VC"),
    ("05229139", "這份報告我已經", "好了，等一下寄給你。", "VC"),
    ("05229119", "流感季節快到了，很多人都去", "預防針。", "VC"),
    ("052291b8", "這家店的衣服今天全部", "七折，所以排隊的人很多。", "VC"),
    ("05229126", "爺爺年輕的時候", "過仗，常常跟我們講當年的事。", "VC"),
    ("05229133", "週末晚上我們幾個朋友常常一起", "牌。", "VC"),
    ("05229193", "他一邊讀書一邊", "零工，日子過得很辛苦。", "VC"),
    (None, "兩個人在公園裡", "太極拳，動作很慢。", "VC"),
    (None, "這件事從頭到尾都是他在", "點。", "VC"),
]

COLLOCATES = {
    "05229131": [("籃球", 4), ("棒球", 3), ("網球", 3), ("球", 2), ("去", 2), ("一起", 2),
                 ("我們", 1), ("比賽", 1), ("喜歡", 1), ("操場", 1)],
    "05229179": [("電話", 6), ("給", 2), ("回家", 2), ("通", 1), ("直接", 1), ("專線", 1),
                 ("母親", 1), ("沒", 1), ("先", 1), ("通知", 1)],
    "05229102": [("人", 2), ("被", 2), ("互相", 1), ("手心", 1), ("父親", 1), ("掛彩", 1),
                 ("嫌犯", 1), ("警方", 1), ("架", 1), ("同學", 1)],
}

# 語意搜尋示範結果：(form, sense_id, score, kind)；文字取自底本
SEMANTIC = [
    ("打", "05229101", .834, "definition"), ("敲", "03033901", .812, "definition"),
    ("擊", "07043401", .801, "definition"), ("捶", "09103201", .774, "example"),
    ("撞", "03058601", .712, "definition"), ("碰", "06539301", .683, "definition"),
    ("打", "05229107", .661, "definition"), ("揍", "09102901", .642, "example"),
    ("打", "05229123", .611, "example"), ("拍", "06716901", .553, "definition"),
]

GENRES = [("報導", 412310), ("評論", 98421), ("小說", 140882), ("散文", 120554), ("會話", 30212),
          ("廣告", 18233), ("說明", 25190), ("傳記", 21044), ("演講", 9013)]
MEDIA = [("報紙", 380221), ("雜誌", 301009), ("書", 240117), ("視聽媒體", 48220), ("其他", 6292)]


CONTEXT_CHARS = 12


def window(left: str, hit: str, right: str) -> tuple[str, str, str]:
    """與 cwn-search backend 的 kwic.window 相同：左右各至多 12 字；若窗會涵蓋整句，
    只留靠近命中詞的一半上下文，使任何一列都不重現完整句子。示範句視為完整句子。"""
    n = CONTEXT_CHARS
    whole = len(left) <= n and len(right) <= n
    left, right = (left[-n:] if len(left) > n else left), right[:n]
    if whole and (left or right):
        budget = (len(left) + len(right)) // 2
        keep_left = min(len(left), (budget + 1) // 2)
        keep_right = min(len(right), budget - keep_left)
        keep_left = min(len(left), budget - keep_right)
        left, right = left[len(left) - keep_left:], right[:keep_right]
    return left, hit, right


def load_entry(data: Path, form: str):
    ix = json.loads((data / "index/forms.json").read_text())
    forms, width = ix["forms"], len(str(ix.get("shards", 64) - 1))
    shard = json.loads((data / f"lemma/{str(forms[form]).zfill(width)}.json").read_text())
    return shard["entries"][form]


def sense_pos(r):
    return list(r.get("pos", []))


def examples(r):
    return r.get("examples") or [x for f in r.get("facets", []) for x in f.get("examples", [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).resolve().parent.parent / "data"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    data = Path(a.data)
    out = Path(a.out) if a.out else data / "mock/search.json"

    conc = {"asbc": [], "semcor": []}
    for i, (sid, l, r, pos, p, g, m, y) in enumerate(ASBC_DA):
        l, _, r = window(l, "打", r)
        conc["asbc"].append({"corpus": "asbc", "sent_id": f"asbc_fx_001:9{i + 1:05d}:1", "left": l, "hit": "打",
                             "right": r, "sense_id": sid, "prob": p, "is_rp": False, "pos": pos,
                             "meta": {"genre": g, "medium": m, "year": y}})
    for i, (sid, l, r, p, g, m, y) in enumerate(ASBC_CP):
        l, _, r = window(l, "誠品", r)
        conc["asbc"].append({"corpus": "asbc", "sent_id": f"asbc_fx_002:9{i + 1:05d}:1", "left": l, "hit": "誠品",
                             "right": r, "sense_id": sid, "prob": p, "is_rp": True, "pos": "Nb",
                             "meta": {"genre": g, "medium": m, "year": y}})
    for i, (sid, l, r, pos) in enumerate(SEMCOR_DA):
        l, _, r = window(l, "打", r)
        conc["semcor"].append({"corpus": "semcor", "sent_id": f"semcor:FX_{i + 1:06d}-1", "left": l, "hit": "打",
                               "right": r, "sense_id": sid, "prob": None, "is_rp": False, "pos": pos,
                               "meta": {"genre": None, "medium": None, "year": None}})

    def counts(form):
        c = {}
        for corpus, rows in conc.items():
            for row in rows:
                if row["hit"] == form and row["sense_id"]:
                    c.setdefault(row["sense_id"], {}).setdefault(corpus, []).append(row["prob"])
        return c

    words, senses = {}, {}
    for form in ("打", "誠品"):
        c = counts(form)
        ss = []
        try:
            entry = load_entry(data, form)
        except KeyError:
            entry = []
        for r in entry:
            cc = c.get(r["id"], {})
            asbc = cc.get("asbc", [])
            item = {"sense_id": r["id"], "pos": sense_pos(r), "definition": r["def"],
                    "counts": {"asbc": len(asbc), "semcor": len(cc.get("semcor", []))},
                    "mean_prob": {"asbc": round(sum(asbc) / len(asbc), 3) if asbc else None}}
            ss.append(item)
            if asbc or cc.get("semcor"):
                senses[r["id"]] = {"sense_id": r["id"], "form": form, "lemma": r.get("lemma", r["id"][:6]),
                                   "pos": item["pos"],
                                   "definition": r["def"], "counts": item["counts"],
                                   "mean_prob": item["mean_prob"],
                                   "collocates": [{"word": w, "count": n} for w, n in
                                                  sorted(COLLOCATES.get(r["id"], []), key=lambda x: (-x[1], x[0]))]}
        rp = {}
        for k, v in c.items():
            if k.startswith("RP:"):
                rp[k[3:]] = len(v.get("asbc", []))
        untagged = sum(1 for row in conc["asbc"] if row["hit"] == form and not row["sense_id"])
        pos_counts = {}
        for corpus, rows in conc.items():
            pc = {}
            for row in rows:
                if row["hit"] == form:
                    pc[row["pos"]] = pc.get(row["pos"], 0) + 1
            pos_counts[corpus] = [{"pos": k, "count": n} for k, n in sorted(pc.items(), key=lambda x: (-x[1], x[0]))]
        words[form] = {"form": form, "senses": ss,
                       "rp": [{"type": t, "count": n} for t, n in sorted(rp.items(), key=lambda x: -x[1])],
                       "untagged": {"asbc": untagged}, "pos_counts": pos_counts}

    # 語意搜尋結果中的其他詞：CWN 有義項、示範語料中沒有用例（/word 仍回應，計數為 0）
    for form in sorted({f for f, *_ in SEMANTIC} - set(words)):
        words[form] = {"form": form, "senses": [
            {"sense_id": r["id"], "pos": sense_pos(r), "definition": r["def"],
             "counts": {"asbc": 0, "semcor": 0}, "mean_prob": {"asbc": None}} for r in load_entry(data, form)],
            "rp": [], "untagged": {"asbc": 0}, "pos_counts": {"asbc": [], "semcor": []}}

    sem = []
    for form, sid, score, kind in SEMANTIC:
        r = next(x for x in load_entry(data, form) if x["id"] == sid)
        text = r["def"] if kind == "definition" else examples(r)[0]
        sem.append({"sense_id": sid, "form": form, "pos": sense_pos(r), "definition": r["def"],
                    "score": score, "matched": {"kind": kind, "text": text}})

    fx = {
        "_note": "Fixture for cwn3/index.html?mock=1. Sense IDs and definitions come from CWN v.2022.08.01; "
                 "all corpus text and counts are invented for the demo and are not ASBC or SemCor data.",
        "health": {"status": "ok", "data_version": DATA_VERSION},
        "stats": {"data_version": DATA_VERSION,
                  "asbc": {"sentences": 120000, "tokens": 960000, "tagged_tokens": 610000, "rp_tokens": 29000},
                  "semcor": {"sentences": 3000, "tokens": 30000, "tagged_tokens": 3300, "rp_tokens": 0}},
        "facets": {"genre": [{"value": v, "count": n} for v, n in GENRES],
                   "medium": [{"value": v, "count": n} for v, n in MEDIA]},
        "word": words, "sense": senses, "concordance": conc, "semantic": sem,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(fx, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

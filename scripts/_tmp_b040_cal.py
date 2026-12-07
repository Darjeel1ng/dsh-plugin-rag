import json
cards = json.load(open("data/phase3c/calibration/cal_001.json", encoding="utf-8"))
print(type(cards), list(cards)[:5] if isinstance(cards, dict) else len(cards))
if isinstance(cards, dict):
    print(json.dumps({k:(v if not isinstance(v,(list,dict)) else f"<{type(v).__name__} len={len(v)}>") for k,v in cards.items()}, ensure_ascii=False)[:1000])
    cs = cards.get("cards") or []
    print("n cards", len(cs))
    if cs:
        print(json.dumps({k:(v if not isinstance(v,(list,dict)) else f"<{type(v).__name__}>") for k,v in cs[0].items()}, ensure_ascii=False)[:800])
for p in ["data/phase3c/calibration/out/cal_001_A.jsonl","data/phase3c/calibration/out/cal_001_B.jsonl"]:
    print("=====", p)
    with open(p, encoding="utf-8") as f:
        for i,line in enumerate(f):
            r=json.loads(line)
            print(r.get("pair_id"), r.get("label"), "|", (r.get("rationale") or "")[:110].replace("\n"," "))
            if i>=5: break

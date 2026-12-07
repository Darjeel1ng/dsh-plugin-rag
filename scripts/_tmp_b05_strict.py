import json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import phase4_test_en_lib as L

DRAFT = os.path.join(L.OUT_DIR, "adjudication_drafts", "batch_05.json")

def norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip()

def expand(raw):
    out = []
    for part in re.split(r"[,，、]\s*", raw or ""):
        part = part.strip()
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo <= hi and hi - lo <= 20:
                out.extend(range(lo, hi + 1))
        elif part.isdigit():
            out.append(int(part))
    return sorted(set(out))

rub = {r["query_id"]: r for r in L.load_rubric()}
payload = json.load(open(DRAFT, "r", encoding="utf-8"))
bad = 0
for row in payload:
    qid = row["query_id"]
    rec = json.load(open(os.path.join(L.RECORD_DIR, f"{qid}.json"), "r", encoding="utf-8"))
    ans = norm(rec.get("answer"))
    blocks = rec.get("evidence") or []
    bycite = {b["cite"]: b for b in blocks}
    print("-" * 10, qid)
    for d in row["facts"]:
        if d["expressed"]:
            s = norm(d["answer_sentence"])
            if s not in ans:
                bad += 1
                print("  !! sentence missing:", d["fact_id"])
        if d["citation_supports"]:
            cited = sorted({n for mm in re.finditer(r"\[([0-9][0-9,\s\-–]*)", d["answer_sentence"])
                            for n in expand(mm.group(1))})
            reviewer = sorted(set(d["cited_numbers"]))
            if cited != reviewer:
                bad += 1
                print("  !! cited numbers mismatch", d["fact_id"], "derived", cited, "reviewer", reviewer)
            ex = norm(d["cited_excerpt"])
            hit = [n for n in reviewer if n in bycite and ex in norm(bycite[n]["quote"])]
            if not hit:
                bad += 1
                print("  !! excerpt not in cited block", d["fact_id"], reviewer)
            else:
                print("  ok %s cite=%s repo=%s excerpt_len=%d" % (d["fact_id"], hit, bycite[hit[0]]["repo"], len(ex)))
            if d.get("candidate_repo") and hit:
                if bycite[hit[0]]["repo"] != d["candidate_repo"]:
                    bad += 1
                    print("  !! candidate_repo != cited repo")
        else:
            print("  -- %s expressed=%s citation=%s cited=%s" % (d["fact_id"], d["expressed"], d["citation_supports"], d["cited_numbers"]))
    for e in row["extra_claims"]:
        if norm(e["sentence"]) not in ans:
            bad += 1
            print("  !! extra claim not verbatim")
print("\nSTRICT_PROBLEMS", bad)

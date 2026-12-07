import json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import phase4_test_en_lib as L

qids = ["q-plugin_developer-005","q-plugin_developer-007","q-plugin_developer-009",
        "q-plugin_developer-010","q-plugin_developer-014","q-plugin_developer-016",
        "q-plugin_developer-017","q-plugin_developer-021","q-plugin_developer-022",
        "q-plugin_developer-023","q-plugin_developer-024","q-plugin_developer-025"]

def norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip()

for qid in qids:
    rec = json.load(open(os.path.join(L.RECORD_DIR, f"{qid}.json"), "r", encoding="utf-8"))
    a = norm(rec.get("answer"))
    print("="*15, qid)
    print("NONASCII:", sorted({c for c in a if ord(c) > 127}))
    print(repr(a))
    print()

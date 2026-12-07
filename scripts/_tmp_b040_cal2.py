import json
cards = json.load(open("data/phase3c/calibration/cal_001.json", encoding="utf-8"))["cards"]
A = {json.loads(l)["pair_id"]: json.loads(l) for l in open("data/phase3c/calibration/out/cal_001_A.jsonl", encoding="utf-8")}
B = {json.loads(l)["pair_id"]: json.loads(l) for l in open("data/phase3c/calibration/out/cal_001_B.jsonl", encoding="utf-8")}
out=[]
for c in cards:
    pid=c["pair_id"]; a=A.get(pid,{}); b=B.get(pid,{})
    out.append(f"\n### {pid}\nQUERY: {c['query']}\nREPO: {c['repo']} | desc: {c.get('repo_description')}\nA={a.get('label')} :: {(a.get('rationale') or '')[:400]}\nB={b.get('label')} :: {(b.get('rationale') or '')[:400]}\n")
open("data/phase3c/tmp/b040_cal_summary.txt","w",encoding="utf-8").write("".join(out))
print("ok")

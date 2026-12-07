import glob, json, collections, os
cnt=collections.Counter(); per=[]; total=0
for p in sorted(glob.glob("data/phase3c/out/batch_*.jsonl")):
    c=collections.Counter()
    for line in open(p,encoding="utf-8"):
        line=line.strip()
        if not line: continue
        r=json.loads(line); c[r.get("label")]+=1; cnt[r.get("label")]+=1; total+=1
    per.append((os.path.basename(p), dict(c), sum(c.values())))
print("total records", total, dict(cnt), "files", len(per))
for name,c,n in per:
    print(name, n, c)

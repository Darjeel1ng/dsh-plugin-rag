import sys, os, re
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import content_store as cs
con = cs.connect()
out=[]
q = ["SELECT full_name, readme FROM repos WHERE readme LIKE '%relayKey%'",
     "SELECT full_name, readme FROM repos WHERE readme LIKE '%RELAY_KEY%'",
     "SELECT full_name, readme FROM repos WHERE full_name LIKE '%douyin%' AND readme LIKE '%relay%'"]
for sql in q:
    out.append("### "+sql+"\n")
    for r in con.execute(sql):
        out.append(f"  {r['full_name']}\n")
# look at the 3 repositories literally named dsh-douyin: do they have profile patch row + relay key env?
for name in ["AnacondaKC/dsh-douyin","canadaeee/dsh-douyin","JianHeShui/dsh-douyin"]:
    row = cs.get_repo(name, con)
    readme = (row or {}).get("readme") or ""
    out.append(f"\n===== {name} ({len(readme)} chars)\n")
    for t in ["relay","Relay","RELAY","cordis.patch","profile","env","id: dsh-douyin","dsh-douyin row","key"]:
        idxs=[m.start() for m in re.finditer(re.escape(t), readme)]
        out.append(f"--- {t!r}: {len(idxs)}\n")
        for i in idxs[:2]:
            s=max(0,i-120); e=min(len(readme),i+200)
            out.append("   ..."+readme[s:e].replace("\n"," ")+"...\n")
open("data/phase3c/tmp/b040_douyin_seeds.txt","w",encoding="utf-8").write("".join(out))
con.close(); print("ok")

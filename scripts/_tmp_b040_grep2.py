import sys, os, re
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import content_store as cs
con = cs.connect()
out=[]
for repo, terms in [("ckanner/dsh-plugin-chatgpt", ["service","Service","git","clone","pnpm","bundle","profile","ctx.","credential","dependency","peer"]),
                    ("jiangliuhong/dsh-gpt-oauth", ["git clone","dsh-login-chatgpt","service","profile","pnpm","bundle","service","env"])]:
    row = cs.get_repo(repo, con)
    readme = (row or {}).get("readme") or ""
    out.append(f"##### {repo} {len(readme)} chars\n")
    for t in terms:
        idxs=[m.start() for m in re.finditer(re.escape(t), readme)]
        out.append(f"--- {t!r}: {len(idxs)}\n")
        for i in idxs[:4]:
            s=max(0,i-100); e=min(len(readme),i+160)
            out.append("   ..."+readme[s:e].replace("\n"," ")+"...\n")
open(os.path.join("data","phase3c","tmp","b040_grep2.txt"),"w",encoding="utf-8").write("".join(out))
con.close()
print("ok")

import sqlite3, json, re, os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import content_store as cs

repos = [
 "dingyi222666/dsh-focus-chat",
 "ChuanTianML/dsh-chat-tidy",
 "EYADAGHARIRE/dsh-plugin-delete-chat",
 "ttmouse/dsh-chat-history",
 "MarkJun236/DSH-chat",
 "Tim-ReJet/dsh-plugin-durable-subagent",
 "ckanner/dsh-plugin-chatgpt",
 "cpsGGG/dsh-task-board",
 "chenhw7/dsh-memory",
 "ccneedb/dsh-information-environment-governance",
 "winditer/dsh-temp-chat",
 "keenableai/dsh-keenable",
 "nicecx/dsh-relay",
 "WU079/dsh-douyin-subagent",
 "naletko/dsh-image-studio",
 "FablerTan/dsh-qq-relay",
 "MoruTeaven/dsh-key-panel",
 "lyuwen/dsh-agent-relay",
 "SunNull/dsh-relay",
 "Wang-Chuming/dsh-work-review",
 "Pasumao/dsh-plugin-image-tools",
 "dsh-plugins/dsh-auxiliary",
 "wgrbiss-spec/dsh-colar-imagem-deepseek-harness",
 "JeffTsuiCUG/dsh-connect-minimaxcode",
]
con = cs.connect()
terms = ["maxInlineBytes","allowedOrigins","git clone","login-chatgpt","dsh-douyin","DSH_DOUYIN","relay","Relay","context menu","upload","generated"]
out=[]
for r in repos:
    row = cs.get_repo(r, con)
    if not row:
        out.append(f"=== {r}: MISSING\n"); continue
    readme = row["readme"] or ""
    out.append(f"\n===== {r} ({len(readme)} chars) desc={row.get('description')!r}\n")
    for t in terms:
        idxs=[m.start() for m in re.finditer(re.escape(t), readme)]
        if idxs:
            out.append(f"--- term {t!r}: {len(idxs)} hits\n")
            for i in idxs[:3]:
                s=max(0,i-90); e=min(len(readme),i+140)
                out.append("   ..."+readme[s:e].replace("\n"," ")+"...\n")
open(os.path.join("data","phase3c","tmp","batch_040_scan.txt"),"w",encoding="utf-8").write("".join(out))
print("wrote", len(out))
con.close()

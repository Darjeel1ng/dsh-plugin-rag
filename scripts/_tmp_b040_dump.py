import sys, os, textwrap
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import content_store as cs
repos = sys.argv[1:]
con = cs.connect()
out=[]
for r in repos:
    row = cs.get_repo(r, con)
    if not row:
        out.append(f"### MISSING {r}\n"); continue
    out.append(f"\n\n########## {r}  ({len(row.get('readme') or '')} chars)\n")
    for s in cs.repo_sections(r, con):
        c = cs.get_chunk(s["chunk_id"], con)
        out.append(f"\n\n===== CHUNK {s['chunk_id']} | {s['heading_path']}\n")
        txt = (c or {}).get("text") or ""
        for line in txt.split("\n"):
            if len(line) <= 160:
                out.append(line+"\n")
            else:
                out.append("\n".join(textwrap.wrap(line, 160, break_long_words=False))+"\n")
open(os.path.join("data","phase3c","tmp","b040_dump.txt"),"w",encoding="utf-8").write("".join(out))
print("ok")

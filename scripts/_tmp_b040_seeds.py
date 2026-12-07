import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import content_store as cs
con = cs.connect()
print("== repos with douyin in name ==")
for r in con.execute("SELECT full_name, description FROM repos WHERE full_name LIKE '%douyin%'"):
    print(r["full_name"], "|", (r["description"] or "")[:120])
print("== maxInlineBytes in readme ==")
for r in con.execute("SELECT full_name FROM repos WHERE readme LIKE '%maxInlineBytes%'"):
    print(r["full_name"])
print("== allowedOrigins in readme (limit 15) ==")
n=0
for r in con.execute("SELECT full_name FROM repos WHERE readme LIKE '%allowedOrigins%'"):
    print(r["full_name"]); n+=1
    if n>=15: break
print("== image-context-menu repos ==")
for r in con.execute("SELECT full_name FROM repos WHERE full_name LIKE '%image-context%' OR readme LIKE '%dsh-image-context-menu%' LIMIT 10"):
    print(r["full_name"])
print("== login-chatgpt repos ==")
for r in con.execute("SELECT full_name FROM repos WHERE full_name LIKE '%login-chatgpt%' OR readme LIKE '%dsh-login-chatgpt%' LIMIT 10"):
    print(r["full_name"])
con.close()

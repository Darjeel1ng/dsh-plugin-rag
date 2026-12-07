import os, sys, json
sys.path.insert(0, os.path.join("scripts"))
import content_store as cs
con = cs.connect()
pairs = {
 "whaoran1018-cmd/dsh-plugin-weather": ["doiiarx","shenmy","wttr","weather_query","weather_history","renamed","formerly","fork of"],
 "Vmarcelo49/dsh-local-models": ["dzqjoker","local-trim","local-model ","dsh-plugin-local-model","renamed","formerly","fork of"],
 "svgop/dsh-rich-questions": ["dsh-question","dsh-survey","tech-stack","proactive","queue_user_question","renamed","formerly","fork of","insight","diagram"],
 "xiaoyanzi191/dsh-premium-themes": ["monokai","terminal-theme","wnanbei","trespass","renamed","formerly","fork of"],
}
for repo, toks in pairs.items():
    r = cs.get_repo(repo, con)
    t = (r["readme"] or "")
    low = t.lower()
    print("="*80)
    print(repo, len(t))
    for tok in toks:
        n = low.count(tok.lower())
        print(f"  {tok!r}: {n}")
        if n:
            i = low.find(tok.lower())
            print("      ...", repr(t[max(0,i-120):i+160]))
con.close()

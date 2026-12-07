#!/usr/bin/env python3
"""Temp helper for rev_007 review: dump sections + heads, grep for target names."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs

OUT = os.path.join("data", "phase3c", "revision", "out", "_tmp_rev007_dump.txt")

TARGETS = {
    "q-technical_power_user-031": ("whaoran1018-cmd/dsh-plugin-weather",
                                   ["whaoran", "dsh-plugin-weather"]),
    "q-technical_power_user-032": ("Vmarcelo49/dsh-local-models",
                                   ["Vmarcelo", "dsh-local-models"]),
    "q-technical_power_user-033": ("svgop/dsh-rich-questions",
                                   ["svgop", "dsh-rich-questions", "rich-questions"]),
    "q-troubleshooting-026": ("xiaoyanzi191/dsh-premium-themes",
                              ["xiaoyanzi", "dsh-premium-themes", "premium-themes"]),
}

CANDIDATES = [
    ("q-technical_power_user-031", "DoiiarX/dsh-weather-plugin"),
    ("q-technical_power_user-031", "shenmy-git/dsh-weather-plugin"),
    ("q-technical_power_user-032", "DZQJOKER/dsh-plugin-local-model"),
    ("q-technical_power_user-032", "Leonlee114514/dsh-local-trim"),
    ("q-technical_power_user-033", "1234ab484/dsh-question"),
    ("q-technical_power_user-033", "GUOZIJAN/dsh-tech-stack-survey"),
    ("q-technical_power_user-033", "jinhuang712/dsh-survey"),
    ("q-technical_power_user-033", "vb2250158/dsh-proactive-questioning"),
    ("q-troubleshooting-026", "trespassmk/dsh-monokai-pro"),
    ("q-troubleshooting-026", "wnanbei/dsh-terminal-theme"),
]

con = cs.connect()
lines = []
w = lines.append

for qid, repo in CANDIDATES:
    target, tokens = TARGETS[qid]
    r = cs.get_repo(repo, con)
    w("=" * 100)
    w(f"PAIR {qid}__{repo.replace('/', '_')}")
    w(f"repo={repo}  target={target}")
    if not r:
        w("  MISSING REPO")
        continue
    readme = r["readme"] or ""
    low = readme.lower()
    hits = {t: low.count(t.lower()) for t in tokens}
    w(f"  description={r['description']!r}  language={r['language']}  chars={len(readme)}")
    w(f"  TARGET-TOKEN HITS: {hits}")
    for t in tokens:
        idx = low.find(t.lower())
        if idx >= 0:
            w(f"    -> {t} @ {idx}: {readme[max(0, idx-160):idx+240]!r}")
    w("  --- SECTIONS ---")
    for s in cs.repo_sections(repo, con):
        w(f"  {s['chunk_id']}  [{s['heading_path']}]  chars={s['chars']}")
        w(f"      preview: {s['preview']!r}")
    w("  --- HEAD 2200 ---")
    w(readme[:2200])
    w("")

w("#" * 100)
w("# TARGETS")
for qid, (target, _t) in TARGETS.items():
    r = cs.get_repo(target, con)
    w("=" * 100)
    w(f"TARGET {target}  qid={qid}")
    if not r:
        w("  MISSING")
        continue
    readme = r["readme"] or ""
    w(f"  description={r['description']!r}  language={r['language']}  chars={len(readme)}")
    for s in cs.repo_sections(target, con):
        w(f"  {s['chunk_id']}  [{s['heading_path']}]  chars={s['chars']}")
        w(f"      preview: {s['preview']!r}")
    w("  --- HEAD 2600 ---")
    w(readme[:2600])
    w("")

con.close()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print(f"wrote {OUT} ({len(lines)} lines)")

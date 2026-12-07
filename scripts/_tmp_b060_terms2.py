import json, sys, os, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
con = content_store.connect()
readmes = {}
for c in batch['cards']:
    if c['repo'] not in readmes:
        r = content_store.get_repo(c['repo'], con)
        readmes[c['repo']] = r['readme'] if r else ''

Q = {
 'q-web_profile-014': ['note', 'reason', 'browser', 'localStorage', '0.2.2', 'next step', 'attach'],
 'q-web_profile-016': ['lockfile', 'lock file', 'drift', 'reviewed', 'exit code', 'dry-run', 'check', 'plan'],
 'q-web_profile-017': ['six-field', '6-field', 'six field', 'when_idle', 'whenidle', 'when idle', 'beijing', 'peak', 'x-dsh-scheduled-tasks', 'header', 'second'],
}
out = []
for c in batch['cards']:
    qid = c['query_id']
    readme = readmes[c['repo']]
    out.append('\n' + '=' * 84)
    out.append(f"{c['pair_id']} :: chars={len(readme)}")
    for term in Q[qid]:
        low = readme.lower()
        idx = 0; hits = []
        while True:
            j = low.find(term, idx)
            if j < 0: break
            hits.append(j); idx = j + 1
        if not hits: continue
        out.append(f"  [{term}] x{len(hits)}")
        for j in hits[:8]:
            s = max(0, j - 90); e = min(len(readme), j + 140)
            snip = readme[s:e].replace('\n', ' ')
            out.append(f"    @{j}: ...{snip}...")
open('data/phase3c/_tmp_b060_terms2.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('ok', len(out))

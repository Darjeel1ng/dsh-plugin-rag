import json, sqlite3, sys, os, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
con = content_store.connect()

# map repo -> list of (chunk_id, heading_path, text)
repo_chunks = {}
for c in batch['cards']:
    repo = c['repo']
    if repo in repo_chunks:
        continue
    secs = content_store.repo_sections(repo, con)
    rows = []
    for s in secs:
        full = content_store.get_chunk(s['chunk_id'], con)
        rows.append((s['chunk_id'], s['heading_path'], full['text']))
    repo_chunks[repo] = rows

terms = ['lockfile', 'lock file', 'drift', 'when_idle', 'whenIdle', 'when idle', 'Beijing', 'peak', 'X-DSH-Scheduled-Tasks', 'six-field', '6-field', 'six field', 'header', 'exit code', 'localStorage', 'browser only', 'this browser', '0.2.2', 'plan', 'apply', 'check']
out = []
for c in batch['cards']:
    repo = c['repo']
    out.append('\n' + '#' * 90)
    out.append(f"{c['pair_id']} :: {repo} :: query={c['query_id']} :: readme_chars={c['readme_chars']}")
    # full README length check
    r = content_store.get_repo(repo, con)
    readme = r['readme'] if r else ''
    out.append(f"full_readme_chars={len(readme)}")
    for term in terms:
        hits = []
        low = readme.lower()
        idx = 0
        while True:
            j = low.find(term.lower(), idx)
            if j < 0:
                break
            hits.append(j)
            idx = j + 1
        if hits:
            out.append(f"  TERM {term!r}: {len(hits)} hits")
            for j in hits[:6]:
                s = max(0, j - 100); e = min(len(readme), j + 160)
                snip = readme[s:e].replace('\n', ' ')
                out.append(f"    @{j}: ...{snip}...")
open('data/phase3c/_tmp_b060_terms.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('ok')

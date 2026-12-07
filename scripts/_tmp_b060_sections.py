import json, sqlite3, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
repos = [c['repo'] for c in batch['cards']]
con = content_store.connect()
idx = {}
for repo in repos:
    secs = content_store.repo_sections(repo, con)
    idx[repo] = [{'chunk_id': s['chunk_id'], 'heading_path': s['heading_path'], 'chars': s['chars']} for s in secs]
json.dump(idx, open('data/phase3c/_tmp_b060_sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('repos', len(idx), 'total sections', sum(len(v) for v in idx.values()))

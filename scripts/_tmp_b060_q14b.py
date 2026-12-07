import json, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
con = content_store.connect()
cards = [c for c in batch['cards'] if c['query_id'] == 'q-web_profile-014']
terms = ['localstorage', 'sessionstorage', 'browser only', 'this browser', 'in the browser', 'browser-side', 'client-side', 'stored in the browser', 'override', 'your reason', 'add a note', 'free-text', 'free text']
out = []
for c in cards:
    repo = c['repo']
    readme = content_store.get_repo(repo, con)['readme']
    out.append('\n' + '#' * 80)
    out.append(f'{repo} {len(readme)}')
    low = readme.lower()
    for t in terms:
        idx = 0
        hits = []
        while True:
            j = low.find(t, idx)
            if j < 0:
                break
            hits.append(j)
            idx = j + 1
        if not hits:
            continue
        out.append(f'  [{t}] x{len(hits)}')
        for j in hits[:5]:
            s = max(0, j - 120)
            e = min(len(readme), j + 200)
            out.append('    ...' + readme[s:e].replace('\n', ' ') + '...')
open('data/phase3c/_tmp_b060_q14.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('written', len(out))

import json, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
con = content_store.connect()
cards = [c for c in batch['cards'] if c['query_id'] == 'q-web_profile-014']
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
terms = ['localstorage', 'sessionstorage', 'browser only', 'this browser', 'in the browser', 'browser-side', 'client-side', 'stored in the browser', 'override', 'note: ', 'your reason', 'a note', 'add a note', 'reason field', 'free-text', 'free text']
for c in cards:
    repo = c['repo']
    readme = content_store.get_repo(repo, con)['readme']
    print('\n' + '#' * 80)
    print(repo, len(readme))
    low = readme.lower()
    for t in terms:
        idx = 0
        hits = []
        while True:
            j = low.find(t, idx)
            if j < 0: break
            hits.append(j); idx = j + 1
        if not hits: continue
        print(f'  [{t}] x{len(hits)}')
        for j in hits[:5]:
            s = max(0, j - 120); e = min(len(readme), j + 200)
            print('    ...' + readme[s:e].replace('\n', ' ') + '...')

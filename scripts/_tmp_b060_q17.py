import json, sys, os, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

con = content_store.connect()
repos = ['squirrel20/dsh-cron', 'StarChen-Cycler/dsh-ctl', 'AlexZhou19871030/dsh-cron-scheduler', 'Mappedinfo/dsh-cron-scheduler', 'AmeliaCai67/dsh-cron', 'peng-huiyang/cronjob-dsh-plugin']
terms = ['cron', 'idle', 'peak', 'header', 'token', 'auth', 'origin', 'five', '5-field', '6-field', 'six', 'second', 'minute', 'timezone', 'time zone']
out = []
for repo in repos:
    readme = content_store.get_repo(repo, con)['readme']
    out.append('\n' + '#' * 80)
    out.append(f'{repo} {len(readme)}')
    low = readme.lower()
    for t in terms:
        idx = 0; hits = []
        while True:
            j = low.find(t, idx)
            if j < 0: break
            hits.append(j); idx = j + 1
        if not hits: continue
        out.append(f'  [{t}] x{len(hits)}')
        shown = 0
        for j in hits:
            s = max(0, j - 110); e = min(len(readme), j + 180)
            snip = readme[s:e].replace('\n', ' ')
            out.append('    ...' + snip + '...')
            shown += 1
            if shown >= 4: break
open('data/phase3c/_tmp_b060_q17.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('written', len(out))

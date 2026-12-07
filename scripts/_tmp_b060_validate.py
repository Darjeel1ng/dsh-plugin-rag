import json, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phase3c_judging as pj
import content_store as cs

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
batch = json.load(open(os.path.join(BASE, 'data/phase3c/batches/batch_060.json'), encoding='utf-8'))
cards = {c['pair_id']: c for c in batch['cards']}
con = cs.connect()

lines = open(os.path.join(BASE, 'data/phase3c/out/batch_060.jsonl'), encoding='utf-8').read().splitlines()
print('lines:', len(lines), 'nonempty:', sum(1 for x in lines if x.strip()))
assert len([x for x in lines if x.strip()]) == 24
seen = set()
ok_n = 0
for ln in lines:
    rec = json.loads(ln)
    pid = rec['pair_id']
    assert pid not in seen, pid
    seen.add(pid)
    card = cards[pid]
    ok, why = pj._validate(rec, card)
    assert ok, (pid, why)
    readme = (cs.get_repo(card['repo'], con) or {}).get('readme') or ''
    for ev in rec['evidence']:
        crow = cs.get_chunk(ev['chunk_id'], con)
        assert crow is not None, ev['chunk_id']
        assert crow['repo'] == card['repo'], (pid, crow['repo'])
        assert ev['heading_path'] == crow['heading_path'], (pid, ev['heading_path'], crow['heading_path'])
        res = pj.verify_quote(ev['quote'], readme, crow['text'])
        assert res['ok'], (pid, res)
    ok_n += 1
assert seen == set(cards), set(cards) - seen
print('validated', ok_n, 'records; all quotes/chunks/headings OK')
print('schema keys:', sorted(json.loads(lines[0]).keys()))

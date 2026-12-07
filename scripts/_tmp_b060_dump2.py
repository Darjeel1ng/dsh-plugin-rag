import json, sys

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
cards = batch['cards']
from collections import OrderedDict
groups = OrderedDict()
for i, c in enumerate(cards):
    groups.setdefault(c['query_id'], []).append((i, c))

out = []
out.append(f"batch_id={batch['batch_id']} schema={batch['schema']} rubric={batch['rubric_version']} n={batch['n_cards']}")
for qid, items in groups.items():
    out.append('\n' + '#' * 100)
    out.append(f"QUERY {qid}: {items[0][1]['query']}")
    out.append(f"task_type={items[0][1]['task_type']} subtype={items[0][1]['subtype']}")
    for i, c in items:
        out.append('\n' + '=' * 90)
        out.append(f"[{i}] pair_id={c['pair_id']}")
        out.append(f"repo={c['repo']}")
        out.append(f"repo_description={c['repo_description']!r}")
        out.append(f"repo_language={c['repo_language']} readme_chars={c['readme_chars']} excerpt_mode={c['excerpt_mode']} headings_total={c['headings_total']}")
        out.append('HEADINGS:')
        for h in c['headings']:
            out.append('  - ' + h)
        out.append('README_EXCERPT:')
        out.append(c['readme_excerpt'])
        sp = c['surfaced_passage']
        out.append(f"SURFACED_PASSAGE chunk_id={sp['chunk_id']} heading_path={sp['heading_path']}")
        out.append(sp['text'])
open('data/phase3c/_tmp_b060_dump.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('written', len(out), 'lines')

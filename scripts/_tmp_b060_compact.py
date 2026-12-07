import json

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
cards = batch['cards']
out = []
for i, c in enumerate(cards):
    sp = c['surfaced_passage']
    out.append('\n' + '=' * 88)
    out.append(f"[{i}] {c['pair_id']}  repo={c['repo']}")
    out.append(f"DESC: {c['repo_description']}")
    out.append(f"meta: lang={c['repo_language']} chars={c['readme_chars']} mode={c['excerpt_mode']} headings_total={c['headings_total']}")
    out.append('HEADINGS: ' + ' | '.join(c['headings']))
    out.append('EXCERPT:')
    out.append(c['readme_excerpt'])
    if sp['text'] not in c['readme_excerpt']:
        out.append(f"SURFACED[{sp['chunk_id']}] {sp['heading_path']}:")
        out.append(sp['text'])
    else:
        out.append(f"SURFACED included above, chunk={sp['chunk_id']} heading={sp['heading_path']}")
open('data/phase3c/_tmp_b060_compact.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('ok')

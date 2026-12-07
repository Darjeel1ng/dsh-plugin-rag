import json, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

con = content_store.connect()
ids = [
 'md_cap512-dff630f4c0ce87e2',  # peng intro
 'md_cap512-039eb46b7a06814f',  # peng 工作原理 whenIdle
 'md_cap512-b36635a90521646e',  # mapped intro
 'md_cap512-924aadc2fe7a52e3',  # alex intro
 'md_cap512-20246c9b0e3f0a40',  # amelia intro
 'md_cap512-d8af558ea6db2bdf',  # squirrel features
 'md_cap512-3114375d23e65b28',  # ctl schedules
 'md_cap512-f8441faa35a6d950',  # profile-sync cmdline
]
out = []
for cid in ids:
    row = content_store.get_chunk(cid, con)
    out.append('\n' + '=' * 70)
    out.append(f"CHUNK {cid}")
    out.append(f"HEADING {row['heading_path']}")
    out.append(f"CHARS {len(row['text'])}")
    out.append(repr(row['text']))
open('data/phase3c/_tmp_b060_chunks.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('ok')

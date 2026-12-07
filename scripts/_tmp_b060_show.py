import json, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

con = content_store.connect()
repo = sys.argv[1]
readme = content_store.get_repo(repo, con)['readme']
out = sys.argv[2]
open(out, 'w', encoding='utf-8').write(readme)
print('wrote', len(readme), 'chars to', out)

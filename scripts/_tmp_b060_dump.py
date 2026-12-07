import json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

batch = json.load(open('data/phase3c/batches/batch_060.json', encoding='utf-8'))
cards = batch['cards']
print('N cards:', len(cards))
print('top keys:', list(batch.keys()))
from collections import Counter
print('queries:', Counter(c['query_id'] for c in cards))
print('repos:', [c['repo'] for c in cards])

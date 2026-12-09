import json, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '.')
import nbno
k = json.load(open('data/katalog.json'))
ids = []
for e in k:
    if e['trh'] == 'nb' and e['status'] == 'OK' and (e.get('source_url') or '').startswith('nbno:'):
        ids += e['source_url'].split(':', 1)[1].split('+')
def one(i):
    t = time.time()
    try:
        _, s = nbno.stahni_strany(i)
        print(f"{i[:8]} {len(s)} stran {time.time()-t:.0f}s", flush=True)
    except Exception as exc:
        print(f"{i[:8]} CHYBA {exc}", flush=True)
with ThreadPoolExecutor(max_workers=3) as ex:
    list(ex.map(one, ids))
print("HOTOVO", len(ids))

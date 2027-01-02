# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import gzip, hashlib, json, sys
expected = {'fr': '1d4f100042288fceb2e0fbee9726a8b493d5a3eec30cc33f9b291c76fd17bc1b', 'x9': 'e9947f834425815bd4721a9cbab2e2317fc28dcfd3b7905134be06f145370d77', 'z9': 'e7cb548658661023f5415887c71240a78d989b2f56c57e396c409a60aa131a26', 'x12': 'a8c4a81a5db0fdb501067a9f2ef796745fd09b857439c74aff84c0fbd4641a28', 'z12': 'c07361283d6cb34f7a801dc55cb2534fdd0accbdab0652c4849b500143d9d84c'}
k = sys.argv[1]
digest = expected[k]
data = gzip.decompress(Path('source', k+'.step.gz').read_bytes())
if hashlib.sha256(data).hexdigest() != digest:
    raise ValueError('Source digest mismatch')
p = Path('public-input',k)
p.mkdir(parents=True,exist_ok=False)
f = p/(k+'.step')
f.write_bytes(data)
(p/'receipt.json').write_text(json.dumps(dict(step=f.as_posix(),sha256=digest)))

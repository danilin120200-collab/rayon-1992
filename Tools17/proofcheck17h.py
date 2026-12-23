"""Verify the comparison viewer offline without re-encoding any game frames."""
from pathlib import Path
import base64, json, hashlib, re
w=Path(__file__).parent
doc=w.parent/'outputs/Rayon1992_017c_Compare.html'
records=json.loads((w/'Images17H.json').read_text('utf8'))
assert len(records)==20
html=doc.read_bytes()
embedded=re.finditer(rb'data:image/png;base64,([A-Za-z0-9+/=]+)',html)
for index,rec in enumerate(records):
 before,after=rec['pair']
 assert after['id'].startswith('h1')
 assert re.sub('^(g1|e1|preF)','h1',before['id'])==after['id']
 assert (index>=18)==before['id'].startswith('g1')
 assert rec['title'].encode('utf-8') in html
 for item in rec['pair']:
  shot=base64.b64decode(next(embedded).group(1),validate=True)
  code,pic=item['id'].split('/')
  assert hashlib.sha256(shot).hexdigest()==item['hash']
  assert shot==(w/('run17_'+code)/'Saved/Screenshots/Windows'/pic).read_bytes()
assert next(embedded,None) is None
print('40 embedded original frames matched their Win64 captures')

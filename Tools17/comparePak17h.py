"""Independently check the cooked payload across the 3b and 3c releases."""
from pathlib import Path
import re,json
w=Path(__file__).parent
def content(build):
 text=(w/'portable17'/('preview'+build+'-pak-list.txt')).read_text(encoding='utf8',errors='replace')
 return {q[1]:q[2] for q in re.finditer(r'"([^"]+)" offset: [0-9]+, size: [0-9]+ bytes, sha1: ([A-Fa-f0-9]{40})',text)}
g,h=map(content,'GH')
assert len(g)>9000 and len(h)>9000,(len(g),len(h))
removed=set(g)-set(h)
missing=[p for p in removed if p.endswith(('.uasset','.umap','.uexp'))]
assert not missing,missing
diff=sorted(k for k in h if g.get(k)!=h[k])
required=['Boris','Oleg','Sasha','Misha','Gleb','Igor']
for name in required:
 p='Rayon1992/Content/Motion17/A17_'+name+'F.'
 assert any(k.startswith(p) for k in diff),name
assert g['Rayon1992/Content/Street/Block.umap']==h['Rayon1992/Content/Street/Block.umap']
print('PAK verified',len(g),len(h),len(diff))
(w/'cooked17h.json').write_text(json.dumps(dict(preview3b=len(g),preview3c=len(h),removed=sorted(removed),changed={p:[g.get(p),h[p]] for p in diff}),indent=2)+'\n','utf8')

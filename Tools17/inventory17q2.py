"""Manifest for launch checks. Confirm the editor transaction before staging any game content."""
from pathlib import Path
w=Path(__file__).resolve().parent
r=w.parent/'lab17'
start=(w/'baseline17q').stat().st_ctime
assert 'SAVED YardDriver17.dsl' in (w/'polish17q2.log').read_text('utf8')
assets=sorted(p.relative_to(r).as_posix() for p in (r/'Rayon1992'/'Content').rglob('*') if p.suffix in ('.uasset','.umap') and p.stat().st_mtime>start)
assert all(any(p.endswith('/'+x) for p in assets) for x in ('Block.umap','BP_BlockHUD.uasset','BP_YardDriver17.uasset','SM_Cabin17QSeven.uasset','A17_HornQ.uasset','A17_DismountQ.uasset','A17_LockerTakeQ.uasset'))
assert 24<len(assets)<135
(w/'changes17q2.txt').write_text('\n'.join(assets)+'\n','utf8')
print(len(assets),'assets')

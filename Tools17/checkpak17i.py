from pathlib import Path
import json,hashlib
w=Path(__file__).parent
root=w.parent
p=root/'lab17/Rayon1992'
c=p/'Saved/Cooked/Windows/Rayon1992'
pkg=root/'Rayon1992_17i/Windows/Rayon1992/Content/Paks/Rayon1992-Windows.pak'
pack=(w/'uatsave17i137/ResponseFiles/PakList_Rayon1992-Windows.txt').read_text('utf8')
assert (w/'uat17i.stdout').read_text('utf8',errors='ignore').find('BUILD SUCCESSFUL')>=0
actors=['Content/Logic/BP_YardDriver17.uasset','Content/Street/Block.umap']
clips=['Content/Motion17/A17_'+s+'.uasset' for s in ('BoardC','BoardRC','RadioC','DriverC','RefuelC')]
meshes=[f.relative_to(p).as_posix() for f in (p/'Content').rglob('*17I*.uasset')]
assert len(meshes)==23
allfiles=sorted(actors+clips+meshes)
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
refs=(c/'Content/Street/Block.uasset').with_suffix('.umap').read_bytes()+(c/'Content/Street/Block.uexp').read_bytes()
result=[]
for name in allfiles:
 assert (c/name).is_file() and (c/name).stat().st_mtime>=(p/name).stat().st_mtime,name
 assert ('../../../Rayon1992/'+name.replace('/','\\')) in pack or ('../../../Rayon1992/'+name) in pack or ('..\\..\\..\\Rayon1992\\'+name.replace('/','\\')) in pack,name
 if name in meshes:assert Path(name).stem.encode('ascii') in refs,name
 result.append(dict(asset=name,sha256=sha(p/name),cookedHeader=(c/name).stat().st_size))
out=dict(pak=sha(pkg),length=pkg.stat().st_size,changed=result)
(w/'Payload17I.json').write_text(json.dumps(out,indent=2)+'\n','utf8')
print('Win64 PAK',out['pak'],len(result),'changes',len(meshes),'level references')

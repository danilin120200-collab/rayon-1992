"""Compare the git/LFS delta to the listing of the actual non-editor Win64 PAK."""
from pathlib import Path
import subprocess as sp,re,csv,json
w=Path(__file__).parent
repo=w.parent/'lab17'
out=w.parent/'outputs'
stage=(w/'portable17'/'previewG-pak-list.txt').read_text('utf8',errors='replace')
mnt=re.search(r'with mount point "([^"]+)"',stage)[1]
assert mnt.startswith('../../../')
entries={mnt[9:]+m[1] for m in re.finditer(r'"([^"]+)" offset: \d+, size: \d+ bytes',stage)}
assert len(entries)>9000
files={}
for name,size,digest in list(csv.reader((repo/'LOCAL_LFS_017.tsv').open('r',encoding='utf8'),delimiter='\t'))[1:]:
 files[name]=(size,digest)
rows=[]
for item in sp.check_output(['git','diff','--name-status','6e24ec4','47a251f','--','Rayon1992/Content'],cwd=repo).decode().splitlines():
 op,p=item.split('\t')
 assert op in ['A','M'],op
 assert p in files,p
 rows.append([p,op,'yes' if p in entries else 'no',*files[p]])
with (out/'Rayon1992_017_Assets.tsv').open('w',encoding='utf-8-sig',newline='') as stream:
 writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
 writer.writerow(['Project file','Added or modified','In Win64 PAK','Source bytes','Source SHA256'])
 writer.writerows(rows)
s={k:sum(r[1]==k and r[2]=='yes' for r in rows) for k in ['A','M']}
s.update(pak=len(entries),delta=len(rows),left_out=[r[0] for r in rows if r[2]=='no'])
(w/'deployed17g.json').write_text(json.dumps(s,indent=2)+'\n','utf8')
print(s['pak'],s['delta'],s['A'],s['M'],len(s['left_out']))

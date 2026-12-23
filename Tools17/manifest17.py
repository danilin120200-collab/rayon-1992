from pathlib import Path
import subprocess as sp, hashlib, re
base=Path(__file__).absolute().parents[1]
def git(*args):
    return sp.check_output(['git', *args],cwd=base)
records=[]
for f in git('ls-files','Rayon1992/Content').decode('utf-8').splitlines():
    p=base/f
    b=git('show','HEAD:'+f)
    m=re.fullmatch(rb'version https://git-lfs.github.com/spec/v1\noid sha256:(\w{64})\nsize (\d+)\n',b)
    if not m:
        raise ValueError(f'not an LFS entry: {f}')
    with p.open('rb') as data:
        if hashlib.file_digest(data,'sha256').hexdigest()!=m[1].decode() or p.stat().st_size!=int(m[2]):
            raise ValueError(f'Local asset differs from committed content: {f}')
    records.append(f"{f}\t{m[2].decode()}\t{m[1].decode()}\n")
if not records:
    raise ValueError('No local assets')
(base/'LOCAL_LFS_017.tsv').write_text('LocalAsset\tBytes\tSHA256\n'+''.join(records),'utf8')
print(len(records),'local LFS files verified, manifest ready')

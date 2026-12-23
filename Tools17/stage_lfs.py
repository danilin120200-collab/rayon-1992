"""Stage binary assets with the unmodified Git LFS clean command and verify each pointer."""
from pathlib import Path
import subprocess as sp, sys, hashlib, re
repo = Path(__file__).resolve().parents[1]
def git(*args,**kw):
    return sp.run(['git',*args],cwd=repo,check=True,stdout=sp.PIPE,**kw).stdout
assert git('branch','--show-current').strip()==b'dev/0.17'
for arg in sys.argv[1:]:
    p=(repo/arg).resolve(strict=True)
    rel=p.relative_to(repo).as_posix()
    assert p.suffix.lower() in ['.uasset','.umap','.blend','.glb','.fbx'] and p.is_file()
    attr=git('check-attr','filter','--',rel)
    assert attr.strip().endswith(b'filter: lfs'),attr
    with p.open('rb') as f:
        ptr=git('lfs','clean','--',rel,stdin=f)
    with p.open('rb') as f:
        h=hashlib.file_digest(f,'sha256').hexdigest()
    expected=f'version https://git-lfs.github.com/spec/v1\noid sha256:{h}\nsize {p.stat().st_size}\n'.encode()
    assert ptr == expected,rel
    store=repo/'.git'/'lfs'/'objects'/h[:2]/h[2:4]/h
    assert store.is_file() and store.stat().st_size==p.stat().st_size,rel
    sha=git('hash-object','-w','--stdin',input=ptr).decode().strip()
    git('update-index','--add','--cacheinfo','100644',sha,rel)
    assert git('show',':'+rel)==expected
    print('LFS OK',rel,h[:12])

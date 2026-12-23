from pathlib import Path
import re,hashlib
def normalize(src):
    bindings={}
    definitions=[]
    main=[]
    def repl(m):
        return bindings.get(m.group(0),m.group(0))
    for raw in src.splitlines():
        line=raw.strip()
        if not line:continue
        matched=re.fullmatch(r'\(bind (_\w+|\(_[\w ]+\)) (.*)\)',line)
        if matched:
            expr=re.sub(r'(?<!\w)_\w+',repl,matched.group(2))
            names=matched.group(1).strip('()').split()
            definitions.append((len(names),expr))
            for i,name in enumerate(names):
                assert name not in bindings,name
                bindings[name]='var'+str(i)+'$'+hashlib.sha256(expr.encode('utf8')).hexdigest()[:16]
        else:
            main.append(re.sub(r'(?<!\w)_\w+',repl,line))
    return sorted(definitions),main
def verify(before,after):
    a,b=normalize(before)
    c,d=normalize(after)
    if a!=c:
        print(len(a),len(c),'removed',list(set(a)-set(c))[:2],'added',list(set(c)-set(a))[:2])
    if b!=d:
        import difflib
        delta=list(difflib.unified_diff(b,d,n=0))
        print(len(delta),'\n'.join(delta[:16]))
    assert a==c
    ix=next(i for i,s in enumerate(b) if 'HeroFace17' in s and 'SetPosition' in s and 'WashTime134' in s)
    iy=next(i for i,s in enumerate(d) if 'HeroFace17' in s and 'SetPosition' in s and 'WashTime134' in s)
    assert iy>ix and 'Washing134' in b[ix-1]
    moved=b[ix-1:ix+1]
    del b[ix-1:ix+1]
    b[iy-1:iy-1]=moved
    assert b==d
    return len(a),len(b)
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    print('Pure bindings and instructions:',verify(*[(root/f).read_text('utf-8-sig') for f in ('canonicalActor17.dsl','afterDriver17i.dsl')]))

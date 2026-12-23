from pathlib import Path
w=Path(__file__).parent
before=(w.parent/'fit17e/generate.py').read_text('utf8').split('exec(compile')[0]
exec(before)
edit('Training17E.fbx','Training17I.fbx')
edit('paletteE.json','paletteI.json')
edit('base_count=len(F)',(w/'trim.py').read_text('utf8')+'\nbase_count=len(F)')
a=code.index('        # The old t-shirt hem')
b=code.index('    else:\n        def centre(t):',a)
code=code[:a]+code[b:]
edit('for j,t in enumerate(distance):\n        p=centre(t)','for j,t in enumerate(distance):\n        if arm and t<15:continue\n        p=centre(t)')
edit('            old=row\n            continue\n        rx=interp','            else:stitch(row,t,side)\n            old=row\n            continue\n        rx=interp')
edit('    # A single tape runs','    if arm:relax_seam(firstFace,side)\n    # A single tape runs')
edit('piping()\ndef finalize():','''piping()
used=sorted({i for f in F for i in f})
mapping={v:i for i,v in enumerate(used)}
P[:]=[P[i] for i in used]
W[:]=[W[i] for i in used]
F[:]=[tuple(mapping[v] for v in f) for f in F]
def finalize():''')
exec(compile(code,str(src),'exec'))

from pathlib import Path
w=Path(__file__).parent
exec((w/'outer.py').read_text('utf8').split('skin=Skin(')[0])
for short,file in [('head',w.parent/'fit17C/Face17.fbx'),('suit',w/'Training17I.fbx')]:
    m=Skin(source(file))
    key=[i for i,p in enumerate(m.v) if p[2]<161 and p[2]>125 and abs(p[0])<24]
    id0={i:j for j,i in enumerate(key)}
    export={'p':[m.v[i,:3].tolist() for i in key],'weights':{k:{id0[i]:v for i,v in row.items() if i in id0} for k,row in m.weights.items()},'faces':[[id0[v] for v in face] for face in m.faces if all(i in id0 for i in face)]}
    export['weights']={k:r for k,r in export['weights'].items() if r}
    (w/(short+'FitJ.json')).write_text(json.dumps(export),'utf8')
    print(short,len(key),list(export['weights']))

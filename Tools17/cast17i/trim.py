from collections import defaultdict, Counter
def trim(side,arm):
    k=jacket if arm else trouser
    key='_l' if side>0 else '_r'
    axis=V((side,0.,0.))
    if arm:
        A=bone('upperarm'+key)
        D=unit(bone('lowerarm'+key)-A)
    else:
        A=V((side*10.9,-3.6,81.))
        D=V((0.,0.,-1.))
    up=unit(D.cross(axis)); out=unit(up.cross(D))
    # Resolve UV splits solely for contour extraction. The UVs live on face loops.
    alias={}
    co=[alias.setdefault(tuple(round(a,3) for a in v),i) for i,v in enumerate(P)]
    edges=defaultdict(list)
    faces={}
    eligible=set()
    start=1e6,None
    for j,f in enumerate(F):
        if M[j]!=k:continue
        row=[co[v] for v in f]
        faces[j]=row
        for v in row:edges[v].append(j)
        d=[P[i]-A for i in row]
        t=[p.dot(D) for p in d]
        if max(t)<(13.5 if arm else 7.0):continue
        if arm and (min(t)>21. or max((p-D*q).length for p,q in zip(d,t))>=10.3):continue
        if not arm and min(P[i].x*side for i in row)<=0:continue
        eligible.add(j)
        start=min(start,((sum(d,V())/len(d)-D*(18. if arm else 9.)-out*(5. if arm else 8.)).length,j))
    def flood(seed,allowed):
        seen=set()
        todo={seed}
        while todo:
            j=todo.pop()
            if j in seen or j not in allowed:continue
            seen.add(j)
            todo.update(v for i in faces[j] for v in edges[i] if v not in seen)
        return seen
    remove=flood(start[1],eligible)
    remain=set(faces)-remove
    # The old t-shirt has an interior facing. Remove it with the recut hem.
    other=set(q for n in remove for v in faces[n] for q in edges[v] if q not in remove)
    while other:
        island=flood(next(iter(other)),remain)
        if len(island)<800:remove.update(island)
        other-=island
    rim={}
    trimmed={tuple(sorted((i,j))) for p in remove for i,j in zip(faces[p],faces[p][1:]+faces[p][:1])}
    for l,row in faces.items():
        if l in remove:continue
        for i,j in zip(row,row[1:]+row[:1]):
            if tuple(sorted((i,j))) in trimmed:rim[j]=i
    def angle(v):
        r=P[v]-A
        return math.atan2(r.dot(up),r.dot(out))
    p=min(rim,key=lambda v:abs(angle(v)))
    ring=[p]
    while rim[ring[-1]]!=p:
        ring.append(rim[ring[-1]])
        assert len(ring)<=len(rim)
    assert len(rim)==len(ring) and 16<=len(ring)<=60,(side,arm,len(ring))
    theta=np.unwrap([angle(i) for i in ring])
    print("RIM",side,arm,len(remove),len(ring),theta[0],theta[-1],np.diff(theta).min(),np.diff(theta).max(),flush=True)
    assert theta[-1]>4.9
    keep=[j for j in range(len(F)) if j not in remove]
    for arr in (F,M,UV):arr[:]=[arr[j] for j in keep]
    one_ring={co[i] for j,f in enumerate(F) if M[j]==k and any(co[v] in rim for v in f) for i in f}
    for j,f in enumerate(F):
        if M[j]==k: F[j]=tuple(co[i] if co[i] in one_ring else i for i in f)
    return ring,theta
rims={(s,a):trim(s,a) for s in (-1,1) for a in (True,)}

def stitch(row,t,side):
    # Fasten each pair of contour edges once. Advance by polar angle so
    # asymmetric and differently sampled contours remain in phase.
    ring,theta=rims[side,True]
    m,n=len(ring),len(row)
    i=j=0
    def add_tri(indices,ts,phi):
        shift=math.floor(sum(phi)/3+.5)
        uv=[((p+.5-shift)*.492,z*.01384) for z,p in zip(ts,phi)]
        face(indices,jacket,uv=uv)
    def turn(h):
        return theta[h%m]/(2*pi)+h//m
    while i<m or j<n:
        if j==n or (i<m and turn(i+1)<=(j+1)/n):
            add_tri([ring[i%m],ring[(i+1)%m],row[j%n]],(13.,13.,t),(turn(i),turn(i+1),j/n))
            i+=1
        else:
            add_tri([ring[i%m],row[(j+1)%n],row[j%n]],(13.,t,t),(turn(i),(j+1)/n,j/n))
            j+=1

def relax_seam(firstFace,side):
    # Smooth the new join, with a gradual transfer to the lower sleeve's
    # skin weights. Leave shoulder, collar, elbow and wrist unmodified.
    ids=set(rims[side,True][0])
    rows=F[firstFace:firstFace+len(ids)+40+3*40]
    ids.update(i for f in rows for i in f)
    near=defaultdict(set)
    for f in F:
        for i,j in zip(f,f[1:]+f[:1]):
            if i in ids:near[i].add(j)
            if j in ids:near[j].add(i)
    for _ in range(7):
        pts={};wt={}
        for i in sorted(ids):
            nn=sorted(near[i])
            pts[i]=P[i].lerp(sum((P[j] for j in nn),V())/len(nn),.34)
            wt[i]=mix([(W[i],.6)]+[(W[j],.40/len(nn)) for j in nn])
        for i in ids:P[i],W[i]=pts[i],wt[i]
    # Require two opposing faces along every edge at or across the join.
    pairs=Counter((i,j) for f in F for i,j in zip(f,f[1:]+f[:1]) if i in ids or j in ids)
    print("Bad",[(i,j,v,pairs[j,i]) for (i,j),v in pairs.items() if not v==pairs[j,i]==1][:8],flush=True)
    assert all(v==pairs[j,i]==1 for (i,j),v in pairs.items()),side
    print("CLOSED",side,len(ids),len(pairs)//2,flush=True)

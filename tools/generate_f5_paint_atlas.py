"""Original 1k nonrepeating atlas for the 410 x 250 cm F5 wall. No external content."""
import os, math, sys, struct, random, json, zlib, hashlib
from array import array
W,H=1024,512
SCALE=(410.0,250.0)
rng=random.Random(9217)
def layer(gx,gy):
    gw,gh=gx+2,gy+2
    src=[rng.random()*2.-1. for _ in range(gw*gh)]
    xx=[]
    for i in range(W):
        x=i*gx/(W-1); k=int(x); f=x-k; xx.append((k,f*f*(3.-2.*f)))
    out=array('f')
    for j in range(H):
        y=j*gy/(H-1); k=int(y); fy=y-k; fy=fy*fy*(3.-2.*fy)
        a=k*gw;b=a+gw
        merged=[src[a+i]+(src[b+i]-src[a+i])*fy for i in range(gw)]
        out.extend(merged[x]+(merged[x+1]-merged[x])*f for x,f in xx)
    return out
def step(a,b,t):
    f=max(0.,min(1.,(t-a)/(b-a)))
    return f*f*(3.-2.*f)
def clamp(t):
    return max(0.,min(1.,t))
def q(t):
    return round(clamp(t)*255.)
def srgb(t):
    return q(12.92*t if t<.0031308 else 1.055*(t**(1.0/2.4))-.055)
def chunk(tag,body):
    return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body)&0xffffffff)
def png(p,buf):
    assert len(buf)==3*W*H
    scan=bytearray()
    for i in range(H):
        scan.extend(b'\x00');scan.extend(buf[i*W*3:(i+1)*W*3])
    with open(p,'wb') as h:
        h.write(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan,7))+chunk(b'IEND',b''))
def read_polyhaven_rgb(path,expected):
    with open(path,'rb') as f:raw=f.read()
    assert hashlib.sha256(raw).hexdigest()==expected,path
    assert raw[:8]==b'\x89PNG\r\n\x1a\n'
    p=8;data=[]
    while p<len(raw):
        n=struct.unpack_from('>I',raw,p)[0];tag=raw[p+4:p+8];body=raw[p+8:p+8+n];p+=n+12
        if tag==b'IHDR':width,ht,depth,kind,_,_,interlace=struct.unpack('>IIBBBBB',body)
        if tag==b'IDAT':data.append(body)
        if tag==b'IEND':break
    assert (width,ht)==(1024,1024) and depth in (8,16) and kind in (0,2,4,6) and interlace==0,(path,depth,kind)
    unpack=zlib.decompress(b''.join(data))
    stepbyte=depth//8;channels={0:1,2:3,4:2,6:4}[kind];bpp=channels*stepbyte
    stride=width*bpp;above=bytearray(stride);rgb=bytearray()
    for j in range(ht):
        y=j*(stride+1);typ=unpack[y];row=bytearray(unpack[y+1:y+1+stride])
        if typ:
            for i in range(stride):
                L=row[i-bpp] if i>=bpp else 0;U=above[i];D=above[i-bpp] if i>=bpp else 0
                if typ==1:d=L
                elif typ==2:d=U
                elif typ==3:d=(L+U)//2
                else:
                    assert typ==4
                    f=L+U-D;a=abs(f-L);b=abs(f-U);c=abs(f-D)
                    d=L if a<=b and a<=c else U if b<=c else D
                row[i]=(row[i]+d)&255
        above=row
        if channels>=3:
            for i in range(0,stride,bpp):rgb.extend((row[i],row[i+stepbyte],row[i+2*stepbyte]))
        else:
            for i in range(0,stride,bpp):rgb.extend((row[i],)*3)
    return rgb
def source_maps(scan_dir):
    records={
       'diff':'3a4516b94c7072b201c0423811d709ed955230114d9319888a9850ee64453d71',
       'nor_dx':'98fdfd450e8bc9b982c90466a9936b608d9364098f625263924e9a91259d4668',
       'arm':'aeeee8ebd5854b536f0fecc83b92b4af4851ab6e78cb945c006dec55929222e0',
    }
    return tuple(read_polyhaven_rgb(os.path.join(scan_dir,'painted_plaster_wall-'+k+'.png'),v) for k,v in records.items())
def linear_lut():
    lut=[]
    for i in range(256):
        x=i/255.
        lut.append(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4)
    return lut
def main(out,scan_dir):
    os.makedirs(out,exist_ok=True)
    broad=layer(14,9);medium=layer(41,26);torn=layer(120,74);grain=layer(340,222)
    # Patches are assigned once in world centimetres and avoid a repeating speckle pattern.
    # (x, height, radius-x, radius-height, visibility weight)
    patches=((20,13,16,11,1.),(61,33,15,7,.64),(119,8,25,10,1.),
             (156,23,11,14,.91),(194,6,14,9,1.),(229,24,22,10,.94),
             (274,11,19,12,1.),(321,35,13,13,.83),(371,9,23,12,1.),
             (390,48,13,17,.6),(129,72,5,11,.33),(312,67,13,7,.47),
             (234,106,12,5,.65),(355,107,8,4,.46))
    scan_color,scan_normal,scan_orm=source_maps(scan_dir)
    rgb=linear_lut()
    v_sample=range(3*139,1024*1024*3,3*331)
    reference=sum(.21*rgb[scan_color[k]]+.72*rgb[scan_color[k+1]]+.07*rgb[scan_color[k+2]] for k in v_sample)/len(v_sample)
    height=array('f');bc=bytearray();mr=bytearray();micro=array('f');chips=painted_count=0;rsum=0.
    for j in range(H):
        z=250.*(1.-j/(H-1))
        active=tuple((px,rx,bias-((z-pz)/rz)**2) for px,pz,rx,rz,bias in patches if abs(z-pz)<rz*1.35)
        for i in range(W):
            k=j*W+i;x=410.*i/(W-1)
            lo,mid,fr,gr=broad[k],medium[k],torn[k],grain[k]
            boundary=109.+1.0*lo+.37*mid+.18*math.sin(x*.113)
            painted=1.-step(boundary-.48,boundary+.42,z)
            patch=-1.9
            for px,rx,pz in active:
                if abs(x-px)<rx*1.3:patch=max(patch,pz-((x-px)/rx)**2)
            # Fine jagged edges and detached flakes are confined to the irregular local clusters.
            shale=patch+.30*mid+.24*lo+.20*fr+.09*gr
            core=step(.185,.265,shale)
            flake=step(.03,.07,shale+.18*fr)*step(.67,.89,fr)*.78
            lost=max(core,flake)*painted
            rim=(step(.065,.19,shale)-step(.20,.29,shale))*painted
            paint=clamp(painted-lost)
            scuff=(1.-step(4.,38.,z))*paint*(.40+.25*lo+.19*mid)
            touch=step(.24,.83,lo*.62+mid*.28)*paint*step(32.,70.,z)*(1.-step(85.,102.,z))
            dusty=step(.50,.88,mid)*step(122.,163.,z)*(1.-step(204.,235.,z))*.11
            base=(.112,.218,.168)
            plaster=(.427,.380,.313)
            old_plaster=(.390,.345,.280)
            # Original scan covers 200 cm. Smooth offsets and unique damage mask avoid obvious repetition.
            sx=(int(x*5.12+243.+18.*lo))%1024
            sy=(int((250.-z)*5.12+157.+13.*lo))%1024
            off=(sy*1024+sx)*3
            sr,sg,sb=(rgb[scan_color[off+c]] for c in (0,1,2))
            scan_luma=.21*sr+.72*sg+.07*sb
            scan_tone=min(.11,max(-.14,scan_luma-reference))
            # Exposed substrate gets the grainiest response; intact paint retains a soft orange peel.
            scan_amplitude=.19+.63*lost+.23*(1.-painted)
            scan_delta=scan_tone*scan_amplitude
            normal_strength=.25+.58*lost+.24*(1.-painted)
            nxa=(scan_normal[off]/255.*2.-1.)*normal_strength
            nya=(scan_normal[off+1]/255.*2.-1.)*normal_strength
            micro.extend((nxa,nya))
            pvar=1.+.041*lo+.021*mid+.010*gr-.25*touch-.115*scuff
            s_var=1.+.038*lo+.028*mid+.025*gr-.12*dusty
            for c in range(3):
                bare=plaster[c]*(1.-lost)+old_plaster[c]*lost
                color=bare*s_var*(1.-paint)+base[c]*pvar*paint
                color+=rim*.014+scan_delta*(1.12 if c==0 else .94)
                color+=lost*.013*fr
                bc.append(srgb(color))
            # Bounded physical roughness: high matte plaster; semi-matte old oil paint, never shiny.
            r=clamp((.88+.030*mid+.016*gr)*(1.-paint)+(.69+.045*mid+.018*gr+.058*scuff-.034*touch)*paint)
            r=clamp(r+(scan_orm[off+1]/255.-.70)*(.25+.26*lost)); ao=1.-.090*rim-.018*lost-(1.-scan_orm[off]/255.)*(.025+.10*lost)
            mr.extend((q(ao),q(r),0))
            height.append(.035*lo+.014*mid+.005*fr+.0025*gr+.118*paint+.056*rim+.024*lost*fr)
            painted_count+=painted>.95;chips+=lost>.55;rsum+=r
    norm=bytearray()
    du,dv=410./(W-1),250./(H-1)
    for j in range(H):
        for i in range(W):
            k=j*W+i
            n1=-1.1*(height[j*W+min(W-1,i+1)]-height[j*W+max(0,i-1)])/(2.*du)
            n2=-1.1*(height[min(H-1,j+1)*W+i]-height[max(0,j-1)*W+i])/(2.*dv)
            n1+=micro[2*k];n2+=micro[2*k+1];L=math.sqrt(n1*n1+n2*n2+1.)
            norm.extend((q((n1/L+1.)*.5),q((n2/L+1.)*.5),q((1./L+1.)*.5)))
    for n,bytes_ in [('T_F5PaintAtlas_BaseColor',bc),('T_F5PaintAtlas_DirectXNormal',norm),('T_F5PaintAtlas_ORM',mr)]:
        png(os.path.join(out,n+'.png'),bytes_)
    stats={'resolution':[W,H],'world_size_cm':SCALE,'seed':9217,'original_unique_damage_atlas':True,'substrate_scan':'Amal Kumar / Poly Haven Painted Plaster Wall, CC0',
           'max_nominal_texel_cm':[du,dv],'segments_localized':len(patches),'patch_coverage_of_paint':chips/max(1,painted_count),
           'roughness_mean':rsum/(W*H),'png_bytes':{x:os.path.getsize(os.path.join(out,x)) for x in sorted(os.listdir(out)) if x.endswith('.png')}}
    with open(os.path.join(out,'paint-atlas-stats.json'),'w') as f:json.dump(stats,f,indent=2)
    print(json.dumps(stats))
if __name__=='__main__':main(sys.argv[1],sys.argv[2])

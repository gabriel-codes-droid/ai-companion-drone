import re, math, heapq, uuid, sys, time
import numpy as np
from scipy.ndimage import distance_transform_edt as edt
SRC=sys.argv[1]; DST=sys.argv[2]
t=open(SRC).read()
nets={int(a):b for a,b in re.findall(r'\(net (\d+) "([^"]*)"\)',t)}
nid={v:k for k,v in nets.items()}
R=0.05; N=2001; CLR=0.15
# ---------- parse ----------
pads=[]
for m in re.finditer(r'\n\(footprint "([^"]+)" \(layer "([^"]+)"\) \(at ([\-\d.]+) ([\-\d.]+)(?: ([\-\d.]+))?\)',t):
    start=m.start()+1; end=t.find('\n)\n',start); e2=t.find('\n(footprint ',start+1); end=min(end,e2) if e2>0 else end; body=t[start:end]
    fx,fy=float(m.group(3)),float(m.group(4)); rot=float(m.group(5) or 0)
    ref=re.search(r'"Reference" "([^"]+)"',body) or re.search(r'fp_text reference "([^"]+)"',body)
    ref=ref.group(1) if ref else '?'
    c,s=math.cos(math.radians(rot)),math.sin(math.radians(rot))
    for p in re.finditer(r'\(pad "([^"]*)" (\w+) (\w+) \(at ([\-\d.]+) ([\-\d.]+)(?: ([\-\d.]+))?\) \(size ([\d.]+) ([\d.]+)\)(?: \(drill ([\d.]+)\))? \(layers ([^)]*)\)(?: \(net (\d+) "[^"]*"\))?',body):
        num,typ,shape,px,py,pr,w,h,dr,lay,net=p.groups()
        px,py=float(px),float(py); w,h=float(w),float(h)
        X=fx+px*c-py*s; Y=fy+px*s+py*c
        r=(rot+float(pr or 0))%180
        if abs(r-90)<1: w,h=h,w
        thru=typ!='smd'
        pads.append(dict(ref=ref,num=num,x=X,y=Y,w=w,h=h,net=int(net) if net else 98,thru=thru,
            lays=[0,1] if thru else ([0] if 'F.Cu' in lay else [1])))
seg_re=re.compile(r'^\(segment \(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\) \(width ([\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\).*$',re.M)
via_re=re.compile(r'^\(via \(at ([\-\d.]+) ([\-\d.]+)\) \(size ([\d.]+)\) \(drill ([\d.]+)\) \(layers [^)]*\) \(net (\d+)\).*$',re.M)
ROUTE=['+5V_SENSOR','GND']
ripnets={nid[n] for n in ROUTE}
def keep_seg(x1,y1,x2,y2,l):
    return l=='F.Cu' and abs(x1-x2)<1e-6 and {round(y1,3),round(y2,3)} in ({9.0,6.0},{91.0,94.0},{80.0,83.0})
stubs=[];keep_lines=[];rm=[];fixed_segs=[];fixed_vias=[]
for m in seg_re.finditer(t):
    x1,y1,x2,y2,w,l,n=m.groups(); x1,y1,x2,y2,w=map(float,(x1,y1,x2,y2,w)); n=int(n)
    if n in ripnets and not keep_seg(x1,y1,x2,y2,l): rm.append(m.group(0))
    else: fixed_segs.append((x1,y1,x2,y2,w,0 if l=='F.Cu' else 1,n))
for p in pads:
    if p['ref']=='U1' and p['net'] in ripnets and nets[p['net']]!='GND':
        d=-1 if p['x']<50 else 1
        ex=p['x']+d*(p['w']/2+1.2)
        wd=0.3 if nets[p['net']]=='+3V3_LOGIC' else 0.2
        stubs.append((p['x'],p['y'],ex,p['y'],wd,0,p['net']))
        fixed_segs.append(stubs[-1])
for m in via_re.finditer(t):
    x,y,s,d,n=m.groups(); x,y,s=float(x),float(y),float(s); n=int(n)
    if n in ripnets and not (y<7 or y>=83): rm.append(m.group(0))
    else: fixed_vias.append((x,y,s,n))
print('ripping',len(rm),'items; keeping',len(fixed_segs),'segs',len(fixed_vias),'vias')
# ---------- raster ----------
lab=np.zeros((2,N,N),np.int8)
def idx(v): return int(round(v/R))
def rect(L,cx,cy,w,h,n):
    i0=max(0,int(math.floor((cx-w/2)/R))); i1=min(N-1,int(math.ceil((cx+w/2)/R)))
    j0=max(0,int(math.floor((cy-h/2)/R))); j1=min(N-1,int(math.ceil((cy+h/2)/R)))
    xs=(np.arange(i0,i1+1)*R)[:,None]; ys=(np.arange(j0,j1+1)*R)[None,:]
    m=(np.abs(xs-cx)<=w/2+1e-9)&(np.abs(ys-cy)<=h/2+1e-9)
    sub=lab[L,i0:i1+1,j0:j1+1]; sub[m]=n
def cap(L,x1,y1,x2,y2,w,n):
    r=w/2
    i0=max(0,int(math.floor((min(x1,x2)-r)/R))); i1=min(N-1,int(math.ceil((max(x1,x2)+r)/R)))
    j0=max(0,int(math.floor((min(y1,y2)-r)/R))); j1=min(N-1,int(math.ceil((max(y1,y2)+r)/R)))
    xs=(np.arange(i0,i1+1)*R)[:,None]; ys=(np.arange(j0,j1+1)*R)[None,:]
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    u=np.zeros((1,1)) if L2==0 else np.clip(((xs-x1)*dx+(ys-y1)*dy)/L2,0,1)
    d=np.hypot(xs-(x1+u*dx),ys-(y1+u*dy))
    sub=lab[L,i0:i1+1,j0:j1+1]; sub[d<=r+1e-9]=n
def disc(L,cx,cy,r,n):
    cap(L,cx,cy,cx,cy,2*r,n)
for p in pads:
    for L in p['lays']: rect(L,p['x'],p['y'],p['w'],p['h'],p['net'])
for s in fixed_segs: cap(s[5],s[0],s[1],s[2],s[3],s[4],s[6])
for v in fixed_vias:
    for L in (0,1): disc(L,v[0],v[1],v[2]/2,v[3])
for L in (0,1):
    lab[L,:6,:]=99; lab[L,-6:,:]=99; lab[L,:,:6]=99; lab[L,:,-6:]=99
    for hx,hy in ((5,5),(95,5),(5,95),(95,95)): disc(L,hx,hy,1.6,99)
# ---------- A* ----------
def blocked_maps(n,w):
    out=[]
    ob=[(lab[L]!=0)&(lab[L]!=n) for L in (0,1)]
    rt=CLR+w/2+0.05
    bt=[edt(~ob[L])*R<rt for L in (0,1)]
    anyob=ob[0]|ob[1]
    bv=edt(~anyob)*R<(CLR+0.3+0.05)
    return bt,bv
def route(n,w,sources,target,L0,tl=None):
    bt,bv=blocked_maps(n,w)
    # sources: list of (L,i,j)
    flat=[bytearray(b.astype(np.uint8).tobytes()) for b in bt]
    vflat=bytearray(bv.astype(np.uint8).tobytes())
    tgt=target
    ti,tj=tgt
    def h(i,j):
        dx,dy=abs(i-ti),abs(j-tj); return (dx+dy)+(1.414-2)*min(dx,dy)
    g={};par={};heap=[]
    for (L,i,j) in sources:
        g[(L,i,j)]=0; heapq.heappush(heap,(h(i,j),0,(L,i,j))); par[(L,i,j)]=None
    nbr=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
    found=None;cnt=0
    while heap:
        f,gc,node=heapq.heappop(heap)
        if gc>g.get(node,1e18)+1e-9: continue
        L,i,j=node
        if (i,j)==(ti,tj) and (tl is None or L==tl): found=node;break
        cnt+=1
        if cnt>3000000: break
        for di,dj,c in nbr:
            ni,nj=i+di,j+dj
            if flat[L][ni*N+nj] and (L,ni,nj) not in sources_set: continue
            nn=(L,ni,nj); ng=gc+c
            if ng<g.get(nn,1e18):
                g[nn]=ng; par[nn]=node; heapq.heappush(heap,(ng+h(ni,nj),ng,nn))
        # via
        o=1-L
        if not vflat[i*N+j] and not flat[o][i*N+j]:
            nn=(o,i,j); ng=gc+30
            if ng<g.get(nn,1e18):
                g[nn]=ng; par[nn]=node; heapq.heappush(heap,(ng+h(i,j),ng,nn))
    if not found: return None,cnt
    path=[];nd=found
    while nd is not None: path.append(nd); nd=par[nd]
    return path[::-1],cnt
def to_geom(path,n,w):
    segs=[];vias=[]
    k=0
    runs=[]
    cur=[path[0]]
    for a in path[1:]:
        if a[0]!=cur[-1][0]:
            runs.append(cur);vias.append((cur[-1][1]*R,cur[-1][2]*R));cur=[a]
        else: cur.append(a)
    runs.append(cur)
    for run in runs:
        L=run[0][0]
        pts=[(q[1],q[2]) for q in run]
        # compress collinear
        out=[pts[0]]
        for a,b,c in zip(pts,pts[1:],pts[2:]):
            if (b[0]-a[0],b[1]-a[1])!=(c[0]-b[0],c[1]-b[1]): out.append(b)
        out.append(pts[-1])
        for a,b in zip(out,out[1:]):
            if a!=b: segs.append((a[0]*R,a[1]*R,b[0]*R,b[1]*R,w,L))
    return segs,vias
# terminals per net
def terminals(n):
    T=[]
    for p in pads:
        if p['net']!=n or p['ref'] in ('H1','H2','H3','H4') or (p['ref']=='U1' and name!='GND'): continue
        if p['ref'].startswith('J') and name!='GND': continue
        T.append(('pad',p))
    for sb in stubs:
        if sb[6]==n: T.append(('stub',sb))
    for v in fixed_vias:
        if v[3]==n: T.append(('via',v))
    return T
WIDTH={'+5V_SENSOR':0.4,'GND':0.3}
new_segs=[];new_vias=[];failed=[];hooks=[]
sources_set=set()
for name in ROUTE:
    n=nid[name]; w=WIDTH.get(name,0.2)
    T=terminals(n)
    # order: start with first terminal; then connect nearest next
    pts=[]
    for kind,o in T:
        if kind=='pad': pts.append((o['x'],o['y'],o['lays'][0],kind))
        elif kind=='stub': pts.append((o[2],o[3],0,kind))
        else: pts.append((o[0],o[1],0,kind))
    done=[0]; tree=set()
    first=pts[0]
    hooks.append((n,w,first[0],first[1],idx(first[0])*R,idx(first[1])*R))
    tree.add((first[2],idx(first[0]),idx(first[1])))
    if first[3]=='via': tree.add((1,idx(first[0]),idx(first[1])))
    remaining=list(range(1,len(pts)))
    # nearest-neighbor ordering
    while remaining:
        # pick remaining closest to any done
        best=min(remaining,key=lambda r:min(math.hypot(pts[r][0]-pts[d][0],pts[r][1]-pts[d][1]) for d in done))
        remaining.remove(best); tx,ty,tl,tk=pts[best]
        sources_set=set(tree)
        t0=time.time()
        path,cnt=route(n,w,list(tree),(idx(tx),idx(ty)),0,None if tk=='via' else tl)
        if not path:
            failed.append((name,pts[best][:2]));print('FAIL',name,pts[best][:2],cnt);continue
        sg,vv=to_geom(path,n,w)
        ex,ey=tx,ty; fn=path[-1]
        if abs(fn[1]*R-ex)>1e-6 or abs(fn[2]*R-ey)>1e-6: sg.append((fn[1]*R,fn[2]*R,ex,ey,w,fn[0]))
        st=path[0]
        for q in pts[:]:
            pass
        # exact start/end hookups handled below
        for s in sg: cap(s[5],s[0],s[1],s[2],s[3],w,n); new_segs.append((s,n))
        for v in vv:
            for L in (0,1): disc(L,v[0],v[1],0.3,n)
            new_vias.append((v,n))
        for nd in path: tree.add(nd)
        done.append(best)
        print(name,'->',pts[best][:2],'len',len(path),'exp',cnt,'%.1fs'%(time.time()-t0))
        sys.stdout.flush()

LN={0:'F.Cu',1:'B.Cu'}
t2=t
for line in rm:
    assert line in t2; t2=t2.replace(line+'\n','',1)
out=[]
for (sg,n) in new_segs:
    if abs(sg[0]-sg[2])<1e-9 and abs(sg[1]-sg[3])<1e-9: continue
    out.append(f'(segment (start {sg[0]:.4f} {sg[1]:.4f}) (end {sg[2]:.4f} {sg[3]:.4f}) (width {sg[4]:.3f}) (layer "{LN[sg[5]]}") (net {n}) (uuid "{uuid.uuid4()}"))')
for (v,n) in new_vias:
    out.append(f'(via (at {v[0]:.4f} {v[1]:.4f}) (size 0.60) (drill 0.30) (layers "F.Cu" "B.Cu") (net {n}) (uuid "{uuid.uuid4()}"))')
for (n,w,ex,ey,sx,sy) in hooks:
    if abs(ex-sx)>1e-6 or abs(ey-sy)>1e-6:
        out.append(f'(segment (start {ex:.4f} {ey:.4f}) (end {sx:.4f} {sy:.4f}) (width {w:.3f}) (layer "F.Cu") (net {n}) (uuid "{uuid.uuid4()}"))')
z=t2.find('(zone ')
open(DST,'w').write(t2[:z]+'\n'.join(out)+'\n'+t2[z:])
print('failed:',failed,'wrote',DST)

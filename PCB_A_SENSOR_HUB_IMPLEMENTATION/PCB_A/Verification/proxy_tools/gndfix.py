import sys,re,math,heapq,uuid
import numpy as np
from scipy.ndimage import distance_transform_edt as edt, label
from collections import Counter
PCB=sys.argv[1]; OUT=sys.argv[2]; MARG=float(sys.argv[3]) if len(sys.argv)>3 else 0.1
src=open('/home/claude/router.py').read().split('# terminals per net')[0]
src=src.replace('SRC=sys.argv[1]; DST=sys.argv[2]',"SRC=PCB").replace("ripnets={nid[n] for n in ROUTE}","ripnets=set()")
ns={'__name__':'x','PCB':PCB,'sys':sys}; exec(src,ns)
lab=ns['lab'];R=ns['R'];N=ns['N'];nid=ns['nid'];pads=ns['pads']
GND=nid['GND']
def pour():
    obst=(lab[0]!=0)&(lab[0]!=GND)
    free=edt(~obst)*R>=0.25
    m=np.zeros_like(free); m[int(1/R):int(99/R)+1,int(1/R):int(99/R)+1]=True
    free&=m
    er=edt(free)*R>=0.125
    return label(free&(edt(~er)*R<=0.125+R))
def touch(lb,p):
    i0,i1=int((p['x']-p['w']/2-MARG)/R),int((p['x']+p['w']/2+MARG)/R)
    j0,j1=int((p['y']-p['h']/2-MARG)/R),int((p['y']+p['h']/2+MARG)/R)
    return set(np.unique(lb[i0:i1+1,j0:j1+1]))-{0}
lb,nc=pour()
gp=[p for p in pads if p['net']==GND and 0 in p['lays']]
cnt=Counter(i for p in gp for i in touch(lb,p)); main=cnt.most_common(1)[0][0]
bad=[p for p in gp if main not in touch(lb,p)]
print('GND pads',len(gp),'in main pour',len(gp)-len(bad),'bad',[p['ref']+'.'+p['num'] for p in bad])
inner=(lb==main)&(edt(lb==main)*R>=0.2)
new=[];newv=[]
nb=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
for p in bad:
    obst=[(lab[L]!=0)&(lab[L]!=GND) for L in (0,1)]
    fl=[bytearray((edt(~obst[L])*R<0.30).astype(np.uint8).tobytes()) for L in (0,1)]
    vf=bytearray((edt(~(obst[0]|obst[1]))*R<0.50).astype(np.uint8).tobytes())
    tg=bytearray(inner.astype(np.uint8).tobytes())
    si,sj=int(round(p['x']/R)),int(round(p['y']/R))
    g={(0,si,sj):0};par={(0,si,sj):None};hp=[(0,(0,si,sj))];found=None
    while hp:
        gc,nd=heapq.heappop(hp)
        if gc>g[nd]+1e-9: continue
        L,i,j=nd
        if L==0 and tg[i*N+j]: found=nd;break
        for di,dj,c in nb:
            ni,nj=i+di,j+dj
            if fl[L][ni*N+nj]: continue
            nn=(L,ni,nj);ng=gc+c
            if ng<g.get(nn,1e18): g[nn]=ng;par[nn]=nd;heapq.heappush(hp,(ng,nn))
        o=1-L
        if not vf[i*N+j] and not fl[o][i*N+j]:
            nn=(o,i,j);ng=gc+30
            if ng<g.get(nn,1e18): g[nn]=ng;par[nn]=nd;heapq.heappush(hp,(ng,nn))
    if not found: print('no path for',p['ref'],p['num']); continue
    path=[];nd=found
    while nd: path.append(nd);nd=par[nd]
    path=path[::-1]
    sg,vv=ns['to_geom'](path,GND,0.2)
    sg=[(p['x'],p['y'],sg[0][0],sg[0][1],0.2,0)]+sg
    for s in sg: ns['cap'](s[5],s[0],s[1],s[2],s[3],0.2,GND); new.append(s)
    for v in vv:
        for L in (0,1): ns['disc'](L,v[0],v[1],0.3,GND)
        newv.append(v)
    print('routed',p['ref'],p['num'],len(path),'cells',len(vv),'vias')
t=open(PCB).read(); z=t.find('(zone ')
out=[f'(segment (start {s[0]:.4f} {s[1]:.4f}) (end {s[2]:.4f} {s[3]:.4f}) (width {s[4]:.3f}) (layer "{"F.Cu" if s[5]==0 else "B.Cu"}") (net {GND}) (uuid "{uuid.uuid4()}"))' for s in new if abs(s[0]-s[2])+abs(s[1]-s[3])>1e-9]
out+=[f'(via (at {v[0]:.4f} {v[1]:.4f}) (size 0.60) (drill 0.30) (layers "F.Cu" "B.Cu") (net {GND}) (uuid "{uuid.uuid4()}"))' for v in newv]
open(OUT,'w').write(t[:z]+'\n'.join(out)+('\n' if out else '')+t[z:])
print('added',len(out),'items')

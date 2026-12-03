import sys,re
import numpy as np
from scipy.ndimage import distance_transform_edt as edt, label
PCB=sys.argv[1]
src=open('/home/claude/router.py').read().split('# terminals per net')[0]
src=src.replace('SRC=sys.argv[1]; DST=sys.argv[2]',"SRC=PCB").replace("ripnets={nid[n] for n in ROUTE}","ripnets=set()")
ns={'__name__':'x','PCB':PCB,'sys':sys}; exec(src,ns)
lab=ns['lab'];R=ns['R'];N=ns['N'];nid=ns['nid'];nets=ns['nets'];pads=ns['pads'];fv=ns['fixed_vias']
t=open(PCB).read()
import os
zones=[] if os.environ.get('NOPOUR') else [(int(n),l) for n,l in re.findall(r'\(zone \(net (\d+)\) \(net_name "[^"]*"\) \(layer "([^"]+)"\)',t)]
zc={'GND':(0.25,1,99),'+5V_SENSOR':(0.30,2,98)}
def pour(L,net,clr,lo,hi,thick):
    obst=(lab[L]!=0)&(lab[L]!=net)
    free=edt(~obst)*R>=clr
    m=np.zeros_like(free); m[int(lo/R):int(hi/R)+1,int(lo/R):int(hi/R)+1]=True
    free&=m
    er=edt(free)*R>=thick/2
    return free&(edt(~er)*R<=thick/2+R)
bad_total=0
for n in sorted(nets):
    name=nets[n]
    cu=[(lab[0]==n).copy(),(lab[1]==n).copy()]
    for zn,zl in zones:
        if zn==n:
            L=0 if zl=='F.Cu' else 1; clr,lo,hi=zc[name]
            cu[L]|=pour(L,n,clr,lo,hi,0.25 if L==0 else 0.30)
    lbs=[label(cu[L],structure=np.ones((3,3)))[0] for L in (0,1)]
    # union-find over (L,label)
    par={}
    def f(x):
        while par.setdefault(x,x)!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for v in fv:
        if v[3]==n:
            i,j=int(round(v[0]/R)),int(round(v[1]/R))
            a=lbs[0][i,j]; b=lbs[1][i,j]
            if a and b: par[f((0,a))]=f((1,b))
    groups={}
    for p in pads:
        if p['net']!=n or p['ref'] in('H1','H2','H3','H4'): continue
        i,j=int(round(p['x']/R)),int(round(p['y']/R))
        L=p['lays'][0]
        a=lbs[L][i,j]
        if a==0:
            # nearest labelled cell within pad
            sub=lbs[L][i-int(p['w']/2/R):i+int(p['w']/2/R)+1,j-int(p['h']/2/R):j+int(p['h']/2/R)+1]
            u=np.unique(sub); u=u[u>0]; a=u[0] if len(u) else 0
        groups.setdefault(f((L,a)) if a else ('none',p['ref']),[]).append(p['ref']+'.'+p['num'])
    ok=len(groups)<=1
    if not ok: bad_total+=1
    print(f'{name:12s} pads={sum(len(v) for v in groups.values()):3d} groups={len(groups)}',''if ok else list(groups.values()))
print('nets not fully connected:',bad_total)

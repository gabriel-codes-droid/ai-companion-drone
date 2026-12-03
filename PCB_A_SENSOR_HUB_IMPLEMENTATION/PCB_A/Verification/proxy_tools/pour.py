import sys,re,math
import numpy as np
from scipy.ndimage import distance_transform_edt as edt, label
src=open('/home/claude/router.py').read().split('# ---------- A* ----------')[0]
src=src.replace('SRC=sys.argv[1]; DST=sys.argv[2]',"SRC=sys.argv[1]")
src=src.replace("ROUTE=['HOST_SDA'","ROUTE_X=['HOST_SDA'").replace("ripnets={nid[n] for n in ROUTE}","ripnets=set()")
ns={'__name__':'x'}; exec(src,ns)
lab=ns['lab'];R=ns['R'];N=ns['N'];nid=ns['nid'];pads=ns['pads'];fv=ns['fixed_vias']
def pour(L,net,clr,x0,x1,thick):
    obst=(lab[L]!=0)&(lab[L]!=net)
    free=edt(~obst)*R>=clr
    m=np.zeros_like(free); a=int(x0/R); b=int(x1/R); m[a:b+1,a:b+1]=True
    free&=m
    er=edt(free)*R>=thick/2
    dil=edt(~er)*R<=thick/2+R
    P=free&dil
    return label(P)
def report(L,net,clr,x0,x1,thick,name):
    lb,nc=pour(L,net,clr,x0,x1,thick)
    comps={}
    items=[]
    for p in pads:
        if p['net']==net and L in p['lays']:
            items.append((p['ref']+'.'+p['num'],p['x'],p['y'],max(p['w'],p['h'])/2+0.5))
    for v in fv:
        if v[3]==net: items.append(('via@%.2f,%.2f'%(v[0],v[1]),v[0],v[1],0.8))
    for nm,x,y,r in items:
        i0,i1=int((x-r)/R),int((x+r)/R); j0,j1=int((y-r)/R),int((y+r)/R)
        ids=set(np.unique(lb[i0:i1+1,j0:j1+1]))-{0}
        comps[nm]=ids
    # union groups
    groups={}
    for nm,ids in comps.items():
        key=frozenset(ids)
        groups.setdefault(key,[]).append(nm)
    print(name,'layer',L,'items',len(items),'distinct pour-touch sets',len(groups))
    allids=set().union(*comps.values()) if comps else set()
    # connected if one component id touches all
    from collections import Counter
    cnt=Counter(i for ids in comps.values() for i in ids)
    best=cnt.most_common(1)[0] if cnt else None
    print('  best component touches',best[1] if best else 0,'of',len(items))
    for nm,ids in comps.items():
        if not best or best[0] not in ids: print('  NOT in main pour:',nm,sorted(ids)[:3])
report(0,nid['GND'],0.25,1,99,0.25,'GND')
report(1,nid['+5V_SENSOR'],0.30,2,98,0.30,'5V_SENSOR')

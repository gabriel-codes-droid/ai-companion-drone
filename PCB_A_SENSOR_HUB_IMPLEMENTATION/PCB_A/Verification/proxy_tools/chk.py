import re, math, itertools, sys
t=open(sys.argv[1] if len(sys.argv)>1 else 'PCB_A_Sensor_Hub.kicad_pcb').read()
nets={int(a):b for a,b in re.findall(r'\(net (\d+) "([^"]*)"\)',t)}
# footprints
pads=[]  # dict ref,num,x,y,w,h,layers,net,thru
for m in re.finditer(r'\n\(footprint "([^"]+)" \(layer "([^"]+)"\) \(at ([\-\d.]+) ([\-\d.]+)(?: ([\-\d.]+))?\)',t):
    start=m.start()+1
    end=t.find('\n)\n',start); e2=t.find('\n(footprint ',start+1); end=min(end,e2) if e2>0 else end
    body=t[start:end]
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
        pads.append(dict(ref=ref,num=num,x=X,y=Y,w=w,h=h,net=int(net) if net else 0,thru=typ!='smd',drill=float(dr) if dr else 0,lay=lay,typ=typ))
segs=[(float(a),float(b),float(c_),float(d),float(w),l,int(n)) for a,b,c_,d,w,l,n in re.findall(r'\(segment \(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\) \(width ([\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',t)]
vias=[(float(a),float(b),float(s),int(n)) for a,b,s,n in re.findall(r'\(via \(at ([\-\d.]+) ([\-\d.]+)\) \(size ([\d.]+)\) \(drill [\d.]+\) \(layers [^)]*\) \(net (\d+)\)',t)]
print(len(pads),'pads',len(segs),'segs',len(vias),'vias')
def d_pt_seg(px,py,a,b,c,d):
    dx,dy=c-a,d-b; L=dx*dx+dy*dy
    u=0 if L==0 else max(0,min(1,((px-a)*dx+(py-b)*dy)/L))
    return math.hypot(px-(a+u*dx),py-(b+u*dy))
def d_seg_seg(s1,s2):
    a,b,c,d=s1[:4]; e,f,g,h=s2[:4]
    # check intersection
    def ccw(ax,ay,bx,by,cx,cy): return (cy-ay)*(bx-ax)>(by-ay)*(cx-ax)
    if ccw(a,b,e,f,g,h)!=ccw(c,d,e,f,g,h) and ccw(a,b,c,d,e,f)!=ccw(a,b,c,d,g,h): return 0
    return min(d_pt_seg(a,b,e,f,g,h),d_pt_seg(c,d,e,f,g,h),d_pt_seg(e,f,a,b,c,d),d_pt_seg(g,h,a,b,c,d))
def d_seg_pad(s,p):
    # sample along segment, distance to rect
    a,b,c,d=s[:4]; best=1e9
    n=max(2,int(math.hypot(c-a,d-b)/0.05))
    for i in range(n+1):
        x=a+(c-a)*i/n; y=b+(d-b)*i/n
        dx=max(abs(x-p['x'])-p['w']/2,0); dy=max(abs(y-p['y'])-p['h']/2,0)
        best=min(best,math.hypot(dx,dy))
    return best
def padlayer(p,l): return l in p['lay'] or p['thru']
issues=[]
for s1,s2 in itertools.combinations(segs,2):
    if s1[5]==s2[5] and s1[6]!=s2[6]:
        g=d_seg_seg(s1,s2)-s1[4]/2-s2[4]/2
        if g<0.1499: issues.append((round(g,3),'seg-seg',nets[s1[6]],nets[s2[6]],s1[:4],s2[:4],s1[5]))
for s in segs:
    for p in pads:
        if p['net']!=s[6] and padlayer(p,s[5]):
            g=d_seg_pad(s,p)-s[4]/2
            if g<0.1499: issues.append((round(g,3),'seg-pad',nets[s[6]],nets.get(p['net'],'NC'),s[:4],p['ref']+'.'+p['num'],s[5]))
for p1,p2 in itertools.combinations(pads,2):
    if p1['net']!=p2['net']:
        dx=max(abs(p1['x']-p2['x'])-(p1['w']+p2['w'])/2,0); dy=max(abs(p1['y']-p2['y'])-(p1['h']+p2['h'])/2,0)
        g=math.hypot(dx,dy)
        if g<0.1499 and (p1['thru'] or p2['thru'] or p1['lay'][:5]==p2['lay'][:5]): issues.append((round(g,3),'pad-pad',nets.get(p1['net'],'NC'),nets.get(p2['net'],'NC'),p1['ref']+'.'+p1['num'],p2['ref']+'.'+p2['num']))

# via checks
for vi,v in enumerate(vias):
    for s in segs:
        if s[6]!=v[3]:
            g=d_pt_seg(v[0],v[1],*s[:4])-s[4]/2-v[2]/2
            if g<0.1499: issues.append((round(g,3),'via-seg',nets[v[3]],nets[s[6]],(v[0],v[1]),s[:4]))
    for p in pads:
        if p['net']!=v[3]:
            dx=max(abs(v[0]-p['x'])-p['w']/2,0); dy=max(abs(v[1]-p['y'])-p['h']/2,0)
            g=math.hypot(dx,dy)-v[2]/2
            if g<0.1499: issues.append((round(g,3),'via-pad',nets[v[3]],nets.get(p['net'],'NC'),(v[0],v[1]),p['ref']+'.'+p['num']))
    for v2 in vias[vi+1:]:
        if v2[3]!=v[3]:
            g=math.hypot(v[0]-v2[0],v[1]-v2[1])-v[2]/2-v2[2]/2
            if g<0.1499: issues.append((round(g,3),'via-via',nets[v[3]],nets[v2[3]],(v[0],v[1]),(v2[0],v2[1])))
issues.sort(key=lambda x:x[0])
print(len(issues),'copper gap issues (<0.15mm), shorts=gap<=0')
for i in issues[:40]: print(i)
# per-net pad->track connectivity (without zones)
par={}
def f(x):
    while par.setdefault(x,x)!=x: par[x]=par[par[x]]; x=par[x]
    return x
def u(a,b): par[f(a)]=f(b)
for i,s in enumerate(segs): f(('s',i))
for i,p in enumerate(pads):
    for j,s in enumerate(segs):
        if s[6]==p['net'] and padlayer(p,s[5]) and d_seg_pad(s,p)<=s[4]/2+1e-6: u(('p',i),('s',j))
for j,v in enumerate(vias):
    for i,s in enumerate(segs):
        if s[6]==v[3] and d_pt_seg(v[0],v[1],*s[:4])<=s[4]/2+v[2]/2: u(('v',j),('s',i))
    for i,p in enumerate(pads):
        if p['net']==v[3] and p['thru'] and math.hypot(v[0]-p['x'],v[1]-p['y'])<max(p['w'],p['h'])/2: u(('v',j),('p',i))
for i,s1 in enumerate(segs):
    for j,s2 in enumerate(segs):
        if j>i and s1[6]==s2[6] and s1[5]==s2[5] and d_seg_seg(s1,s2)<=(s1[4]+s2[4])/2+1e-6: u(('s',i),('s',j))
from collections import defaultdict
for n in sorted(nets):
    ps=[i for i,p in enumerate(pads) if p['net']==n]
    comps=defaultdict(list)
    for i in ps: comps[f(('p',i))].append(pads[i]['ref']+'.'+pads[i]['num'])
    print(nets[n],len(ps),'pads ->',len(comps),'copper-only groups', '' if len(comps)<=1 else list(comps.values())[:6])

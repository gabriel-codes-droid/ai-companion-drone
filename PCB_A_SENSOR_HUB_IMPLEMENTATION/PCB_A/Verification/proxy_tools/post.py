import re,math,sys
t=open('/tmp/repaired3.kicad_pcb').read()
# 1. absolute pad angle for 180-degree footprints (KiCad stores pad angle incl. footprint rotation)
def fixfp(m):
    body=m.group(0)
    if not re.match(r'\(footprint "[^"]+" \(layer "F.Cu"\) \(at [\-\d.]+ [\-\d.]+ 180\)',body): return body
    return re.sub(r'(\(pad "[^"]*" \w+ \w+ \(at [\-\d.]+ [\-\d.]+)\)',r'\1 180)',body)
out=[];pos=0;cnt=0
for m in re.finditer(r'\n\(footprint .*?\n\)\n',t,re.S):
    new=fixfp(re.match(r'.*',m.group(0)[1:],re.S)) if False else None
for m in list(re.finditer(r'(?m)^\(footprint "[^"]+" \(layer "F.Cu"\) \(at [\-\d.]+ [\-\d.]+ 180\).*?^\)$',t,re.S)):
    pass
parts=re.split(r'(?m)^(?=\(footprint )',t)
res=[]
for p in parts:
    if re.match(r'\(footprint "[^"]+" \(layer "F.Cu"\) \(at [\-\d.]+ [\-\d.]+ 180\)',p):
        q=re.sub(r'(\(pad "[^"]*" \w+ \w+ \(at [\-\d.]+ [\-\d.]+)\)',r'\1 180)',p); cnt+=q!=p; res.append(q)
    else: res.append(p)
t=''.join(res); print('rot180 footprints patched:',cnt)
# 2. via layer-contact audit
segs=[(float(a),float(b),float(c),float(d),float(w),l,int(n)) for a,b,c,d,w,l,n in re.findall(r'\(segment \(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\) \(width ([\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',t)]
def dps(px,py,a,b,c,d):
    dx,dy=c-a,d-b;L=dx*dx+dy*dy;u=0 if L==0 else max(0,min(1,((px-a)*dx+(py-b)*dy)/L));return math.hypot(px-a-u*dx,py-b-u*dy)
nets={int(a):b for a,b in re.findall(r'\(net (\d+) "([^"]*)"\)',t)}
remove=[]
for m in re.finditer(r'^\(via \(at ([\-\d.]+) ([\-\d.]+)\) \(size [\d.]+\) \(drill [\d.]+\) \(layers [^)]*\) \(net (\d+)\).*$',t,re.M):
    x,y,n=float(m.group(1)),float(m.group(2)),int(m.group(3))
    touch={'F.Cu':0,'B.Cu':0}
    for s in segs:
        if s[6]==n and dps(x,y,*s[:4])<=s[4]/2+0.01: touch[s[5]]+=1
    if touch['F.Cu']==0 or touch['B.Cu']==0:
        print('one-layer via',nets[n],(x,y),touch)
        if touch['F.Cu']>0 and touch['B.Cu']==0: remove.append(m.group(0))
for l in remove: t=t.replace(l+'\n','',1)
print('removed redundant F.Cu-only signal vias:',len(remove))
open('/tmp/repaired4.kicad_pcb','w').write(t)

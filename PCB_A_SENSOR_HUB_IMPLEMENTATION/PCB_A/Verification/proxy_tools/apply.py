import re,pickle,uuid,sys,shutil,os
d=pickle.load(open('/home/claude/route_out.pkl','rb'))
t=open('PCB_A_Sensor_Hub.kicad_pcb').read()
nets={int(a):b for a,b in re.findall(r'\(net (\d+) "([^"]*)"\)',t)}
for line in d['rm']:
    assert line in t; t=t.replace(line+'\n','',1)
LN={0:'F.Cu',1:'B.Cu'}
def U(): return str(uuid.uuid4())
out=[]
for (s,n) in d['new_segs']:
    if abs(s[0]-s[2])<1e-9 and abs(s[1]-s[3])<1e-9: continue
    out.append(f'(segment (start {s[0]:.4f} {s[1]:.4f}) (end {s[2]:.4f} {s[3]:.4f}) (width {s[4]:.3f}) (layer "{LN[s[5]]}") (net {n}) (uuid "{U()}"))')
for (v,n) in d['new_vias']:
    out.append(f'(via (at {v[0]:.4f} {v[1]:.4f}) (size 0.60) (drill 0.30) (layers "F.Cu" "B.Cu") (net {n}) (uuid "{U()}"))')
for (n,w,ex,ey,sx,sy) in d['hooks']:
    if abs(ex-sx)>1e-6 or abs(ey-sy)>1e-6:
        out.append(f'(segment (start {ex:.4f} {ey:.4f}) (end {sx:.4f} {sy:.4f}) (width {w:.3f}) (layer "F.Cu") (net {n}) (uuid "{U()}"))')
# U1 escape stubs (fixed in router as copper) -> need to be in file
import router_stubs
for s in router_stubs.STUBS:
    out.append(f'(segment (start {s[0]:.4f} {s[1]:.4f}) (end {s[2]:.4f} {s[3]:.4f}) (width {s[4]:.3f}) (layer "F.Cu") (net {s[6]}) (uuid "{U()}"))')
z=t.find('(zone ')
t=t[:z]+'\n'.join(out)+'\n'+t[z:]
# remove 3V3 pour (explicit routed copper replaces it)
t=re.sub(r'\(zone \(net 2\) \(net_name "\+3V3_LOGIC"\).*\n','',t)
# mounting hole library ref
t=t.replace('(footprint "MountingHole:MountingHole_3.2mm"','(footprint "PCB_A:MountingHole_3.2mm"')
# silk reference moves
def setref(t,ref,dx,dy):
    pat=re.compile(r'(\(property "Reference" "%s" \(at )[\-\d.]+ [\-\d.]+( [\-\d.]+\))'%ref)
    return pat.sub(lambda m:f'{m.group(1)}{dx} {dy}{m.group(2)}',t,1)
for r in ('R1','R2','R3'): t=setref(t,r,-2.6,0)
for r in ('C1','C2'): t=setref(t,r,0,-1.5)
open(sys.argv[1],'w').write(t)
print('wrote',sys.argv[1],len(t))

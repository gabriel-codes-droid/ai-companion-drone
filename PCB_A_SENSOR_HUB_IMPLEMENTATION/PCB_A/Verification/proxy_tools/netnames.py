import re
t=open('/tmp/repaired4.kicad_pcb').read()
decl=re.findall(r'^\(net (\d+) "([^"]+)"\)$',t,re.M)
maxid=max(int(a) for a,_ in decl)
# 1. schematic-style net names (root-sheet local labels become "/NAME")
t=re.sub(r'\(net (\d+) "([^"/][^"]*)"\)',lambda m:f'(net {m.group(1)} "/{m.group(2)}")',t)
t=re.sub(r'\(net_name "([^"/][^"]*)"\)',lambda m:f'(net_name "/{m.group(1)}")',t)
# 2. explicit unconnected-(...) nets for no-connect pads, as KiCad assigns them
U1N={'17':'SD6','18':'SC6','19':'SD7','20':'SC7'}
new=[];nid=maxid
parts=re.split(r'(?m)^(?=\(footprint )',t); res=[]
for p in parts:
    m=re.search(r'\(property "Reference" "([JU]\d+)"',p)
    if p.startswith('(footprint ') and m:
        ref=m.group(1)
        def f(pm):
            global nid
            num=pm.group(1); line=pm.group(0)
            if '(net ' in line: return line
            nm=U1N.get(num) if ref=='U1' else f'Pin_{num}'
            if nm is None: return line
            nid+=1; name=f'unconnected-({ref}-{nm}-Pad{num})'; new.append((nid,name))
            return line.replace('  (uuid',f' (net {nid} "{name}") (uuid',1)
        p=re.sub(r'\(pad "([^"]*)" smd [^\n]*',f,p)
    res.append(p)
t=''.join(res)
last=re.findall(r'^\(net \d+ "[^"]*"\)$',t,re.M)[-1]
t=t.replace(last+'\n',last+'\n'+'\n'.join(f'(net {i} "{n}")' for i,n in new)+'\n',1)
# 3. mounting holes are board-only (not in schematic)
t=t.replace('(attr exclude_from_pos_files exclude_from_bom) (fp_text reference "H','(attr board_only exclude_from_pos_files exclude_from_bom) (fp_text reference "H')
open('/tmp/repaired5.kicad_pcb','w').write(t)
print('unconnected nets added:',len(new)); print([n for _,n in new][:4],'...',new[-1][1])

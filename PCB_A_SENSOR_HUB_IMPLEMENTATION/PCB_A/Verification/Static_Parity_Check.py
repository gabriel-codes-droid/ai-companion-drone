from pathlib import Path
import re,math,collections

def parse(s):
 t=re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+',s); st=[];root=None
 for x in t:
  if x=='(':
   a=[]
   if st:st[-1].append(a)
   else:root=a
   st.append(a)
  elif x==')':
   if not st:raise ValueError('extra )')
   st.pop()
  else:
   if not st:raise ValueError('stray token')
   if x.startswith('"'):st[-1].append(bytes(x[1:-1],'utf8').decode('unicode_escape'))
   else:st[-1].append(x)
 if st:raise ValueError('unclosed')
 return root
def kids(n,k):return [x for x in n if isinstance(x,list) and x and x[0]==k]
def kid(n,k):
 a=kids(n,k);return a[0] if a else None
base=Path(__file__).resolve().parents[1]/'KiCad_Project'
S=parse((base/'PCB_A_Sensor_Hub.kicad_sch').read_text()); P=parse((base/'PCB_A_Sensor_Hub.kicad_pcb').read_text())
lib=kid(S,'lib_symbols'); defs={}
for sym in kids(lib,'symbol'):
 name=sym[1].split(':')[-1]
 pin_sub=next((x for x in kids(sym,'symbol') if x[1].endswith('_1_1')),None)
 defs[name]={}
 for pin in kids(pin_sub,'pin') if pin_sub else []:
  num=kid(pin,'number')[1]; at=kid(pin,'at'); defs[name][num]=(float(at[1]),float(at[2]))
labels={}
for l in kids(S,'label'):
 at=kid(l,'at');labels[(round(float(at[1]),4),round(float(at[2]),4))]=l[1]
ncs={(round(float(kid(n,'at')[1]),4),round(float(kid(n,'at')[2]),4)) for n in kids(S,'no_connect')}
# board net and pad map
netnames={int(n[1]):n[2] for n in kids(P,'net') if len(n)>2}
bpads={}
for fp in kids(P,'footprint'):
 props={x[1]:x[2] for x in kids(fp,'property')}; ref=props.get('Reference')
 if not ref or ref.startswith('H'):continue
 for pad in kids(fp,'pad'):
  n=kid(pad,'net');bpads[(ref,pad[1])]=netnames.get(int(n[1])) if n else None
errs=[];checked=0
for sym in kids(S,'symbol'):
 lid=kid(sym,'lib_id')[1];key=lid.split(':')[-1];at=kid(sym,'at');x0,y0,ang=float(at[1]),float(at[2]),float(at[3])
 ref=next(x[2] for x in kids(sym,'property') if x[1]=='Reference')
 for num,(px,py) in defs[key].items():
  rad=math.radians(ang);wx=x0+px*math.cos(rad)-(-py)*math.sin(rad);wy=y0+(-py)*math.cos(rad)+px*math.sin(rad)
  pos=(round(wx,4),round(wy,4));label=labels.get(pos);ncp=pos in ncs;boardnet=bpads.get((ref,num),'MISSING_PAD')
  if isinstance(boardnet,str) and boardnet!='MISSING_PAD':
   boardnet=None if boardnet.startswith('unconnected-') else boardnet.lstrip('/')  # KiCad-style names: /NET and unconnected-(...)
  checked+=1
  if label:
   if boardnet!=label:errs.append((ref,num,'net mismatch',label,boardnet,pos))
  elif ncp:
   if boardnet is not None:errs.append((ref,num,'NC mismatch',None,boardnet,pos))
  else:errs.append((ref,num,'no label/no NC',None,boardnet,pos))
print('pins checked',checked,'parity errors',len(errs))
for e in errs[:50]:print(e)
if errs:raise SystemExit(1)

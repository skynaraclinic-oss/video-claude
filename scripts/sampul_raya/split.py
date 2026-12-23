import re,json
import genl as G
out=[]
def go(panel,body,tr):
    p=re.split(r'<!--L:(.*?)-->',body); assert not p[0].strip(),p[0][:80]
    for n,b in zip(p[1::2],p[2::2]): out.append((panel,n,G.g(b,tr)))
go('Penutup atas','<!--L:Hiasan penutup-->'+G.flap(),'translate(0 0)'); go('Belakang',G.back(),'translate(0 0)'); go('Depan',G.front(),'translate(80 25)')
json.dump([[a,b] for a,b,_ in out],open('layers.json','w'))
for i,(a,b,c) in enumerate(out): open(f'L{i}.html','w').write(G.page(c).replace('background:#fff','background:transparent'))
open('Lall.html','w').write(G.page(''.join(c for *_,c in out)).replace('background:#fff','background:transparent'))
print(len(out),[b for _,b,_ in out])

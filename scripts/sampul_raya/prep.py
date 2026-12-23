import json,numpy as np,pymupdf
from PIL import Image
from gen import TPL
W,H=4075,4571
L=json.load(open('layers.json')); meta=[]
for i,(g,n) in enumerate(L):
    im=Image.open(f'L{i}.png').convert('RGBA').crop((0,0,W,H)); b=im.getchannel('A').getbbox(); im.crop(b).tobytes(); open(f'L{i}.raw','wb').write(im.crop(b).tobytes()); meta.append([g,n,*b])
json.dump(meta,open('meta.json','w'))
px=pymupdf.open(TPL)[0].get_pixmap(dpi=600,alpha=True); 
a=Image.frombytes('RGBA',(px.width,px.height),px.samples); c=Image.new('RGBA',(W,H)); c.paste(a,(0,0)); print(a.size); b=c.getchannel('A').getbbox(); open('tpl.raw','wb').write(c.crop(b).tobytes()); json.dump(b,open('tplb.json','w'))
bg=Image.new('RGBA',(W,H),(255,255,255,255)); w=round(164.5/25.4*600); bg.paste((0xFA,0xEB,0xD9,255),(0,0,w,H)); bg.alpha_composite(Image.open('Lall.png').convert('RGBA').crop((0,0,W,H))); bg.save('flat.png'); open('flat.raw','wb').write(bg.tobytes())

from gen import *
def dpath(it):
    s='';last=None
    for i in it['items']:
        if i[0]=='l': a,b=i[1],i[2]; s+=('' if last==a else f'M{F(a.x*K)},{F(a.y*K)}')+f'L{F(b.x*K)},{F(b.y*K)}'; last=b
        elif i[0]=='c':
            a,b,c,d=i[1:5]; s+=('' if last==a else f'M{F(a.x*K)},{F(a.y*K)}')+f'C{F(b.x*K)},{F(b.y*K)} {F(c.x*K)},{F(c.y*K)} {F(d.x*K)},{F(d.y*K)}'; last=d
        elif i[0]=='re': q=i[1]; s+=f'M{F(q.x0*K)},{F(q.y0*K)}H{F(q.x1*K)}V{F(q.y1*K)}H{F(q.x0*K)}Z'
    return s
cut=dpath(D[60])
A=art().replace('#B9792F','url(#met)')
sh='<filter id="s" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx=".5" dy="1.2" stdDeviation="1.4" flood-color="#5b3517" flood-opacity=".38"/></filter><filter id="s2" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy=".6" stdDeviation=".6" flood-color="#5b3517" flood-opacity=".35"/></filter>'
flapo=poly(D[60]); flapo=flapo[(flapo[:,1]<25.01)&(flapo[:,0]>79.9)&(flapo[:,0]<159.6)]
flapo=flapo[np.argsort(np.arctan2(flapo[:,1]-26,flapo[:,0]-119.75))]
bo=poly(D[60]); bo=bo[(bo[:,1]>178.9)]; bo=bo[np.argsort(-np.arctan2(bo[:,1]-178,bo[:,0]-119.75))]
arc=dpath(D[59]); 
def nested(x,y,vb,w,h,body): return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{vb}">{body}</svg>'
m=f'<defs>{sh}<linearGradient id="met" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="16" y2="22" spreadMethod="reflect"><stop offset="0" stop-color="#A86A1F"/><stop offset=".45" stop-color="#D9A24C"/><stop offset=".7" stop-color="#F6DD9C"/><stop offset="1" stop-color="#C08530"/></linearGradient><linearGradient id="bgm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E4CFC0"/><stop offset="1" stop-color="#CDB2A0"/></linearGradient><clipPath id="fl"><path d="{pts2d(flapo,True)}"/></clipPath><clipPath id="bf"><path d="{pts2d(bo,True)}"/></clipPath><clipPath id="slit"><path d="M0,20H80V41.5L57.63,40.71A62,62 0 0 0 22.87,40.71L0,41.5Z"/></clipPath></defs><rect width="200" height="184" fill="url(#bgm)"/>'
m+=f'<g filter="url(#s)">'+nested(15,15,'80 25 79.5 154',79.5,154,A)+'</g>'
inner=A+f'<g filter="url(#s2)" ><g transform="rotate(180 80 179)"><g clip-path="url(#bf)">{A}</g></g></g>'
inner+=f'<g clip-path="url(#slit)"><g filter="url(#s2)"><g transform="rotate(180 80 25)"><g clip-path="url(#fl)">{A}</g></g></g></g>'+path(arc,'none','#c9a88a',.25)
m+=f'<g filter="url(#s)">'+nested(105.5,15,'0.5 25 79.5 154',79.5,154,inner)+'</g>'
open('mock.html','w').write(page(m,200,184))

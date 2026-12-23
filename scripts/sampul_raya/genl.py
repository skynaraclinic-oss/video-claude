import math,sys,random
import numpy as np, pymupdf
from shapely.geometry import Polygon, LineString
random.seed(4)
TPL='/root/.claude/uploads/6e1fc699-2942-5df2-a4fa-a319279c3729/305c542c-SAMPUL_RAYA_TEMPLETE_MENEGAK-MP101.pdf'
K=25.4/72
BG='#FAEBD9'; BG2='#F6E1C8'; BR='#5B3517'; G1='#B9792F'; G2='#E0AE62'; G3='#F3D49B'; GD='#96591D'
F=lambda v:f'{v:.3f}'
def pts2d(p,close=False): return 'M'+' L'.join(F(x)+','+F(y) for x,y in p)+('Z' if close else '')
def smooth(p,close=False):
    p=[np.array(q,float) for q in p]; n=len(p); s=f'M{F(p[0][0])},{F(p[0][1])}'
    for i in range(n if close else n-1):
        a=p[(i-1)%n] if close or i>0 else p[i]; b=p[i]; c=p[(i+1)%n]; d=p[(i+2)%n] if close or i+2<n else c
        c1=b+(c-a)/6; c2=c-(d-b)/6
        s+=f' C{F(c1[0])},{F(c1[1])} {F(c2[0])},{F(c2[1])} {F(c[0])},{F(c[1])}'
    return s+('Z' if close else '')
def path(d,fill='none',stroke='none',w=0,extra=''): return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'
def g(s,t): return f'<g transform="{t}">{s}</g>'
FO='#B9792F'
def flower(R):
    """foil-safe: solid petals, veins knocked out (>=0.28mm), gaps between petals"""
    o=''
    def petal(L,W,seed):
        def half(t): return W*(math.sin(math.pi*min(t,1)**1.25*0.80)**0.85)*0.98
        out=[(-half(i/14*.86)-0.03*W*math.sin(i/14*13+seed)*i/14,-L*i/14*.86) for i in range(15)]
        w=half(0.86); top=[]
        for i in range(1,12):
            a=math.pi*(1-i/12); ruff=1+0.10*math.sin(i*2.1+seed)
            top.append((w*math.cos(a),-L*0.86-L*0.15*math.sin(a)*ruff+(0.022*L if i%3==0 else 0)))
        rt=[(half(i/14*.86)+0.03*W*math.sin(i/14*13+seed*2)*i/14,-L*i/14*.86) for i in range(14,0,-1)]
        s=path(smooth(out+top+rt,True),FO,BG,0.6)
        for m in range(-3,4):
            f=m/3.9; a0=.30 if m%2==0 else .46; ln=.88-.07*abs(f)-(.05 if m%2 else 0)
            q=[(f*half(t)*0.92,-L*t) for t in np.linspace(a0,ln,8)]
            s+=path(smooth(q),'none',BG,0.3)
        return s
    for i,a in enumerate([144,-144,72,-72,0]): o+=g(petal(R,R*0.415,i+1),f'rotate({a+8})')
    c=[(0,0),(R*.05,-R*.2),(R*.03,-R*.40),(R*.09,-R*.60)]
    o+=f'<circle r="{F(R*.13)}" fill="{BG}"/>'+path(smooth(c),'none',BG,1.5)
    for dx,dy in((-.06,-.36),(.13,-.40),(-.05,-.50),(.17,-.53),(-.02,-.64),(.10,-.71),(.20,-.65)):
        o+=f'<circle cx="{F(R*dx)}" cy="{F(R*dy)}" r=".72" fill="{BG}"/>'
    o+=path(smooth(c),'none',FO,.7)+f'<circle r="{F(R*.085)}" fill="{FO}"/>'
    for dx,dy in((-.06,-.36),(.13,-.40),(-.05,-.50),(.17,-.53),(-.02,-.64),(.10,-.71),(.20,-.65)):
        o+=f'<circle cx="{F(R*dx)}" cy="{F(R*dy)}" r=".36" fill="{FO}"/>'
    return o
def leaf(L,W=None,veins=True):
    W=W or L*.2
    d=f'M0,0 C{F(-W*1.5)},{F(-L*.3)} {F(-W*.9)},{F(-L*.75)} 0,{F(-L)} C{F(W*1.1)},{F(-L*.7)} {F(W*1.3)},{F(-L*.25)} 0,0Z'
    s=path(d,FO,BG,.3)
    if L>4: s+=path(f'M0,{F(-L*.14)} Q{F(W*.12)},{F(-L*.5)} 0,{F(-L*.8)}','none',BG,.28)
    if L>6:
        for t in(.28,.46):
            for q in(-1,1): s+=path(f'M0,{F(-L*t)} L{F(q*W*.62)},{F(-L*(t+.14))}','none',BG,.26)
    return s
def at(s,x,y,r=0,k=1): return g(s,f'translate({F(x)} {F(y)}) rotate({r}) scale({k})')
def bez(p,n=60):
    p=np.array(p,float); t=np.linspace(0,1,n)[:,None]
    return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
def branch(ctrl,leaves,w=.34,tip=5):
    """leaves: (t, side, length)"""
    q=bez(ctrl); s=path(smooth(list(q[::6])+[q[-1]]),'none','#B9792F',w)
    for t,side,L in leaves:
        i=min(int(t*59),58); d=q[i+1]-q[i]; a=math.degrees(math.atan2(d[0],-d[1]))
        s+=at(leaf(L),q[i][0],q[i][1],a+side*48)
    d=q[-1]-q[-2]; s+=at(leaf(tip),q[-1][0],q[-1][1],math.degrees(math.atan2(d[0],-d[1])))
    return s
def berries(x,y,r,k=1):
    s=''
    for a,l in((-35,3),(0,3.8),(32,3)):
        X=l*math.sin(math.radians(a));Y=-l*math.cos(math.radians(a))
        s+=path(f'M0,0 Q{F(X*.2)},{F(Y*.6)} {F(X)},{F(Y)}','none',G1,.28/(k*(.78 if k==.7 else 1)))+f'<circle cx="{F(X)}" cy="{F(Y)}" r=".5" fill="{G1}"/>'
    return at(s,x,y,r,k)
def star(R,w=.32):
    s=''
    def p(L,W): return f'M0,0 C{F(-W)},{F(-L*.35)} {F(-W*.75)},{F(-L*.6)} 0,{F(-L)} C{F(W*.75)},{F(-L*.6)} {F(W)},{F(-L*.35)} 0,0Z'
    for a in(45,135,225,315): s+=g(path(p(R*.68,R*.27),BG,'#B9792F',w),f'rotate({a})')
    for a in(0,90,180,270): s+=g(path(p(R,R*.27),BG,'#B9792F',w),f'rotate({a})')
    return s
def divider(x,y,L=17):
    s=''
    for q in(-1,1):
        s+=f'<path d="M{F(q*2.6)},0H{F(q*L)}" stroke="{G1}" stroke-width=".28"/><circle cx="{F(q*2.7)}" r=".38" fill="{G1}"/>'
    return at(s+star(1.8,.26),x,y)
def text(x,y,t,size,fam,fill=BR,ls=0,w=400,extra=''):
    # letter-spacing adds trailing space: recentre
    return f'<text x="{F(x+ls/2)}" y="{F(y)}" font-family="{fam}" font-size="{size}" fill="{fill}" letter-spacing="{ls}" font-weight="{w}" text-anchor="middle" {extra}>{t}</text>'
def wordmark(x,y,s):
    # official wordmark layout: enlarged N hanging below the baseline
    return LOGO(x,y,s)
def LOGO(x,y,s):
    a=f'<text x="{F(x)}" y="{F(y)}" font-family="Cinzel" font-weight="700" font-size="{s}" fill="{BR}" text-anchor="middle">SKY<tspan font-size="{F(s*1.27)}" dx="{F(-s*.07)}" dy="{F(s*.07)}">N</tspan><tspan dx="{F(-s*.1)}" dy="{F(-s*.07)}">ARA</tspan></text>'
    return a+text(x,y+s*1.14,'CLINIC',s,'Cinzel',BR,0,700)
def mosque():
    G='#B9792F'; s=''
    L=lambda d,w=.45,f='none':path(d,f,G,w)
    # minarets
    def minaret(x,b):
        q=f'<rect x="{x-2.1}" y="-22" width="4.2" height="{22+b}" fill="{BG}"/>'
        q+=L(f'M{x-2},{b}V-13.5H{x+2}V{b}',.5)+L(f'M{x-.7},{b}V-11.5a.7,.9 0 0 1 1.4,0V{b}',.34)
        q+=L(f'M{x-2.7},-13.9H{x+2.7}M{x-2.4},-14.7H{x+2.4}',.55)
        q+=L(f'M{x-1.7},-15V-20.3M{x+1.7},-15V-20.3M{x-.55},-15V-19a.55,.8 0 0 1 1.1,0V-15',.4)
        q+=L(f'M{x-2.4},-20.6H{x+2.4}',.6)
        q+=L(f'M{x-1.8},-20.9C{x-2.3},-23.2 {x-.6},-24 {x},-25.4C{x+.6},-24 {x+2.3},-23.2 {x+1.8},-20.9Z',.42)
        q+=L(f'M{x},-25.4V-28',.3)+f'<circle cx="{x}" cy="-26.1" r=".42" fill="{G1}"/>'
        return q
    s+=minaret(-21,2)+minaret(21,2)
    # body
    s+=L('M-15.5,3V-6.2H-7M15.5,3V-6.2H7',.5,'none')+L('M-16.3,-6.7H-7M16.3,-6.7H7',.8)
    for x in(-13,-9.4,9.4,13): s+=L(f'M{x-1.2},3V-2C{x-1.2},-3.3 {x-.3},-3.7 {x},-4.5C{x+.3},-3.7 {x+1.2},-3.3 {x+1.2},-2V3',.38)
    s+=L('M-7,3V-8.4H7V3',.55)
    s+=L('M-3.2,3V-2.4C-3.2,-4.6 -.8,-5.4 0,-7C.8,-5.4 3.2,-4.6 3.2,-2.4V3',.6)+L('M-2.2,3V-2.1C-2.2,-3.8 -.5,-4.4 0,-5.5C.5,-4.4 2.2,-3.8 2.2,-2.1V3',.34)
    # drum
    s+=L('M-11,-8.6H11',.8)+L('M-10.4,-11.4H10.4',.6)
    for i in range(-7,8): s+=L(f'M{i*1.42},-8.9V-11.2',.36)
    # dome
    dome='M-10.6,-11.8C-13.6,-17.5 -8.2,-21.6 -4.2,-23.6C-1.8,-24.8 -.6,-25.6 0,-27C.6,-25.6 1.8,-24.8 4.2,-23.6C8.2,-21.6 13.6,-17.5 10.6,-11.8Z'
    s+=f'<clipPath id="dm"><path d="{dome}"/></clipPath>'
    lat=''
    for k in range(-7,8):
        for q in(-1,1):
            c=[]
            for t in np.linspace(0,1,14):
                ph=(k/7+q*t*.75)*math.pi/1.35
                if abs(ph)<=math.pi/2: 
                    r=12*math.cos((t**1.35)*math.pi/2*.97)+.1
                    c.append((r*math.sin(ph),-11.8-15*t))
            if len(c)>1: lat+=path(smooth(c),'none',G1,.33)
    s+=f'<g clip-path="url(#dm)">{lat}</g>'+L(dome,.62)
    s+=L('M0,-27V-31',.4)+f'<circle cy="-28.3" r=".75" fill="{G1}"/><circle cy="-29.8" r=".45" fill="{G1}"/>'
    # crescent
    s+=at(f'<path d="M1.6,-3.1A3.3,3.3 0 1 0 3.1,1.3A2.75,2.75 0 1 1 1.6,-3.1Z" fill="#B9792F"/>',0,-34.2,0,1)
    return s
def corner(s=1):
    G='#B9792F'; q=path('M0,20V0H22','none',G,.5/s)
    q+=path('M1.8,15.5V11.5L3.4,10.2V6.6L5.6,5.6L6.6,3.4H10.2L11.5,1.8H17.5','none',G,max(.36,.28/s))
    q+=path('M1.8,8.4L4.4,8.4L4.4,4.4L8.4,4.4L8.4,1.8M1.8,1.8L5.6,5.6','none',G,.28/s)
    return q+f'<circle cx="1.8" cy="17" r=".45" fill="{G1}"/><circle cx="19" cy="1.8" r=".45" fill="{G1}"/>'

# ---------- FRONT (panel x80-159.5, y25-179) ----------
def front():
    cx=39.75; s=''
    def arch(i):
        R=73.2-i; T=10+i*1.5; A=41
        half=f'C{cx+2.4},{T+7.2} {cx+11},{T+11} {cx+17.5},{T+14.5} C{cx+24.5-i*.5},{T+18.5} {cx+28.2-i},{A-10} {cx+28.6-i},{A-3} C{R-1.5},{A-2} {R},{A+2.5} {R},{A+8}'
        r=f'M{cx},{T}'+half+f'V{143-i}'
        return r
    s+='<!--L:Lengkung-->'
    for i,w in((0,.62),(1.5,.32)):
        s+=path(arch(i),'none','#B9792F',w)+g(path(arch(i),'none','#B9792F',w),f'translate({2*cx} 0) scale(-1 1)')
    s+=path(f'M{cx},5.2V10','none',G1,.4)+f'<circle cx="{cx}" cy="5.2" r=".6" fill="{G1}"/>'
    s+='<!--L:Bingkai sudut-->'
    s+=at(corner(),73.3,6.2,90)
    s+=path('M6.2,22V6.2H26','none','#B9792F',.5)+path('M73.3,137V147.8H52','none','#B9792F',.5)
    # bottom scene
    s+='<!--L:Masjid-->'
    s+=at(mosque(),35.5,134.5,0,.86)
    s+='<!--L:Bukit-->'
    hill='M6.3,130.5C20,127.5 33,137 46,147.6L6.3,147.6Z'
    s+=path('M36,141.5C46,136 58,133.5 73,135L73,147L36,147Z',BG)+path('M37.5,141.2C45,136.6 54,134.4 62,134.4','none','#B9792F',.45)
    s+=path('M6.3,130.5C20,128 34,136 47.5,146.8L6.3,147.4Z',BG)
    s+=path('M6.3,130.1C21,127.6 34,135.6 47.5,146.8C34,137.4 21,129.8 6.3,131.6Z','#B9792F')
    s+=path('M6.3,134.8C19,133 30,138.4 42,146.2C30,139.6 19,134.4 6.3,135.7Z','#B9792F')
    s+='<!--L:Sudut bawah kiri-->'
    s+=at(corner(.62),6.2,147.8,-90,.62)
    s+='<!--L:Dahan bukit-->'
    s+=branch([(37,146),(31,141.4),(26,141),(20,142)],[(.35,1,3.4),(.35,-1,3.2),(.7,1,3),(.75,-1,3)],.26,3.4)
    # bottom right flora
    s+='<!--L:Dahan kanan atas-->'
    s+=branch([(64,126),(61,117),(67.5,111),(66.5,103)],[(.15,-1,7.5),(.2,1,8),(.5,-1,5.8),(.55,1,6.2),(.82,-1,4.6),(.84,1,4.6)],.4,5.8)
    s+=berries(63.6,115.5,-45,.9)
    s+='<!--L:Dahan kanan bawah-->'
    s+=branch([(56,137),(50,143),(43,144.5),(36.5,146)],[(.2,1,7),(.3,-1,5.6),(.65,1,5),(.65,-1,5)],.36,5)
    s+=at(leaf(8.5),63,141,170)+at(leaf(7.5),66.5,140,142)+at(leaf(8),56.5,140,208)+berries(51.5,139,-62,.8)
    s+='<!--L:Bunga raya kanan-->'
    s+=at(flower(12.6),61.5,132.5,-6)
    # top left flora
    s+='<!--L:Dahan kiri atas-->'
    s+=branch([(22,14),(26,10),(29,9),(32,7.6)],[(.3,-1,4.6),(.4,1,5.2),(.75,1,4)],.32,4.6)
    s+='<!--L:Dahan kiri bawah-->'
    s+=branch([(12.5,27),(9.8,34),(9.4,39),(8.8,44)],[(.2,-1,7),(.25,1,6.4),(.6,1,5.4),(.62,-1,5.6)],.36,5.6)
    s+='<!--L:Daun kiri-->'; s+=at(leaf(6.5),10,14,-52)
    s+='<!--L:Bunga raya kiri-->'; s+=at(flower(12.2),17.5,20.5,-14)
    # text
    s+='<!--L:Bintang-->'
    s+=at(star(5.8,.42),cx,28.5)
    s+='<!--L:P:Logo SkyNara-->'
    s+=LOGO(cx,42.6,6.9)
    s+='<!--L:T:tagF-->'
    s+=text(cx,56,'AESTHETIC &#160;·&#160; DERMATOLOGY &#160;·&#160; GENERAL MEDICINE',1.98,'Josefin Sans',BR,.13,600)
    s+='<!--L:Pembahagi-->'
    s+=divider(cx,60)
    s+='<!--L:T:salam-->'; s+=text(cx-2.5,74,'Salam',15.5,'Alex Brush','#B9792F')
    s+='<!--L:T:aidil-->'; s+=text(cx-.6,86.6,'Aidilfitri',16.6,'Alex Brush','#B9792F')
    s+='<!--L:T:maaf-->'
    s+=text(cx,97,'MAAF ZAHIR &amp; BATIN',3.3,'Josefin Sans',BR,.42,600)
    return s
def lantern():
    G='#B9792F'; L=lambda d,w=.4,f='none':path(d,f,G,w); s=L('M0,-7V-1.2',.3)
    s+=''.join(f'<ellipse cy="{y}" rx=".42" ry=".75" fill="none" stroke="{G1}" stroke-width=".3"/>' for y in(-6.3,-5,-3.7,-2.4))
    s+=f'<circle r="1.1" cy="-.6" fill="none" stroke="{G1}" stroke-width=".4"/>'
    s+=L('M-4,5.6C-4,2.8 -1.2,2.4 0,.5C1.2,2.4 4,2.8 4,5.6Z',.45)+L('M-1.9,5.6C-1.9,3.6 -.5,2.8 0,1.4C.5,2.8 1.9,3.6 1.9,5.6',.3)
    s+=L('M-4.9,5.9H4.9M-4.9,14.9H4.9',.75)
    s+=L('M-4.2,6.2V14.6M4.2,6.2V14.6M-1.7,6.2V14.6M1.7,6.2V14.6',.42)
    for x,w in((-2.95,1),(0,1.35),(2.95,1)): s+=L(f'M{x-w},9C{x-w},7.6 {x-.2},7.4 {x},6.7C{x+.2},7.4 {x+w},7.6 {x+w},9',.28)
    s+=f'<path d="M0,9.6C.9,11 1,11.8 .7,12.6H-.7C-1,11.8 -.9,11 0,9.6Z" fill="{G1}"/><rect x="-.7" y="12.8" width="1.4" height="1.8" fill="{G1}"/>'
    s+=L('M-4,15.3C-3.6,17.6 -1.2,18 0,19.6C1.2,18 3.6,17.6 4,15.3',.45)+L('M-1.8,15.3C-1.5,17 -.4,17.6 0,18.6C.4,17.6 1.5,17 1.8,15.3',.3)
    return s+f'<circle cy="20.4" r=".6" fill="{G1}"/><path d="M-.35,21.2H.35L0,23.2Z" fill="{G1}"/>'
IC={}
import json,re
def icon(n):
    d=open(f'f/node_modules/simple-icons/icons/{n}.svg').read(); return re.search(r'<path d="([^"]+)"',d).group(1)
def back():
    cx=40.25; s='<!--L:Tanglung-->'+at(lantern(),cx,48.6,0,.92)
    s+='<!--L:Bintang-->'; s+=at(star(5.2,.38),cx,78.5)
    s+='<!--L:P:Logo SkyNara-->'; s+=LOGO(cx,92,6.9)
    s+='<!--L:T:tagB-->'; s+=text(cx,107.4,'AESTHETIC &#160;·&#160; DERMATOLOGY &#160;·&#160; GENERAL MEDICINE',1.98,'Josefin Sans',BR,.13,600)
    s+='<!--L:Pembahagi-->'; s+=divider(cx,112)
    s+='<!--L:Kotak website-->'
    s+=f'<rect x="{cx-25}" y="117.6" width="50" height="7.6" rx="3.8" fill="none" stroke="#B9792F" stroke-width=".35"/>'
    gl=''.join(path(d,'none',BR,.24) for d in('M-1.9,0H1.9','M0,-1.9V1.9','M-1.65,-1H1.65','M-1.65,1H1.65'))+f'<circle r="1.9" fill="none" stroke="{BR}" stroke-width=".28"/><ellipse rx=".95" ry="1.9" fill="none" stroke="{BR}" stroke-width=".24"/>'
    s+='<!--L:P:Ikon website-->'; s+=at(gl,cx-19,121.4)
    s+='<!--L:T:web-->'; s+=text(cx+2.6,122.6,'www.skynaraclinic.com',3.6,'Josefin Sans',BR,.06,400)
    s+='<!--L:T:ig-->'
    s+=text(cx,130.9,'@skynaraclinicseremban',3.3,'Josefin Sans',BR,.06,600)
    s+='<!--L:P:Ikon media sosial-->'
    for i,n in enumerate(('instagram','FB','tiktok')):
        d='M14.5,24V13.6h3.5l.55-4.1H14.5V6.9c0-1.2.33-2 2-2h2.15V1.23C18.3,1.18 17,1.07 15.55,1.07c-3.1,0-5.22,1.9-5.22,5.37V9.5H6.8v4.1h3.53V24Z' if n=='FB' else icon(n)
        s+=g(f'<path d="{d}" fill="{BR}"/>',f'translate({F(cx-2.2+(i-1)*10)} 133.6) scale({4.4/24})')
    # bottom ornament, baseline 161.4
    def side():
        q=path(f'M0,-1.5C5,-1.2 9,-9.5 17,-9C24,-8.6 27,-3.5 33.6,-.4','none','#B9792F',.55)
        q+=path(f'M4,-1C8,-2.6 11,-7.6 17,-7.5C22.5,-7.4 26,-3 31,-.4','none','#B9792F',.28)
        q+=path('M33.6,-16C28.6,-13.6 26,-10.5 24.6,-6.8','none','#B9792F',.5)+path('M33.6,-13.6C30,-11.6 27.8,-9 26.4,-5.6','none','#B9792F',.28)+path('M33.6,-16V-.4H9','none','#B9792F',.45)
        q+=branch([(11,-1.6),(15,-4.4),(18,-4.2),(22.5,-3)],[(.25,-1,2.4),(.5,1,2.2),(.5,-1,2.3),(.8,-1,2)],.28,2.4)
        q+=branch([(32.3,-1.6),(31.8,-4),(32,-6),(31.4,-8)],[(.4,-1,2.2),(.7,-1,1.8)],.28,2.2)
        return q
    s+='<!--L:Hiasan bawah-->'
    y=161.4
    s+=at(side(),cx,y)+g(side(),f'translate({cx} {y}) scale(-1 1)')
    P=lambda L,W:f'M0,0C{-W},{-L*.35} {-W*.8},{-L*.65} 0,{-L}C{W*.8},{-L*.65} {W},{-L*.35} 0,0Z'
    lot=''
    for a,L,W in((-78,9,1.9),(78,9,1.9),(-48,9,3.2),(48,9,3.2),(-24,10.5,3.4),(24,10.5,3.4),(0,13,3.6)): lot+=g(path(P(L,W),BG,'#B9792F',.45)+path(f'M0,-1.5V{-L*.55}','none',G1,.32),f'rotate({a})')
    return s+'<!--L:Bunga teratai-->'+at(lot,cx,y-3.4,0,.95)
# ---------- TOP FLAP, drawn as seen when folded (fold at y=0, tip down) ----------
def tplpaths():
    p=pymupdf.open(TPL)[0]; return p.get_drawings()
def poly(it):
    q=[]
    for i in it['items']:
        if i[0]=='l': c=[i[1],i[2]]; b=[(a.x,a.y) for a in c]
        elif i[0]=='c': b=[tuple(z) for z in bez([(a.x,a.y) for a in i[1:5]],24)]
        else: continue
        q+=b
    return np.array(q)*K
D=tplpaths()
def flap():
    q=poly(D[62]); q=q[(q[:,1]<23.9)&(q[:,0]>80)&(q[:,0]<158.6)]
    q=q[np.argsort(np.arctan2(q[:,1]-26,q[:,0]-119.75))]
    pg=Polygon([(81.5,30)]+[tuple(a) for a in q]+[(158,30)]).buffer(0); s=''
    for off,w in((.5,.6),(1.6,.28)):
        r=pg.buffer(-off); c=np.array(r.exterior.coords); c=c[(c[:,1]<23.6)&(c[:,1]>2)]
        c=c[np.argsort(np.arctan2(c[:,1]-26,c[:,0]-119.75))]
        s+=path(pts2d(c),'none','#B9792F',w)
    def orn():
        q=branch([(7,-3),(14,-10.5),(20,-10),(29,-4.2)],[(.12,-1,3.6),(.28,1,3.4),(.35,-1,3.6),(.55,1,3.6),(.6,-1,3.4),(.82,1,3),(.82,-1,3)],.32,4)
        q+=path('M12.5,-7.2C10.5,-11.5 15.5,-14.6 18,-12.4','none','#B9792F',.4)+path('M20.5,-9.4C24.5,-12.6 27.8,-9.4 25.8,-6.9','none','#B9792F',.4)
        return q+berries(21,-5.2,170,.7)
    s+=at(orn(),119.75,24.3,0,.78)+g(orn(),'translate(119.75 24.3) scale(-.78 .78)')
    return s+at(star(3.3,.3),119.75,19.2)
def bflap():
    return at(divider(0,0,24),119.75,185.6,180)
FN={'Cinzel':('cinzel',700),'Alex Brush':('alex-brush',400),'Josefin Sans':('josefin-sans',600)}
def css():
    s=''
    for n,(d,w) in list(FN.items())+[('Josefin Sans',('josefin-sans',400))]:
        s+=f"@font-face{{font-family:'{n}';font-weight:{w};src:url('f/node_modules/@fontsource/{d}/files/{d}-latin-{w}-normal.woff2')}}"
    return s
def gr(i,a,st,u=''): 
    return f'<linearGradient id="{i}" {a}>'+''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o,c in st)+'</linearGradient>'
def defs():
    U='gradientUnits="userSpaceOnUse"'
    m=[(0,G1),(.25,'#CF9445'),(.5,G1),(.75,'#D9A052'),(1,G1)]
    return '<defs>'+gr('gh',f'{U} x1="0" y1="0" x2="60" y2="150" ',[(0,G1),(.2,'#DDA557'),(.4,G1),(.6,'#DDA557'),(.8,G1),(1,'#DDA557')])+gr('gb',f'{U} x1="0" y1="0" x2="18" y2="14" spreadMethod="reflect"',[(0,'#A9682A'),(1,'#CE9242')])+gr('gv',f'{U} x1="0" y1="0" x2="9" y2="14" spreadMethod="reflect"',[(0,'#A9682A'),(1,'#CB8E40')])+gr('gt',f'x1="0" y1="0" x2="1" y2="1"',[(0,'#8A4F1A'),(.5,'#B9772F'),(1,'#8A4F1A')])+f'<linearGradient id="leaf" x1="0" y1="1" x2=".6" y2="0"><stop offset="0" stop-color="{G1}"/><stop offset="1" stop-color="{G2}"/></linearGradient><linearGradient id="pet" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#B4702A"/><stop offset=".35" stop-color="#DBA455"/><stop offset="1" stop-color="#F2D19A"/></linearGradient></defs>'
def art(): return f'<rect width="164.5" height="193.5" fill="{BG}"/>'+g(front(),'translate(80 25)')+back()+flap()
def page(body,w=172.5,h=193.5,vb=None):
    return f'<!doctype html><meta charset=utf8><title>Sampul Raya SkyNara</title><style>{css()}@page{{size:{w}mm {h}mm;margin:0}}html,body{{margin:0;background:#fff}}svg{{display:block;width:{w}mm;height:{h}mm}}</style><svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb or f"0 0 {w} {h}"}">{defs()}{body}</svg>'
def mode(m,s=None):
    s=s or art()
    if m=='foil': return s.replace(BR,'none').replace(BG,'#FFFFFF').replace('#B9792F','#000000')
    if m=='print': return s.replace('#B9792F','none')
    return s

"""Carol of the Bells | animated typographic Christmas tree.
Run with: python carol.py --silent    or    python carol.py --stills 0 7 28
"""
from pathlib import Path
import math, os, sys, subprocess as sp, ctypes as ct, glob, time
from functools import lru_cache
import numpy as np
from numpy import sin, cos, pi, exp, sqrt
from PIL import Image, ImageFont, ImageDraw
import cv2 as cv
cv.setNumThreads(2)
ROOT = Path(__file__).absolute().parent
FPS, LENGTH = 30, 35
W, H = 1080, 1360
X0, Y0 = 521, 171
F = np.float32
def compile_engine():
    lib = ROOT/('light.dll' if os.name=='nt' else 'light.so')
    if not lib.exists() or lib.stat().st_mtime < (ROOT/'light.cpp').stat().st_mtime:
        if os.name=='nt':
            vs=glob.glob(r'C:\Program Files*\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat')
            if not vs: raise RuntimeError('Install the Microsoft C++ x64 build tools.')
            bat=ROOT/'compile.cmd'
            bat.write_text('@call "'+vs[-1]+'"\n@cl /nologo /O2 /fp:fast /LD light.cpp /Fe:light.dll\n')
            sp.run(['cmd','/c',bat.name],cwd=ROOT,check=True)
        else:
            sp.run('c++ -O3 -ffast-math -shared -fPIC light.cpp -o light.so'.split(),cwd=ROOT,check=True)
    return ct.CDLL(str(lib))
engine=compile_engine()
def ptr(x): return ct.c_void_p(x.ctypes.data)
def sat(x):return np.clip(x,0.,1.)
def ease(a,b,x):
    p=sat((x-a)/(b-a))
    return p*p*(3-2*p)
def pulse(t,center,width):return exp(-((t-center)/width)**2)
def rgb(*v):return np.array(v,F)
def font(name,size):
    try:
        return ImageFont.truetype(name,size)
    except OSError:
        fallback={'GARAIT.TTF':'timesi.ttf','consola.ttf':'DejaVuSansMono.ttf','consolai.ttf':'DejaVuSansMono-Oblique.ttf','consolab.ttf':'DejaVuSansMono-Bold.ttf'}
        try:
            return ImageFont.truetype(fallback[name],size)
        except OSError:
            return ImageFont.truetype('DejaVuSerif-Italic.ttf' if name=='GARAIT.TTF' else 'DejaVuSansMono.ttf',size)
rng=np.random.default_rng(20261225)
rand=rng.random
def ids(s,n):
    return np.array([CHARS.index(c) for c in s],np.int32)[rng.integers(len(s),size=n)]
CHARS=".*:+o%$@#&×01<>!^~/\\|{}[]vxyλπ−✦"
@lru_cache(None)
def alphabet(sz):
    # Two-pixel margins leave room for subpixel blending
    a=sz+4+(sz%2)
    letters=[]
    f=font('consolab.ttf',sz*3)
    for c in CHARS:
        im=Image.new('L',(3*a,3*a))
        d=ImageDraw.Draw(im)
        if c=='✦':
            m=a*1.5
            d.polygon([(m,3),(m+2,m-2),(3*a-3,m),(m+2,m+2),(m,3*a-3),(m-2,m+2),(3,m),(m-2,m-2)],255)
        else:
            x,y,r,b=f.getbbox(c)
            d.text(((3*a-r-x)/2,(3*a-y-b)/2),c,255,font=f)
        letters.append(np.asarray(im.resize((a,a),Image.Resampling.LANCZOS)))
    table=np.array(letters,F)/255.
    table[table<.045]=0
    return table,a
def letters(x,y,c,ii,sz):
    xy=np.ascontiguousarray(np.column_stack((x,y)),F)
    c=np.ascontiguousarray(np.broadcast_to(c,(len(ii),3)),F)
    ii=np.ascontiguousarray(ii,np.int32)
    atlas,n=alphabet(sz)
    engine.glyphs(ptr(screen),W,H,ptr(xy),ptr(c),ptr(ii),ptr(atlas),n*n,len(ii),n)
@lru_cache(None)
def halos(r,shape):
    y,x=np.mgrid[-r:r+1,-r:r+1].astype(F)/r
    d=x*x+y*y
    if shape=='star':
        p=exp(-6*sqrt(d))*.44+exp(-75*d)
        for t in (0,pi/4):
            a=abs(x*cos(t)+y*sin(t))
            b=abs(y*cos(t)-x*sin(t))
            p+=(exp(-a*92-b*3.9)+exp(-b*92-a*4.4))*(.92 if not t else .35)
    else:p=exp(-5*d)
    return (p*sat(8-8*d))[:,:,None].astype(F)
def add_at(a,x,y):
    h,w=a.shape[:2]; i=int(x)-w//2;j=int(y)-h//2
    l,r=max(i,0),min(i+w,W); top,b=max(0,j),min(j+h,H)
    if l<r and b>top: screen[top:b,l:r]+=a[top-j:b-j,l-i:r-i]
def halo(x,y,r,c,star=False):
    add_at(halos(r,'star' if star else 'light')*np.asarray(c,F),round(x),round(y))
def sky():
    y,x=np.mgrid[0:H,0:W].astype(F)
    p=exp(-((x-516)/490)**2-((y-645)/690)**2)
    bg=rgb(1,3,9)+p[:,:,None]*rgb(1,11,19)
    bg+=exp(-((x-530)/370)**2-((y-1164)/40)**2)[:,:,None]*rgb(1,10,14)
    return bg.astype(F)
back=sky()
def fir():
    # A branch is a curved 3-D spine with alternating lateral sprays.
    allp=[]
    for layer in range(10):
        f=layer/9
        h=203+f*745
        radius=57+391*f**.91
        phase=layer*2.39
        count=9+int(f*10)
        for j in range(count):
            angle=2*pi*j/count+phase+rand()*.16
            ca,sa=cos(angle),sin(angle)
            length=radius*(.86+.19*rand())
            slope=(68+149*f)*(.84+.29*rand())
            N=int(7+length/20)
            bend=(rand()-.5)*.24
            for k in range(N):
                u=(k+.55+rand()*.34)/N
                side=1 if k%2 else -1
                n=int(13+f*9)
                v=rand(n)
                l=(.64+.53*rand())*(1-.64*u)*(20+83*f)
                jitter=rng.normal(size=n)
                s=u+(.07+.12*rand())*v
                rho=s*length
                tang=side*v*l+length*bend*u*u+jitter*(3+f*5)
                dy=slope*(u*1.12-u**6*.28)+l*v*(.59+.14*rand())-(.29*v**4)*l
                dy+=(4+f*8)*jitter+rand(n)*11
                xx=ca*rho-sa*tang
                zz=sa*rho+ca*tang
                yy=h+dy+zz*.081
                tone=(.13+rand(n)**2*1.14)*(.43+.62*u)*(.75+.42*v)*(.64+.36*sa)
                frost=(rand(n)<(.05+.32*(u>.75)))*(jitter<0)
                allp.append(np.column_stack((xx,yy,zz,tone,frost)))
    a=np.concatenate(allp).astype(F)
    return a
needles=fir()
print(len(needles),'needles',flush=True)
X,Y,Z,tone,frost=needles.T
N=len(Y)
tint=rand((N,1)).astype(F)
green=rgb(4,93,43)+tint*rgb(15,48,44)
green+=frost[:,None]*rgb(102,61,83)
green*=tone[:,None]
sprig=ids('/\\|v1+*^x<>',N)
ph=(rand(N)*6.28).astype(F)
seed=(rand(N)).astype(F)
# the dissolving letters orbit on a closed path over the cut
def orbit(t):
    d=t if t<15 else t-LENGTH
    a=seed*5.7*pi+ph*.17+1.89*d
    r=(60+355*seed)*(.89+.14*cos(ph))
    return X0+r*cos(a),248+seed*797+r*.33*sin(a)+35*cos(ph*2)
def project(angle):
    return X0+X*cos(angle)-Z*sin(angle),Y+(X*sin(angle)+Z*(cos(angle)-1))*.14
def branches(t,angle,lamps,shine):
    x,y=project(angle)
    birth=1.36+2.55*seed+.45*(Y/1160)
    opening=ease(birth-1.35,birth+.75,t)
    exit=ease(32.4+.84*seed,34.94+.04*seed,t)
    m=opening*(1-exit)
    c=green*(.92+.19*cos(ph+t*2.1))[:,None]
    c*=1+shine*.31
    for (lx,ly,lc,power) in lamps:
        dist=((x-lx)/171)**2+((y-ly)/154)**2
        c+=exp(-dist)[:,None]*tone[:,None]*lc*power*.88
    c+=exp(-((x-X0)**2+(y-Y0)**2)/41000)[:,None]*tone[:,None]*rgb(202,141,54)*shine
    if t<5 or t>32:
        ox,oy=orbit(t)
        x=m*x+(1-m)*ox;y=m*y+(1-m)*oy
        bright=(.48+.52*cos(3*ph+(t if t<15 else t-LENGTH)*3)**2)*(.108+.75*(ph<.85))
        other=np.where((ph<.36)[:,None],rgb(248,151,35),rgb(7,95,65))
        c=c*m[:,None]+(other*bright[:,None])*(1-m[:,None])
    letters(x,y,c,sprig,12)
    ix=seed<.12
    letters(x[ix],y[ix],c[ix]*1.17,sprig[ix],17)
    if t<5 or t>32:
        for i in np.flatnonzero((ph<.45)&(seed>.05))[::109]:
            halo(x[i],y[i],37,rgb(176,108,31)*(1-m[i]),True)


# Lanterns: lathed bronze domes and bevels, engraved ribs, leaded glass
LH,LW=462,300
cy,cx=np.mgrid[0:LH,0:LW].astype(F)
cx-=150
metal=np.zeros((LH,LW,3),F)
def bronze(q):
    q=q[:,:,None]
    return q*rgb(194,109,38)+np.maximum(q-.82,0)*rgb(58,100,132)+rgb(16,6,3)
def lathe(prof,flutes=8,depth=.32):
    ya,yb=prof[0][0],prof[-1][0]
    rad=np.interp(np.arange(LH),*zip(*prof)).astype(F)
    slope=np.gradient(rad)
    u=np.clip(cx/np.maximum(rad[:,None],1),-1,1)
    th=np.arcsin(u)
    rib=cos(flutes*th+.37)
    a=cos(th*.92+.48)*.4+.22
    a+=.64*exp(-((u+.42)/.117)**2)+.55*exp(-((u-.83)/.11)**2)+.65*abs(u)**18
    a*=.84+depth*rib
    a+=np.maximum(0,rib)**14*.37
    a*=1+np.tanh(slope[:,None])*.47
    a+=.14*np.sin(cy*1.6)+.19*exp(-((cy-ya-1)/1.2)**2)
    mask=(cy>=ya)&(cy<=yb)&(abs(cx)<rad[:,None])
    metal[mask]=bronze(np.maximum(.02,a))[mask]
def line(pts,size=1,ink=(224,146,69)):
    a=np.round(pts).astype('int32')
    cv.polylines(metal,[a],False,ink,size)
def trim(pts,size=5):
    q=np.array(pts)
    line(q,size+2,(33,11,4));line(q,size,(119,61,17))
    line(q+[-1,0],max(1,size//2),(253,161,67))
    line(q+[-2,0],1,(255,229,169))
def stud(x,y,r):
    for dx,dy,k,col in [(0,0,1.08,(29,9,3)),(0,0,.92,(154,76,15)),(-.2,-.25,.67,(251,165,68)),(-.36,-.4,.32,(255,245,191))]:
        cv.circle(metal,(round(x+r*dx),round(y+r*dy)),max(1,round(k*r)),col,-1)
def ellipse(x,y,rx,ry,w):
    a=np.arange(0,6.32,.05)
    trim(np.array([x+rx*cos(a),y+ry*sin(a)]).T,w)
def construct():
    ellipse(150,53,18,23,5)
    stud(150,73,9)
    lathe([(74,8),(80,16),(83,14),(87,24),(90,24),(93,17),(98,21),(101,23),(104,31),(109,31),(111,21)])
    lathe([(107,22),(114,28),(125,34),(137,48),(148,71),(156,98),(162,113)],12)
    for k in [-1,1]:
        for dx in (.51,.96):
            trim([(150+k*dx*x,y) for y,x in [(111,24),(125,34),(137,48),(148,71),(158,104)]],3)
        a=np.linspace(0,2.1*pi,70)
        radius=14-a*1.85
        x=68+radius*sin(a);y=130+radius*cos(a)
        trim([(150+k*30,116),(150+k*48,135),*zip(150+k*x,y)],3)
        stud(150+k*68,131,5)
    lathe([(158,97),(161,119),(164,120),(167,115),(168,106),(172,110),(178,106),(181,95),(184,94)],24,.19)
    for x in range(48,260,12):stud(x,173,3)
    for k in (-1,1):
        for f in (1,.56):
            x0=150+k*100*f;x1=150+k*77*f
            trim([(x0,182),(x1,338)],8 if f==1 else 4)
            for x,y in [(x0,185),(x1,335)]:stud(x,y,8 if f==1 else 5)
        for flipped in (False,True):
            y=184 if not flipped else 335
            s=1 if not flipped else -1
            r=52 if not flipped else 42
            a=np.linspace(.5*pi,2.91*pi,54)
            d=np.linspace(15,2,len(a))
            u=r-14+d*cos(a);v=17-d*sin(a)
            trim([(150+k*r,y+s*46),*zip(150+k*u,y+s*v)],2)
            line([(150,y),(150+k*r*.95,y+s*33)],2,(248,168,75))
            line([(150+k*r,y),(150+k*r*1.7,y+s*29),(150+k*r*1.83,y+s*5)],2)
        for x,y in [(87,202),(74,316)]:
            stud(150+k*x,y,4)
        trim([(150+k*100,186),(150+k*109,203),(150+k*86,320),(150+k*78,336)],3)
    lathe([(333,78),(337,89),(340,93),(344,90),(347,81),(350,84),(356,85),(359,76),(363,88),(367,90),(371,79)],18)
    for x in range(73,235,11):stud(x,353,3)
    lathe([(370,76),(374,70),(378,51),(384,33),(391,25),(393,28),(397,28),(400,17),(404,14),(409,18),(416,10),(426,1)],12)
    stud(150,409,10)
construct()
mask=(metal.sum(axis=2)>0)
width=100-23*(cy-182)/156
glass=(cy>=181)&(cy<340)&(abs(cx)<width)
u=cx/width
shine=((abs(u)>.57)*.25+.75)+.32*exp(-((u+.8)/.07)**2)+.29*exp(-((u-.36)/.025)**2)
stain=(.33+exp(-((cy-265)/76)**2)*.82)*shine
stain+=exp(-((abs(u)-.94)/.03)**2)*.51
depth=exp(-((cy-271)/66)**2-(cx/43)**2)
# Hand-set pattern of letters on the glass and metal
def halftone(w,h,step=6):
    im=Image.new('L',(w,h))
    dr=ImageDraw.Draw(im);f=font('consolab.ttf',step+1)
    for y in range(0,h,step):
        dr.text((0,y-1),''.join(rng.choice(list('.:;+*x#%$1/@'),size=int(w/step*2))),font=f,fill=255)
    return np.asarray(im,dtype=F)[:,:,None]/255.
weave=halftone(LW,LH,7)
# anti-aliased cell curtain for assembling and dissolving each lamp
dust=cv.resize(rand((LH//6,LW//6)).astype(F),(LW,LH),interpolation=cv.INTER_NEAREST)
alloy=metal*(.53+.99*weave)
alpha=(glass|mask).astype(F)
bulb=(glass&~mask)[:,:,None]
base=alpha[:,:,None]
def burning(t,k,power,color,form):
    t=F(t); k=F(k);power=F(power);form=F(form)
    a=sin(5*t+k)*.08+sin(11*t+4*k)*.058+sin(16*t)*.03
    f=power*(.98+a)
    # convection bends the flame most strongly at its tip
    y=(303-cy)/(77*(1+a))
    r=np.maximum(0.,1-y)
    x=cx+sin(6*t+y*6+k)*4*y**2+12*sin(t*4+.4*k)*y**3
    flame=sat((16*r**.66*(1-.5*exp(-y.clip(-.5,2)*16))-abs(x))*.8)*sat(26*y)
    glow=color*(stain*.82+depth*.77)[:,:,None]+depth[:,:,None]**2*rgb(143,80,54)
    lit=(glow*(.59+weave*.93)+flame[:,:,None]*rgb(470,440,301))*f
    lamp=(lit+rgb(9,8,12)+(.125*stain[:,:,None])*color)*bulb
    lamp+=alloy*(.70+.18*f)+mask[:,:,None]*color*.13*f
    if form<1:
        reveal=form*1.34-(1-cy/LH)*.85-dust*.43
        m=ease(-.075,.05,reveal)[:,:,None]
        lamp=lamp*m+exp(-(reveal/.073)**2)[:,:,None]*weave*base*rgb(455,285,126)
        return lamp,base*m
    return lamp,base
def lantern(k,t,x,y,c,on,amount,tilt,scale):
    if amount<.002:return
    on*=ease(.08,.81,amount)
    img,m=burning(t,k,on,c,amount)
    if amount<.2:
        img*=ease(0,.2,amount);m*=ease(0,.2,amount)
    # pivot at the suspension link
    M=cv.getRotationMatrix2D((150,33),tilt,scale)
    M[:,2]+=np.array([x-150,y-258+225*(1-scale)])
    dest=M@np.array([150,258,1])
    i,j=int(dest[0])-165,int(dest[1])-248
    M[:,2]-=np.array([i,j])
    # interlocked brass links
    chains=np.zeros((225,120,3),F)
    xlink=int(x)-60; ylink=int(y)-360
    for p in range(13 if k<2 else 8):
        yy=round(M[1,2]+M[1,0]*150+M[1,1]*29-(11 if k<2 else 13)*p)+j
        xx=int(x+(1-k*2)*p*4.3) if k<2 else int(x)
        if yy>0 and yy>(556 if k<2 else 201):
            cv.ellipse(chains,(xx-xlink,yy-ylink),(5 if p%2 else 2,9),21.*(1-k*2) if k<2 else 0.,0.,360.,(112*amount,62*amount,21*amount),3)
            cv.ellipse(chains,(xx-1-xlink,yy-ylink),(5 if p%2 else 2,9),21.*(1-k*2) if k<2 else 0.,150.,340.,(240*amount,179*amount,102*amount),1)
    hold=screen[ylink:ylink+225,xlink:xlink+120]
    hold*=1-(chains[:,:,0:1]>0)*amount
    hold+=chains
    q=cv.warpAffine(np.dstack((img,m)).astype(F),M,(330,496))
    patch=screen[j:j+496,i:i+330]
    patch*=1-q[:,:,3:]
    patch+=q[:,:,:3]
    xx,yy=dest
    halo(xx,yy,159,c*.11*on)
    halo(xx,yy,69,rgb(65,40,9)*on)
    for dx,dy,phase in ((-106,162,0),(74,344,2),(-48,180,4),(22,110,1)):
        lx,ly=M@np.array([150+dx,dy,1])
        halo(lx+i,ly+j,47,rgb(215,152,93)*amount*(.33+.67*sin(t*2+phase+k)**6),True)


# Looping snowfall. Each particle travels an integer number of screen heights.
flakes=rand((6,520)).astype(F)
flakeid=ids('...*++✦',520)
def snow(t):
    x,y,a,s,d,r=flakes
    v=2*pi*t/LENGTH
    yy=(y*1450+1450*t/LENGTH*(1+(d>.58)+(d>.88).astype(F)))%1450-45
    xx=x*W+(23+18*d)*sin(a*6.28+v*2)+11*cos(5*v+r*6)
    b=(.31+.69*sin(s*6.28+v*3)**2)*(.16+.84*d**3)
    b*=ease(0,81,yy)*ease(1360,1260,yy)
    letters(xx,yy,b[:,None]*rgb(148,189,233),flakeid,13)
    for i in range(0,len(d),6):
        halo(xx[i],yy[i],17,rgb(87,145,192)*b[i]*.35)
    for i in range(2,len(d),39):
        halo(xx[i],yy[i],32,rgb(131,171,226)*b[i]*.83,True)
def estrella():
    a=np.zeros((320,320,3),F)
    for j in range(16):
        t=pi*j/8
        length=122 if j%8==4 else 88 if j%4==0 else 76 if j%2==0 else 53
        tip=rgb(160+length*cos(t),160+length*sin(t))
        for sign in [-1,1]:
            s=t+sign*pi/16
            corner=rgb(160+29*cos(s),160+29*sin(s))
            col=(319,183,36) if sign==-1 else (155,76,15)
            if j%2:col=tuple(v*.65 for v in col)
            cv.fillConvexPoly(a,np.array([(160,160),tip,corner],np.int32),col)
            cv.line(a,tuple(tip.astype(int)),tuple(corner.astype(int)),(390,294,99),1)
    for r in [40,44]:
        cv.circle(a,(160,160),r,(240,150,46),1)
    return a*(.65+.78*halftone(320,320,6))
topper=estrella()
sun=rand((4,620)).astype(F)
sunid=ids('++:✦..',620)
def starlight(t,star,flash):
    if star<.001:return
    q=star*(1+flash*.23)
    m=cv.getRotationMatrix2D((160,160),8*(1-star),q)
    add_at(cv.warpAffine(topper,m,(320,320))*star,X0,Y0)
    halo(X0,Y0,245,rgb(102,57,9)*(star+flash))
    halo(X0,Y0,151,rgb(570,433,205)*(star+flash*1.6),True)
    halo(X0,Y0,53,rgb(230,197,124)*star)
    theta,d,ph1,v=sun
    dt=max(.0,t-25.09)
    p=dt/(.52+dt)
    a=theta*6.283+p*.5
    rr=8+p*(60+d*520)
    power=star*sat(1-dt/(1.3+v*2))**2
    letters(X0+rr*cos(a),Y0+rr*sin(a)+dt*dt*51,power[:,None]*rgb(349,202,67),sunid,13)
# Brass wire set with pin lights
vines=np.linspace(0,1,1450,dtype=F)
bulbs=ids('..+✦*',len(vines))
def garland(t,angle,light):
    if t<19.35 or t>34.5:return
    v=vines
    theta=v*7.9*pi+.36+angle
    radius=431-364*v
    x=X0+radius*cos(theta)
    y=1070-833*v+(.23*radius)*sin(theta)
    b=ease(v-.08,v+.01,(t-19.83)/5.23)*ease(34.15,32.87,t)
    z=(.15+.85*ease(-.5,.4,sin(theta)))
    b*=z
    spark=b*(.68+.32*cos(v*163+t*4))
    letters(x,y,b[:,None]*rgb(46,27,6),bulbs,9)
    letters(x[::7],y[::7],spark[::7,None]*rgb(254,149,47),bulbs[::7],13)
    for i in range(12,len(v),25):
        if b[i]>.02:
            halo(x[i],y[i],39,rgb(387,219,65)*spark[i]*(.85+.22*light),True)
            halo(x[i],y[i],14,rgb(271,167,42)*b[i])
    h=int(sat((t-19.83)/5.23)*(len(v)-1))
    halo(x[h],y[h],101,rgb(377,241,87)*b[h]*ease(25.28,25.05,t),True)
def twinkles(t,peak):
    if t>34.8 or t<.2:return
    for i in range(98,len(Y),541):
        p=.5+.5*math.sin(2.6*t+ph[i]*17)
        p=(p**12+.014)*ease(3.43*seed[i]+.16,4.2*seed[i]+1.62,t)*ease(34,32.64,t)
        if p<.045:continue
        color=rgb(148,215,221) if i%3==0 else rgb(235,166,63)
        halo(bx[i],by[i],46,color*(.86+.44*peak)*p,True)
# Gold lettering is also typeset from a smaller alphabet.
def greeting():
    msg="Merry Christmas!"
    f=font('GARAIT.TTF',121)
    x,y,b,d=f.getbbox(msg)
    im=Image.new('L',(b-x+16,d-y+16))
    ImageDraw.Draw(im).text((8-x,8-y),msg,255,font=f,stroke_width=1,stroke_fill=255)
    w=808;h=round(w*im.height/im.width)
    m=np.asarray(im.resize((w,h),Image.Resampling.LANCZOS),F)/255
    a=halftone(w,h,5)
    return m[:,:,None]*(.75+.82*a)*rgb(356,219,87)
gold=greeting()
def wish(t):
    if t<29.63 or t>34.8:return
    h,w=gold.shape[:2]
    p=np.arange(w,dtype=F)/w
    k=ease(.0,.30,t-29.66-p*1.45)*ease(34.47,33.02,t)
    a=gold*k[None,:,None]
    add_at(a+cv.GaussianBlur(a,(0,0),5)*.51,X0,1259)
    u=round(sat((t-29.66)/1.45)*(w-1))
    halo(X0+u-w/2,1269,69,rgb(307,182,50)*ease(31.48,31.1,t)*ease(29.65,29.9,t),True)
    for sign in [-1,1]:
        halo(X0+sign*449,1259,45,rgb(248,168,62)*k[-1],True)
def light_trail(t,begin,x,y,color,rotation):
    # Falling sparks spiral around the metal as the lamp is assembled.
    dt=t-begin
    if dt<-.27 or dt>3.74:return
    a,v,p,d=sun
    progress=(dt-v*.72)/2.75
    fade=ease(-.22,.04,progress)*ease(1.13,.91,progress)
    r=(92+37*(p-.5))*(.60+.49*sin(progress*3))
    phi=rotation*(progress*11.7+d*.65)
    xx=x+r*cos(phi)
    yy=y+165-361*progress+14*sin(phi)+(a-.5)*53
    c=(rgb(363,200,65)+color*.41)*fade[:,None]*(p**2)[:,None]
    letters(xx,yy,c,sunid,11)
    halo(xx[0],yy[0],67,rgb(312,175,67)*fade[0],True)
def music_time(t):
    return np.interp(t,[0,5.04,9.98,15.03,19.99,25.09,29.96,32.39,35],
                        [0,4,8,12,16,20,24,26,28])
def flicker(time,phase):
    return .92+.06*cos(music_time(time)*2*pi)+.07*sin(8*time+phase)+.04*sin(13*time)
def position(t):
    a=.107*sin(4*pi*t/LENGTH-.5)
    return a, sin(t*1.27)
def hang(x,y,depth,angle):
    return X0+x*cos(angle)-depth*sin(angle),y+.14*x*sin(angle)
def ignite(t,start):
    return ease(start-.17,start+.14,t)+.34*pulse(t,start+.18,.24)
def assemble(t,start):
    return ease(start-.15,start+2.55,t)*ease(34.49,32.95,t)

# This function is the score shown on screen. Its lines are read directly from this file.
def carol(t):
    global screen, bx, by
    screen = back.copy()
    beat = music_time(t)
    angle, wind = position(t)
    snow(t)
    bx, by = project(angle)
    sparks = []
    lamps = []
    plans = []
    # Ruby glass
    ruby = rgb(255, 7, 12)
    red = hang(-204, 891, 174, angle)
    fire = ignite(t, 7.47)
    body = assemble(t, 5.04)
    flame = fire * flicker(t, 1)
    lamps.append((*red, ruby, flame))
    plans.append((body, 0.91))
    sparks.append((5.04, 1))

    # Sapphire glass
    blue = rgb(6, 67, 255)
    ice = hang(204, 891, 174, angle)
    fire = ignite(t, 12.52)
    body = assemble(t, 9.98)
    flame = fire * flicker(t, 2)
    lamps.append((*ice, blue, flame))
    plans.append((body, 0.91))
    sparks.append((9.98, -1))

    # Amber glass
    amber = rgb(255, 129, 5)
    sunlit = hang(0, 508, 128, angle)
    fire = ignite(t, 17.50)
    body = assemble(t, 15.03)
    flame = fire * flicker(t, 3)
    lamps.append((*sunlit, amber, flame))
    plans.append((body, 0.84))
    sparks.append((15.03, 1))

    # Light climbs to the crown
    star = ease(24.91, 25.19, t)
    star *= ease(34.28, 32.89, t)
    flash = pulse(t, 25.19, 0.28)
    peak = star + flash + .06*cos(2*pi*beat)
    lights = []
    for lamp, plan in zip(lamps, plans):
        x, y, color, flame = lamp
        strength = flame * plan[0]
        lights.append((x, y, color, strength))
    branches(t, angle, lights, peak)
    twinkles(t, peak)
    garland(t, angle, peak)
    starlight(t, star, flash)

    # A gentle pendulum
    for k, lamp in enumerate(lamps):
        x, y, hue, fire = lamp
        form, scale = plans[k]
        start, spin = sparks[k]
        tilt = 2.4 * sin(1.93*t + k)
        tilt += wind * 0.6
        lantern(k, t, x, y, hue,
                fire, form, tilt, scale)
        light_trail(t, start, x, y,
                    hue, spin)

    # Merry Christmas!
    wish(t)
    return expose(screen)
def expose(canvas):
    low=cv.resize(canvas,(270,340),interpolation=cv.INTER_AREA)
    bright=np.maximum(0,low-22)
    bloom=cv.GaussianBlur(bright,(0,0),2.6)*.26
    small=cv.resize(bright,(54,68),interpolation=cv.INTER_AREA)
    bloom+=cv.resize(cv.GaussianBlur(small,(0,0),2.7),(270,340))*.29
    glow=cv.resize(bloom,(W,H))
    out=np.empty_like(canvas,dtype=np.uint8)
    engine.finish(ptr(canvas),ptr(glow),ptr(out),canvas.size)
    return out


# Lower pane: animate the real source listing. Each theme has its own mark.
import re, keyword, inspect
STEP=45
paneH=1920-H
header=58
listing=inspect.getsource(carol).rstrip().splitlines()
line0=inspect.getsourcelines(carol)[1]
def edit_pane():
    lines=listing*2+listing[:12]
    page=Image.new('RGB',(W,STEP*len(lines)),(5,9,17))
    d=ImageDraw.Draw(page)
    f=font('consola.ttf',34)
    fb=font('consolab.ttf',34)
    fc=font('consolai.ttf',32)
    num=font('consola.ttf',26)
    for i,src in enumerate(lines):
        y=i*STEP+2
        d.text((76,y+7),str(line0+i%len(listing)),(82,100,121),num,anchor='rt')
        for q in re.finditer(r'#.*|\d+\.?\d*|\w+|[^\s]',src):
            z=q.group()
            color=(206,221,233);face=f
            if z.startswith('#'):color=(121,169,160);face=fc
            elif keyword.iskeyword(z):color=(224,152,255);face=fb
            elif z[0].isdigit():color=(255,180,118)
            elif z in ['ruby','red']:color=(255,119,123)
            elif z in ['ice','blue']:color=(118,174,255)
            elif z in ['amber','sunlit','star','flash']:color=(252,205,97)
            elif src[q.end():].startswith('('):color=(107,222,193);face=fb
            elif z in '()[]':color=(249,207,124)
            elif z in '.,+-*/=':color=(125,173,207)
            d.text((110+q.start()*f.getlength('0'),y),z,color,face)
    p=Image.new('RGB',(W,header),(8,15,24))
    d=ImageDraw.Draw(p)
    d.line((0,0,W-1,0),fill=(45,65,75),width=2)
    d.line((33,0,248,0),fill=(78,213,181),width=3)
    d.polygon([(49,20),(49,40),(66,30)],fill=(97,220,171))
    d.text((91,11),'carol.py',(197,215,223),font('consola.ttf',30))
    return np.asarray(page),np.asarray(p)
page,bar=edit_pane()
def source(t):
    nums=[0]+[next(i for i,s in enumerate(listing) if '# '+name in s) for name in ['Ruby','Sapphire','Amber','Light','A gentle','Merry']]+[len(listing)]
    # match the coloured code to each phrase
    current=np.interp(t,[0,5.04,9.98,15.03,19.99,25.09,30,35],nums)
    offset=(len(listing)+current-4)*STEP
    j=int(offset)
    h=paneH-header
    rows=cv.addWeighted(page[j:j+h],1-(offset-j),page[j+1:j+1+h],offset-j,0)
    # active row illumination
    rows[4*STEP:5*STEP]=cv.add(rows[4*STEP:5*STEP],(9,24,31,0))
    rows[4*STEP:5*STEP,91:95]=[81,207,182]
    rows[:,92:93]=[34,54,67]
    rows[:14]=(rows[:14]*np.linspace(.35,1,14)[:,None,None]).astype(np.uint8)
    rows[-105:]=(rows[-105:]*np.linspace(1,.17,105)[:,None,None]).astype(np.uint8)
    return np.vstack([bar,rows])
def picture(t):
    return np.vstack((carol(t),source(t)))


def soundtrack(recording,target):
    # First 28 bars. Keep the attack of the initial H and leave out the next verse.
    rate=48000
    data=sp.check_output(['ffmpeg','-v','error','-i',str(recording),'-t','38','-ar',str(rate),'-ac','2','-f','f32le','-'])
    track=np.frombuffer(data,dtype=F).reshape(-1,2)
    start=round(1.307*rate)
    sound=track[start:start+rate*LENGTH].copy()
    t=np.arange(len(sound))/rate
    boost=4.8-4.1*ease(16,19.7,t)+3.5*ease(29,30.5,t)
    sound*=(10**(boost/20)*ease(0,.009,t)*ease(35,34.93,t))[:,None]
    # Carry only reverberation over the seam. Windowed, offset copies, no extra beat.
    wet=np.zeros_like(sound)
    for lag,gain in [(0.117,.20),(.163,.17),(.211,.13),(.278,.115),(.364,.094),(.452,.071),(.527,.055)]:
        wet+=np.roll(sound,round(lag*rate),axis=0)*gain
    edge=np.mod(t+.7,LENGTH)-.7
    sound+=wet*(ease(-.39,-.06,edge)*ease(.31,0,edge))[:,None]
    sound*=min(1.05,.87/np.max(abs(sound)))
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(rate),'-ac','2','-i','-','-c:a','pcm_s24le',str(target)],input=sound.tobytes(),check=True)
def render(mp3,final):
    import tempfile
    if final.exists(): raise FileExistsError(final)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'chorus.wav'
        if mp3 is None:
            sp.run(["ffmpeg","-v","error","-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t",str(LENGTH),str(wav)],check=True)
        elif mp3.suffix.lower() == ".wav":
            wav=mp3  # pre-mixed 35 s stereo track
        else:
            soundtrack(mp3,wav)
        args=['ffmpeg','-hide_banner','-loglevel','error','-y',
              '-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-',
              '-i',str(wav),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
              '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
              '-c:v','libx264','-preset','veryfast','-threads','4','-crf','15','-g','60',
              '-c:a','aac','-b:a','256k','-t',str(LENGTH),'-movflags','+faststart',str(final)]
        start=time.perf_counter()
        with sp.Popen(args,stdin=sp.PIPE) as encoder:
            for i in range(FPS*LENGTH):
                frame=picture(i/FPS)
                encoder.stdin.write(frame)
                if i%60==0:print(f'{i:4d}/{FPS*LENGTH}   {time.perf_counter()-start:.1f} s',flush=True)
            encoder.stdin.close()
            if encoder.wait():raise RuntimeError('FFmpeg failed')
        print('Saved',final,flush=True)
if __name__=='__main__':
    if len(sys.argv)<2:
        print('python carol.py --silent [output.mp4]  |  python carol.py --stills 0 7 28')
    elif sys.argv[1]=='--stills':
        for s in sys.argv[2:]:
            cv.imwrite('frame_'+s+'.png',picture(float(s))[:,:,::-1])
    else:
        render(None if sys.argv[1]=="--silent" else Path(sys.argv[1]),Path(sys.argv[2] if len(sys.argv)>2 else 'Christmas.mp4'))


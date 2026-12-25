"""Midnight in Code | 2027
Animation from a musical score, a seed and an alphabet.
Based on the supplied Christmas in Code source by vauldn.
"""
from pathlib import Path
import math, os, sys, subprocess as sp, ctypes as ct, glob, time
from functools import lru_cache
import numpy as np
from numpy import sin, cos, pi, exp, sqrt
from PIL import Image, ImageFont, ImageDraw
import cv2 as cv
cv.setNumThreads(1)
ROOT = Path(__file__).absolute().parent
FPS, LENGTH = 30, 35.5
W, H = 1080, 1360
X0, Y0 = 522, 197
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
            return ImageFont.truetype(fallback.get(name,'DejaVuSerif.ttf'),size)
        except OSError:
            return ImageFont.truetype('DejaVuSerif-Italic.ttf' if name=='GARAIT.TTF' else 'DejaVuSansMono.ttf',size)
rng=np.random.default_rng(20270101)
rand=rng.random
def ids(s,n):
    return np.array([CHARS.index(c) for c in s],np.int32)[rng.integers(len(s),size=n)]
CHARS=".*:+o%$@#&×0127<>!^~/\\|{}[]vxyλπ−✦"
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
    table[table<.026]=0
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
    p=exp(-((x-530)/530)**2-((y-577)/652)**2)
    bg=rgb(2,4,14)+p[:,:,None]*rgb(2,21,34)
    bg+=exp(-((x-530)/374)**2-((y-1207)/47)**2)[:,:,None]*rgb(1,13,21)
    bg+=exp(-((x-518)/263)**2-((y-229)/241)**2)[:,:,None]*rgb(4,9,12)
    # Out-of-focus lights at different distances
    for i in range(140):
        xx,yy=rng.integers([0,0],[W,H])
        r=int(4+rand()**2*32)
        v,u=np.mgrid[-r:r+1,-r:r+1].astype(F)/r
        d=u*u+v*v
        col=(rgb(39,118,181) if i%3 else rgb(213,145,63))*(.018+rand()**4*.126)
        light=(ease(1,.29,d)+.2*exp(-((d-.54)/.15)**2))[:,:,None]*col
        a,b=max(0,yy-r),max(0,xx-r)
        z,k=min(H,yy+r+1),min(W,xx+r+1)
        bg[a:z,b:k]+=light[a-yy+r:z-yy+r,b-xx+r:k-xx+r]
    return bg.astype(F)
back=sky()
flakes=rand((6,780)).astype(F)
flakeid=ids('...*++✦✦',flakes.shape[1])
def snowfall(t):
    t=t%LENGTH
    x,y,a,s,d,r=flakes
    v=2*pi*t/LENGTH
    yy=(y*1460+1460*t/LENGTH*(1+(d>.53)+(d>.85).astype(F)))%1460-50
    xx=x*W+(23+18*d)*sin(a*6.28+v*2)+12*cos(5*v+r*6)
    b=(.32+.68*sin(s*6.28+v*5)**2)*(.24+.78*d**2)
    b*=ease(-8,56,yy)*ease(1360,1250,yy)
    letters(xx,yy,b[:,None]*rgb(165,211,255),flakeid,13)
    for i in range(0,len(d),6):
        halo(xx[i],yy[i],18,rgb(76,153,228)*b[i]*.36)
    for i in range(1,len(d),23):
        halo(xx[i],yy[i],30,rgb(154,199,255)*b[i]*.84,True)
    for i in range(3,len(d),47):
        halo(xx[i],yy[i],48,rgb(255,194,106)*b[i]*.6,True)



def fir():
    # A branch is a curved 3-D spine with alternating lateral sprays.
    allp=[]
    for layer in range(10):
        f=layer/9
        h=254+f*724
        radius=49+388*f**.91
        phase=layer*2.39
        count=9+int(f*10)
        for j in range(count):
            angle=2*pi*j/count+phase+rand()*.16
            ca,sa=cos(angle),sin(angle)
            length=radius*(.86+.19*rand())
            slope=(73+143*f)*(.84+.29*rand())
            N=int(7+length/20)
            bend=(rand()-.5)*.24
            for k in range(N):
                u=(k+.55+rand()*.34)/N
                side=1 if k%2 else -1
                n=int(13+f*9)
                v=rand(n)
                l=(.64+.53*rand())*(1-.64*u)*(20+83*f)
                jitter=rng.normal(size=n)
                s=u+(.052+.088*rand())*v
                rho=s*length
                tang=side*v*l+length*bend*u*u+jitter*(3+f*5)
                dy=slope*(u*1.12-u**6*.28)+l*v*(.59+.14*rand())-(.29*v**4)*l
                dy+=(4+f*8)*jitter+rand(n)*11
                xx=ca*rho-sa*tang
                zz=sa*rho+ca*tang
                yy=h+dy+zz*.109
                tone=(.11+rand(n)**2*1.18)*(.43+.62*u)*(.75+.42*v)*(.59+.41*sa)
                frost=(rand(n)<(.048+.35*(u>.69)))*(jitter<0)
                allp.append(np.column_stack((xx,yy,zz,tone,frost)))
    a=np.concatenate(allp).astype(F)
    return a
needles=fir()
print(len(needles),'needles',flush=True)
X,Y,Z,tone,frost=needles.T
N=len(Y)
tint=rand((N,1)).astype(F)
green=rgb(3,75,29)+tint*rgb(10,53,52)
green+=frost[:,None]*rgb(134,105,122)
green*=tone[:,None]
sprig=ids('/\\|v1+*^x<>027{}λπ',N)
ph=(rand(N)*6.28).astype(F)
seed=(rand(N)).astype(F)
def halftone(w,h,step=6):
    im=Image.new('L',(w,h))
    dr=ImageDraw.Draw(im);f=font('consolab.ttf',step+1)
    for y in range(0,h,step):
        dr.text((0,y-1),''.join(rng.choice(list('.:;+*x#%$1/@'),size=int(w/step*2))),font=f,fill=255)
    return np.asarray(im,dtype=F)[:,:,None]/255.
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



MIDNIGHT=26.68
GOLD=rgb(255,149,32)
ICE=rgb(149,218,255)
def camera(t):
    # Open up space above the crown for the lettering
    return 1-.324*ease(26.68,28.94,t)
def project(x,y,z,angle,k=1.):
    return X0+k*(x*cos(angle)-z*sin(angle)),1242+k*(y-1242+.106*(x*sin(angle)+z*(cos(angle)-1)))
def spiral(d,u,p):
    a=u*6.49*pi+.7*d+.46+.143*p
    r=(42+401*u)*(.89+.128*cos(p))
    return X0+r*cos(a),165+946*u+r*.186*sin(a)+35*cos(p*2)
def canopy(t,angle,k,lights,head,shine):
    x,y=project(X,Y,Z,angle,k)
    c=green*(.92+.17*cos(ph+t*2.1))[:,None]
    c*=(1+shine*.095)*.89
    for lx,ly,r,hue,power in lights:
        if power<.01:continue
        m=(abs(Y-ly)<r*3.6)&(abs(X-lx)<r*4.3)
        dist=((x[m]-X0-lx*k)/(k*r*1.73))**2+((y[m]-1242-(ly-1242)*k)/(k*r*1.57))**2
        c[m]+=(exp(-dist)*tone[m]*power*.389)[:,None]*hue
    sx,sy=head
    dist=((x-sx)**2+(y-sy)**2)/(128*k)**2
    c+=(exp(-dist)*tone*ease(26.9,26.65,t))[:,None]*rgb(178,94,23)
    c+=(exp(-((X)**2+(Y-Y0)**2)/38000)*tone)[:,None]*rgb(83,54,14)*shine
    c*=k**2.34
    m=np.ones(N,F)
    if t<6.1 or t>33.04:
        d=t if t<10 else t-LENGTH
        birth=.12+3.84*(.72*(Y-230)/978+.28*seed)
        m=ease(birth,birth+1.79,t)*ease(35.39-.52*seed,33.05+.48*seed,t)
        ox,oy=spiral(d,seed,ph)
        # The ribbon is brighter on its leading edge.
        w=(1-m)
        x=m*x+w*ox;y=m*y+w*oy
        bright=(.5+.5*cos(3*ph+d*3)**2)*(.087+.63*(ph<.95))
        other=np.where((ph<.37)[:,None],rgb(239,147,32),rgb(5,89,65))
        c=c*m[:,None]+other*(bright*w)[:,None]
        for i in np.flatnonzero(ph<.42)[::105]:
            halo(ox[i],oy[i],34,rgb(210,135,41)*w[i],True)
    letters(x,y,c,sprig,12)
    ix=seed<.135
    letters(x[ix],y[ix],c[ix]*1.23,sprig[ix],17)
    for i in range(67,N,361):
        b=(.5+.5*math.sin(2.74*t+ph[i]*15))**12*m[i]
        if b>.03:
            halo(x[i],y[i],43,(ICE if i%3 else GOLD)*b*(.9+.55*shine),True)
    # Sparse, legible bits of the source alphabet in the foreground
    ix=(seed<.028)&(Z>0)
    letters(x[ix],y[ix],c[ix]*1.48,sprig[ix],19)






# One unit sphere. Refraction samples the already rendered needles behind it.
R=76
gy,gx=np.mgrid[-152:153,-96:97].astype(F)/R
rho=sqrt(gx*gx+gy*gy)
gz=sqrt(sat(1-rho*rho))
orb=sat((1-rho)*R)
def spot(x,y,rx,ry):
    return exp(-((gx-x)/rx)**2-((gy-y)/ry)**2)
def ridge(x,width):
    return exp(-(x/width)**2)
def glass_maps():
    lon=np.arctan2(gx,gz)
    lat=np.arcsin(np.clip(gy,-1,1))
    # Dark horizon and reflected winter sky
    rim=ridge(rho-.968,.022)
    edge=ridge(rho-.903,.052)
    high=spot(-.39,-.55,.45,.26)
    band=gy+.32-.28*gx*gx
    light=.15+.31*gz+.34*gy+.64*edge+1.12*rim+.21*high
    dark=light[:,:,None]*rgb(19,43,68)
    dark+=spot(0,.56,.57,.23)[:,:,None]*rgb(5,24,33)
    tint=(.09+.32*gz+.36*gy+.65*edge+rim+.22*high+.22*ridge(band,.06)).clip(.12)
    caustic=spot(.16,.70,.46,.18)+spot(.08,.86,.53,.07)*.73
    tint+=caustic*.59+.80*spot(-.12,.18,.41,.44)
    # Little leaded windows, curved in the ball's reflection
    a=lon+.55-.22*(lat+.5)
    b=lat+.57-.31*a*a
    window=ease(.39,.34,abs(a))*ease(.28,.22,abs(b))
    window*=1-.81*ridge(a,.029)
    window*=1-.76*ridge(b+.024,.025)
    window*=.72-.26*b
    spec=window+.36*high+.18*ridge(band,.018)*spot(-.35,-.35,.32,.4)
    spec+=spot(-.52,-.58,.098,.114)*1.8+spot(-.16,-.64,.046,.043)*1.1
    spec+=.8*spot(.53,-.53,.044,.062)+.53*spot(.63,-.4,.027,.04)
    spec+=ridge(rho-.952,.016)*(.23+.89*ridge(lon+.91,.48)+.88*ridge(lon-1.04,.46))
    spec+=ridge(rho-.88,.026)*(.9*spot(.78,.33,.21,.23)+spot(-.8,.33,.19,.17))
    spec+=ridge(lon-1.03,.045)*spot(.79,-.38,.18,.26)*.75
    white=spec[:,:,None]*rgb(265,308,343)+caustic[:,:,None]*rgb(32,34,37)
    # Gold dust trapped in the lower half and a hand-blown scalloped enamel band
    dust=rand(rho.shape).astype(F)
    glints=ease(.38,.82,gy)*(dust>.929)*(dust-.918)*17
    fil=gy-.405-.14*cos(9*lon+.1)-.13*(gx**2)
    enamel=.76*ridge(fil,.016)+.48*ridge(fil-.07,.011)
    enamel+=ridge(lon*9-2*pi*np.round(lon*9/(2*pi)),.27)*ridge(fil+.083,.038)
    gold=(glints+.65*enamel)[:,:,None]*rgb(254,177,76)
    # Crown, suspension ring and stem
    cap=np.zeros((*rho.shape,4),F)
    for color,w in [((72,37,13,1),5),((246,167,69,1),2)]:
        cv.ellipse(cap,(96,57),(9,12),0,0,360,color,w)
        cv.line(cap,(96,47),(96,9),color,w//2+1)
    prof=np.interp(-gy,[.914,.969,1,1.04,1.14,1.16,1.185,1.23],[.24,.25,.27,.23,.21,.24,.235,.1])
    u=gx/prof
    brass=(abs(u)<1)&(gy>-1.23)&(gy<-.958-.029*cos(16*u))
    sun=.34+.28*cos(14*u)+.79*ridge(u+.42,.22)+.49*ridge(u-.71,.14)
    sun+=.52*ridge(gy+1.156,.019)+.47*ridge(gy+1.01,.015)
    cap[brass,:3]=(rgb(43,20,7)+sun[:,:,None]*rgb(193,130,47))[brass]
    cap[brass,3]=1.
    return dark,tint,white,gold,cap
dark,tint_glass,white,enamel,cap=glass_maps()
def bauble(t,index,b,hue,power,alpha,scale,head):
    scale=F(scale)
    x,y,r=b
    if alpha<.001:return
    # Swing about the top of the wire
    lean=3.72*sin(t*2.05+index*1.64)+1.1*sin(4.35*t+index)
    z=scale*r/R
    m=cv.getRotationMatrix2D((96,12),lean,z)
    m[:,2]+=[x-96,y-12-140*z]
    cx,cy=m@np.array([96,152,1])
    i,j=int(round(cx))-96,int(round(cy))-152
    clip=screen[j:j+305,i:i+193]
    if clip.shape!=cap[:,:,:3].shape:raise ValueError((i,j))
    m[:,2]-=np.array([i,j])
    # The back shell inverts a small, softened reflection of the branch.
    refract=(.81-1.29*gz)*r*scale
    tex=cv.remap(clip,96+gx*refract,152+gy*refract,cv.INTER_LINEAR)
    power=F(power)
    strength=min(1.,power)
    shading=dark*(1-.83*strength)+tex*(.35-.265*strength)
    shading+=hue*((tint_glass*power)[:,:,None])
    shading+=white*(.84+.19*strength)+enamel*(.66+.64*power)
    shading+=spot(-.06,.29,.21,.23)[:,:,None]*rgb(64,44,28)*power
    hx,hy=head
    dx,dy=(hx-cx)/r,(hy-cy)/r
    distance=math.hypot(dx,dy)
    proximity=ease(5,.18,distance)*ease(26.85,26.5,t)
    if proximity>.001:
        shading+=spot(.79*dx/(.8+distance),.79*dy/(.8+distance),.135,.15)[:,:,None]*rgb(390,267,107)*proximity
    payload=cap.copy()
    mask=orb*(.88+.12*strength)*(1-cap[:,:,3])
    payload[:,:,:3]+=shading*mask[:,:,None]
    payload[:,:,3]+=mask
    frame=cv.warpAffine(payload,m,(193,305),flags=cv.INTER_LINEAR)
    clip*=1-frame[:,:,3:]*alpha
    clip+=frame[:,:,:3]*alpha
    halo(cx,cy,int(2.08*r*scale),hue*power*.085*alpha)
    halo(cx-.48*r*scale,cy-.63*r*scale,36,rgb(244,234,209)*(.29+.71*sin(t*2.74+index)**10)*alpha,True)
    halo(cx+.43*r*scale,cy+.78*r*scale,23,rgb(255,171,77)*power*alpha*.7,True)







# x, y, glass radius, palette index, note attack in the supplied recording
score=[
 (-382,1054,48,0,8.82),(-243,1111,54,2,9.38),(-93,1047,62,1,9.92),
 (65,1108,53,0,10.50),(216,1035,54,2,11.12),(363,1083,47,1,11.78),
 (301,893,48,0,13.23),(153,860,57,1,13.78),(4,922,61,2,14.32),
 (-147,853,52,0,14.86),(-289,900,51,1,15.39),
 (-216,713,51,2,17.75),(-74,681,50,1,18.27),(72,754,53,0,18.84),(212,702,49,2,19.41),
 (145,556,46,1,22.12),(7,590,55,2,22.75),(-139,536,47,0,23.21),
 (-56,404,44,2,24.34),(66,435,43,0,25.09)]
def point(ball,angle):
    x,y,r=ball[:3]
    z=sqrt(max(0,((y-156)*.441)**2-x*x))*.82
    xx,yy=project(x,y,z,angle)
    return xx,yy,r

# The same interpolant is evaluated at hundreds of past times for the tail.
def curve(t,keys):
    t0,x0,y0=np.array(keys,F).T
    j=np.searchsorted(t0,t).clip(1,len(t0)-1)
    h=t0[j]-t0[j-1]
    u=sat((t-t0[j-1])/h)
    v=u*u*(3-2*u)
    def coord(x):
        slope=np.gradient(x,t0)
        return x[j-1]*(1-v)+v*x[j]+h*u*(1-u)*((1-u)*slope[j-1]-u*slope[j])
    return coord(x0),coord(y0)

def flight(d,angle):
    end=5.6
    x,y=spiral(np.minimum(d,end),.236+.126*np.minimum(d,end),0)
    if np.max(d)<end:return x,y
    keys=[(t,*spiral(t,.236+.126*t,0)) for t in [end-.09,end]]
    keys.extend([(6.06,941,1039),(6.62,902,1185),(7.17,557,1248),
                 (7.69,219,1221),(8.23,91,1118)])
    curls={5:[(12.18,969,1003),(12.62,962,870),(12.92,914,824)],
           10:[(15.94,99,838),(16.48,143,714),(17.01,254,638),(17.42,329,646)],
           14:[(19.97,859,664),(20.56,895,514),(21.06,766,448),(21.55,651,485)],
           17:[(23.61,307,451),(23.99,356,392)]}
    for n,b in enumerate(score):
        px,py,r=point(b,angle)
        keys.append((b[4],px-.15*r,py-.42*r))
        if n in curls:keys.extend(curls[n])
        elif n+1<len(score):
            qx,qy,_=point(score[n+1],angle)
            keys.append(((b[4]+score[n+1][4])/2,(px+qx)/2,(py+qy)*.5-62+14*sin(n*3)))
    keys.extend([(25.46,689,343),(25.85,715,211),(26.28,669,116),(26.68,X0,72),(27.18,X0,202)])
    xx,yy=curve(d,keys)
    return np.where(d<end,x,xx),np.where(d<end,y,yy)

dust_age,dust_u,dust_v,dust_z=rand((4,1160)).astype(F)
dust_id=ids('.*+✦✦✦2027',len(dust_age))
strand=np.linspace(0,1,620,dtype=F)
wire_id=ids('...+*✦',len(strand))
def comet(t,angle,head):
    d=t if t<30 else t-LENGTH
    power=ease(-1.92,-1.52,d)*ease(26.93,26.66,d)
    if power<.001:return
    sx,sy=head
    # Two twisting filaments and a ballistic spray of tiny numbers
    for j in range(2):
        age=strand*(.84+.17*j)
        xx,yy=flight(d-age,angle)
        a=age*11-5*d+pi*j
        xx+=age*17*cos(a)
        yy+=age*21*sin(a)
        color=rgb(286,170,49) if j==0 else rgb(142,76,24)
        amp=(1-strand)**1.56*power*ease(-1.95,-1.6,d-age)
        letters(xx,yy,amp[:,None]*color,wire_id,7)
    age=dust_age**1.29*1.12
    x,y=flight(d-age,angle)
    u=(dust_u-.5)*(age*153+8)
    v=(dust_v-.5)*(age*119+8)+age**2*62
    x+=u;y+=v
    a=(1-dust_age)**1.71*(.28+sin(dust_z*17+d*11)**4)*power*ease(-1.95,-1.6,d-age)
    col=rgb(629,355,78)+dust_z[:,None]*rgb(57,154,99)
    letters(x,y,a[:,None]*col,dust_id,11)
    letters(x[::17],y[::17],a[::17,None]*col[::17],dust_id[::17],18)
    for i in range(1,len(age),29):
        halo(x[i],y[i],27,rgb(335,190,54)*a[i],True)
    halo(sx,sy,146,rgb(86,33,4)*power)
    halo(sx,sy,68,rgb(343,158,16)*power)
    halo(sx,sy,round(112+9*cos(15*d)),rgb(981,759,442)*power,True)
    halo(sx,sy,25,rgb(630,555,390)*power)

def strings(t,angle,k):
    # Strings are anchored to the caps. Their small lamps follow the leading star.
    if t<8 or t>34.25:return
    for i,b in enumerate(score[:-1]):
        if i in (5,10,14,17):continue
        x,y,r=point(b,angle)
        xx,yy,rr=point(score[i+1],angle)
        u=strand[:100]/strand[99]
        p=ease(-.11,.07,t-b[4]-u*(score[i+1][4]-b[4]))*ease(34.18,33.18,t)
        if p[0]<=0:continue
        px=X0+k*(x-X0+(xx-x)*u)
        py=1242+k*((y-r*1.34)*(1-u)+(yy-rr*1.34)*u+162*u*(1-u)-1242)
        letters(px,py,rgb(65,35,8)*p[:,None],wire_id[:100],7)
        for j in range(9,98,12):
            if p[j]<=.01:continue
            a=p[j]*(.62+.38*sin(j*13+i+t*4))
            halo(px[j],py[j],12,rgb(317,173,50)*a)
            halo(px[j],py[j],33,rgb(462,331,90)*a,True)






# Small supporting sprays curve inwards from the suspension points.
twig_u,twig_v,twig_r,twig_phase=rand((4,len(score),235)).astype(F)
twig_id=ids('^λ<v>+7/\\x',twig_u.size)
def hooks(t,angle,k):
    if t<3.6 or t>34.28:return
    root=np.array([point(b,angle) for b in score],F)
    x,y,r=root.T[:, :,None]
    sign=np.where(x<X0,-1.,1.).astype(F)
    # The branch passes through the pivot of the wire, not the moving cap.
    u=twig_u*1.23-.18
    spread=(twig_v-.45)*32
    tx=x-sign*(u*np.minimum(172,abs(x-X0)+33)-abs(spread)*.39)
    ty=y-1.84*r-44*u+spread+9*sin(u*17)*twig_r
    on=ease(3.62,4.95,t)*ease(34.25,33.21,t)
    intensity=(.18+twig_phase**3)*(.37+.82*(1-u))*k*k*on
    ink=rgb(4,97,52)+twig_r[:,:,None]*rgb(9,45,47)
    ink+=((twig_phase>.87)&(spread<0))[:,:,None]*rgb(119,89,79)
    heat=ease(-.18,.09,t-np.asarray([b[-1] for b in score],F))
    colors=np.array([[(204,16,7),(8,59,208),(226,109,8)][b[3]] for b in score],F)
    ink+=.42*(heat[:,None]*colors)[:,None,:]
    letters(X0+k*(tx.ravel()-X0),1242+k*(ty.ravel()-1242),
            (ink*intensity[:,:,None]).reshape(-1,3),twig_id,13)






def form(t,i):
    a=4.23+2.47*i/19
    return ease(a,a+.93,t)*ease(34.22-.25*(i%4)/3,33.17,t)
def reframe(x,y,r,k):
    return X0+(x-X0)*k,1242+(y-1242)*k,r
def countdown(t,midnight):
    remaining=min(10,max(0,midnight-t))
    return -math.floor(remaining)-ease(.001,.129,remaining%1)





# Enamel dial and machined brass, drawn at twice the final pixel density
def dial():
    v,u=np.mgrid[-310:311,-310:311].astype(F)/2
    r=sqrt(u*u+v*v)
    a=np.arctan2(u,-v)
    plate=rgb(4,12,25)+spotlight(r,66,54)[:,:,None]*rgb(1,15,24)
    plate+=ridge(sin(30*a),.17)[:,:,None]*rgb(1,4,4)*ease(87,50,r)[:,:,None]
    lathe=np.interp(r,[125,127,128,130,132,135,137,139,140,141,142,144,145,147],
         [.09,.52,1.1,.31,.26,.9,.73,.28,.17,1.04,.2,.45,.82,.15]).astype(F)
    spec=.59+.2*sin(a*3)+.17*cos(a*8)+.77*cos(a+.71)**18+.55*cos(a-1.25)**36
    bronze=rgb(45,17,3)+(spec*lathe)[:,:,None]*rgb(251,154,53)
    plate=np.where((r>125)[:,:,None],bronze,plate)
    for i in range(120):
        ang=i*pi/60
        c,s=sin(ang),-cos(ang)
        def xy(d):return round(310+2*c*d),round(310+2*s*d)
        cv.circle(plate,xy(143),3,(253,185,85),-1)
        if i%2==0:
            cv.line(plate,xy(111 if i%10==0 else 116),xy(122),(246,186,98),5 if i%10==0 else 3)
    for d,size,col in [(78,1,(114,79,30)),(81,2,(235,167,71)),(108,2,(185,117,60)),(124,2,(193,118,46))]:
        cv.circle(plate,(310,310),d*2,col,size)
    numbers=Image.new('L',(621,621))
    pen=ImageDraw.Draw(numbers)
    f=font('timesbd.ttf',38)
    for j,roman in enumerate('XII I II III IV V VI VII VIII IX X XI'.split()):
        ang=j*pi/6
        x=310+190*sin(ang);y=310-190*cos(ang)
        x1,y1,x2,y2=f.getbbox(roman)
        pen.text((x-(x1+x2)/2,y-(y1+y2)/2),roman,255,f)
    plate+=np.asarray(numbers,F)[:,:,None]/255*rgb(296,210,116)
    shell=ease(147.5,146.5,r)
    return plate,r,shell,u,v
def spotlight(r,c,w):return exp(-((r-c)/w)**2)
face,dc,outline,du,dv=dial()
@lru_cache(None)
def numeral(n):
    text=str(n)
    f=font('timesbd.ttf',91)
    im=Image.new('L',(621,621))
    pen=ImageDraw.Draw(im)
    x1,y1,x2,y2=f.getbbox(text)
    pen.text((310-(x1+x2)/2,404-(y1+y2)/2),text,255,f)
    return (np.asarray(im,F)/255)[:,:,None]*rgb(316,227,106)
def clock_face(t,hand,seconds):
    show=ease(15.26,16.61,t)*ease(27.13,26.73,t)
    if show<.001:return
    clock=face.copy()
    # In the last ten seconds the hour and minute hands almost coincide.
    def point_on_dial(a,d):
        return round(310+2*d*sin(a)),round(310-2*d*cos(a))
    for k in range(11):
        a=(k-10)*pi/30
        p=ease(-.08,.03,hand-a)
        if p>0:
            cv.line(clock,point_on_dial(a,113),point_on_dial(a,125),(335*p,195*p,64*p),5)
    for ang,h,w in [(hand/720,57,12),(hand/60,85,7)]:
        xy=np.array([(310+2*(v*sin(ang)+u*cos(ang)),310+2*(-v*cos(ang)+u*sin(ang)))
            for u,v in [(0,-18),(w*.28,3),(w*.33,h*.47),(w,h*.66),(0,h),(-w,h*.66),(-w*.33,h*.47),(-w*.28,3)]],np.int32)
        cv.fillPoly(clock,[xy+[4,6]],(2,5,14))
        cv.fillPoly(clock,[xy],(229,137,38))
        cv.polylines(clock,[xy],True,(255,218,117),3)
        cv.line(clock,(310,310),point_on_dial(ang,h-7),(255,231,146),3)
    cv.line(clock,point_on_dial(hand,-28),point_on_dial(hand,116),(282,44,20),5)
    cv.circle(clock,point_on_dial(hand,-26),10,(255,91,46),4)
    for rad,col in [(19,(63,23,3)),(15,(255,178,63)),(9,(254,31,24)),(4,(255,177,147))]:
        cv.circle(clock,(310,310),rad,col,-1)
    clock+=numeral(max(0,math.ceil(MIDNIGHT-t-1e-8)))
    glint=du+.35*dv-180*sin(t*.73)
    clock+=((.16*ridge(glint,27)+.034*ridge(glint-42,8))*ease(125,121,dc))[:,:,None]*ICE
    clock+=ridge(dc-121,1.6)[:,:,None]*rgb(37,45,56)
    scale=.6+.4*show
    width=round(155*scale)*2+1
    m=cv.resize(outline,(width,width),interpolation=cv.INTER_AREA)[:,:,None]*F(show)
    tile=cv.resize(clock,(width,width),interpolation=cv.INTER_AREA)
    j,i=Y0-width//2,X0-width//2
    halo(X0,Y0,266,rgb(36,20,2)*show)
    dst=screen[j:j+width,i:i+width]
    dst+=(tile-dst)*m
    x,y=point_on_dial(hand,118)
    halo(X0+(x-310)*scale/2,Y0+(y-310)*scale/2,33,rgb(512,250,61)*show,True)
    for i in range(3):
        a=t*.47+i*2.4
        halo(X0+143*scale*sin(a),Y0-143*scale*cos(a),42,rgb(255,179,66)*show,True)






topper=estrella()
def crown(t,k,star,flash):
    cy=1242+(Y0-1242)*k
    if star+.02*flash<.0001:return
    flash*=ease(MIDNIGHT-.01,MIDNIGHT+.056,t)
    k=(.81+.28*flash)*star
    if k>.002:
        m=cv.getRotationMatrix2D((160,160),25*(1-star),k)
        add_at(cv.warpAffine(topper,m,(320,320))*star,X0,cy)
    halo(X0,cy,255,rgb(98,40,6)*(star+3*flash))
    halo(X0,cy,round(157+75*flash),rgb(546,377,109)*(star+flash*3),True)
    halo(X0,cy,55,rgb(210,166,94)*(star+flash*2))
    halo(X0,cy,343,rgb(146,95,35)*flash)
    p=dust_u*2*pi
    dt=max(0,t-MIDNIGHT)
    r=dt/(.58+dt)*(70+dust_z*546)
    b=star*sat(1-dt/(1.25+dust_age*2))**2
    letters(X0+r*cos(p),Y0+r*sin(p)+dt*dt*69,b[:,None]*rgb(456,302,110),dust_id,13)

# Each shell follows a drag-limited arc. The point trail samples earlier times.
shells=[(27.16,176,443,238,(255,81,88)),(27.72,860,472,230,(53,151,255)),
        (28.79,233,624,181,(255,173,61)),(29.24,840,747,193,(255,91,50)),
        (29.9,825,504,222,(238,163,61)),(30.32,167,492,244,(79,181,255)),
        (31.02,808,719,187,(72,151,255)),(31.62,245,665,171,(255,48,91)),
        (32.15,831,526,173,(255,147,31))]
rays=rand((6,len(shells),94)).astype(F)
ash_id=ids('..**✦✦+',94*28)
def fireworks(t):
    for n,(start,x,y,r,color) in enumerate(shells):
        dt=t-start
        if not 0<dt<2.15:continue
        a,z,b,h,l,q=rays[:,n,:]
        a=a*6.283
        z=(1-z**2)**.5
        span=.9+1.15*l
        trail=np.linspace(0,1,28,dtype=F)[:,None]
        age=np.maximum(0,F(dt)-trail*(.34+.16*q))
        rad=r*(1-exp(-age*2.25))*z
        xx=x+rad*sin(a)+age**2*11
        yy=y+rad*cos(a)+age*age*61
        fire=(1-trail)**1.6*(.49+.51*sin(19*age+q*12)**2)*ease(span,.31,F(dt))
        fire*=ease(.0,.08,age)
        tint=rgb(*color)+h[:,None]**4*rgb(134,138,65)
        amp=F(ease(start,start+.04,t)*ease(34.08,33,t))
        letters(xx.ravel(),yy.ravel(),(fire[:,:,None]*tint*amp).reshape(-1,3),ash_id,10)
        for i in range(0,len(a),4):
            halo(xx[0,i],yy[0,i],24,tint[i]*fire[0,i]*amp*1.2,True)
        halo(x,y,155,rgb(*color)*amp*.62*exp(-5*dt))
        halo(x,y,99,rgb(463,307,98)*amp*exp(-4*dt),True)

@lru_cache(None)
def inscription(msg,face,w,h,stroke):
    f=font(face,420)
    l,u,r,b=f.getbbox(msg)
    im=Image.new('L',(r-l+40,b-u+40))
    ImageDraw.Draw(im).text((20-l,20-u),msg,255,font=f,stroke_width=stroke,stroke_fill=255)
    im=im.crop(im.getbbox())
    mask=np.asarray(im.resize((w,h),Image.Resampling.LANCZOS),F)/255
    mask=np.pad(mask,9)
    y,x=np.mgrid[:h+18,:w+18].astype(F)
    dist=cv.distanceTransform((mask>.5).astype(np.uint8),cv.DIST_L2,5)
    v,u=np.gradient(cv.GaussianBlur(dist,(5,5),.83))
    bevel=ridge(dist-2,2.45)
    grad=np.interp(y,[0,h*.2,h*.49,h*.53,h*.83,h],[1,.86,.52,.36,.86,.47]).astype(F)
    shine=grad+.32*bevel+.72*(u+v)*bevel+.15*cos(x*.031+y*.016)
    grain=halftone(w+18,h+18,7)
    gold=(rgb(93,31,0)+shine[:,:,None]*rgb(223,164,73))*(.89+.48*grain)
    ys,xs=np.where(mask[::4,::4]>.52)
    xs,ys=xs*4,ys*4
    local=np.random.default_rng(2027)
    dust=local.random((4,len(xs))).astype(F)
    letters_=local.choice([CHARS.index(c) for c in '2027✦.*+'],len(xs)).astype(np.int32)
    return mask,gold,x,y,xs,ys,dust,letters_

def write_in_gold(t,year):
    if t<26.68 or t>=35.38:return
    mask,gold,x,y,xs,ys,dust,chars=inscription(year,'timesbd.ttf',738,231,1)
    w=mask.shape[1]
    f,dir_,u,v=dust
    cx=X0
    cy=192
    dt=t-MIDNIGHT
    arc=dir_*2*pi
    join=ease(.08+f*.43,1.29+.69*f,dt)
    leave=ease(33+.73*u,34.96+.35*f,t)
    ox,oy=spiral(t-LENGTH,v,f*1.37)
    tx=(xs-w//2)*join+sin(arc)*u*219*sin(pi*join)+cx
    ty=(ys-mask.shape[0]//2)*join+cos(arc)*u*139*sin(pi*join)+cy
    tx+=leave*(ox-tx)+sin(pi*leave)*cos(arc)*144
    ty+=leave*(oy-ty)+sin(pi*leave)*sin(arc)*98
    amount=(.245+.44*sin(16*t+u*27)**2)*ease(.045,.41,dt)*ease(35.32,34.13,t)
    amount*=(1-.91*ease(.59,1,join)*ease(.26,0,leave))
    letters(tx,ty,amount[:,None]*rgb(490,282,72),chars,11)
    wipe=ease(.98,1.73,dt-.23*x/w)*ease(34.11,33.34,t-.15*x/w)
    glint=ridge(x+y*.38-(t-28.51)*377,72)
    image=mask[:,:,None]*(gold+glint[:,:,None]*rgb(227,196,133))*wipe[:,:,None]
    add_at(image,cx,cy)
    for i in range(45,len(xs),130):
        a=(.5+.5*sin(t*4.37+u[i]*57))**14
        halo(tx[i],ty[i],50,rgb(391,270,120)*a*ease(.54,1.34,dt)*ease(34.94,33.48,t),True)

def wish(t,msg):
    if t<28.53 or t>34.29:return
    m,gold,x,y,*_=inscription(msg,'MTCORSVA.TTF',771,111,3)
    w=m.shape[1]
    u=x/w
    fade=ease(0,.28,t-28.53-u*1.37)*ease(34.2,33.12,t)
    a=(m*fade)[:,:,None]
    img=a*(gold*.56+rgb(193,136,63))
    add_at(img,X0,395)
    q=sat((t-28.53)/1.37)
    halo(X0+(q-.5)*w,405,68,rgb(471,302,75)*ease(28.53,28.8,t)*ease(30.29,29.89,t),True)
    for sign in (-1,1):
        halo(X0+sign*421,389,50,rgb(321,210,73)*fade[0,-1],True)






# These are the actual instructions that the viewer sees in the editor.
def new_year(t):
    global screen
    screen = back.copy()
    snowfall(t)
    angle = .135 * sin(t * .69 - .7)
    zoom = camera(t)
    midnight = 26.68

    # Follow the golden spark
    phase = t if t < 30 else t - LENGTH
    x, y = flight(phase, angle)
    spark = float(x), float(y)

    # Blow twenty glass ornaments
    ruby = rgb(255, 5, 19)
    blue = rgb(9, 63, 255)
    gold = rgb(255, 112, 4)
    colors = [ruby, blue, gold]
    lights = []
    glass = []
    for i, ball in enumerate(score):
        x, y, r = point(ball, angle)
        hue = colors[ball[3]]
        note = ball[4]

        # Light each one on a note
        age = t - note
        glow = ease(-.13, .07, age)
        glow += .55 * pulse(age, .09, .16)
        glow *= 1 + .063 * sin(6*t + i)
        reveal = form(t, i)
        lights.append((x-X0, y, r, hue, glow))
        pos = reframe(x, y, r, zoom)
        glass.append((pos, hue, glow, reveal))

    # Reflections in the needles
    flash = pulse(t, midnight + .08, .19)
    star = ease(26.68, 26.89, t)
    star *= ease(34.01, 33.19, t)
    shine = star + flash * 2
    canopy(t, angle, zoom, lights,
           spark, shine)
    hooks(t, angle, zoom)
    strings(t, angle, zoom)

    # Swing from a golden thread
    for i, ornament in enumerate(glass):
        bauble(t, i, *ornament, zoom, spark)

    # Ten seconds to midnight
    seconds = countdown(t, midnight)
    hand = 2 * pi * seconds / 60
    clock_face(t, hand, seconds)
    comet(t, angle, spark)

    # The sky lights up
    crown(t, zoom, star, flash)
    fireworks(t)
    year = "2027"
    write_in_gold(t, year)
    wish(t, "Happy New Year!")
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
STEP=46
paneH=1920-H
header=58
listing=inspect.getsource(new_year).rstrip().splitlines()
line0=inspect.getsourcelines(new_year)[1]
def edit_pane():
    lines=listing*2+listing[:14]
    page=Image.new('RGB',(W,STEP*len(lines)),(5,9,17))
    d=ImageDraw.Draw(page)
    f=font('consola.ttf',35)
    fb=font('consolab.ttf',35)
    fc=font('consolai.ttf',32)
    num=font('consola.ttf',26)
    for i,src in enumerate(lines):
        y=i*STEP+2
        d.text((76,y+7),str(line0+i%len(listing)),(82,100,121),num,anchor='rt')
        for q in re.finditer(r'#.*|".*?"|\d+\.?\d*|\w+|[^\s]',src):
            z=q.group()
            color=(206,221,233);face=f
            if z.startswith('#'):color=(121,169,160);face=fc
            elif z.startswith('"'):color=(255,222,147)
            elif keyword.iskeyword(z):color=(224,152,255);face=fb
            elif z[0].isdigit():color=(255,180,118)
            elif z in ['ruby','red']:color=(255,119,123)
            elif z in ['ice','blue']:color=(118,174,255)
            elif z in ['gold','midnight','star','flash','spark','glow','year']:color=(252,205,97)
            elif src[q.end():].startswith('('):color=(107,222,193);face=fb
            elif z in '()[]':color=(249,207,124)
            elif z in '.,+-*/=':color=(125,173,207)
            d.text((110+q.start()*f.getlength('0'),y),z,color,face)
    p=Image.new('RGB',(W,header),(8,15,24))
    d=ImageDraw.Draw(p)
    d.line((0,0,W-1,0),fill=(45,65,75),width=2)
    d.line((33,0,297,0),fill=(78,213,181),width=3)
    d.polygon([(49,20),(49,40),(66,30)],fill=(97,220,171))
    d.text((91,11),'new_year.py',(197,215,223),font('consola.ttf',30))
    return np.asarray(page),np.asarray(p)
page,bar=edit_pane()



def source(t):
    marks=['def new_year','Follow','Blow','ruby =','for i, ball','Light each','Reflections','Swing','Ten seconds','hand =','The sky','fireworks(t','year =','wish(t','return expose']
    ix=[next(i for i,s in enumerate(listing) if mark in s) for mark in marks]+[len(listing)]
    times=[0,3.89,5.55,6.62,8.82,10.5,15.39,19.41,22.12,24.34,26.68,27.72,28.79,30.32,34.92,LENGTH]
    current=np.interp(t,times,ix)
    offset=(len(listing)+current-3)*STEP


    j=int(offset)
    h=paneH-header
    rows=cv.addWeighted(page[j:j+h],1-(offset-j),page[j+1:j+1+h],offset-j,0)
    # active row illumination
    rows[3*STEP:4*STEP]=cv.add(rows[3*STEP:4*STEP],(9,24,31,0))
    rows[3*STEP:4*STEP,91:95]=[81,207,182]
    rows[:,92:93]=[34,54,67]
    rows[:14]=(rows[:14]*np.linspace(.35,1,14)[:,None,None]).astype(np.uint8)
    rows[-105:]=(rows[-105:]*np.linspace(1,.17,105)[:,None,None]).astype(np.uint8)
    return np.vstack([bar,rows])
def picture(t):
    return np.vstack((new_year(t),source(t)))





FRAMES=round(FPS*LENGTH)
RATE=48000
def soundtrack(recording,target):
    # Retain the natural decay just beyond the edit. It joins the first note.
    data=sp.check_output(['ffmpeg','-v','error','-i',str(recording),
                '-t','36.18','-ar',str(RATE),'-ac','2','-f','f32le','-'])
    track=np.frombuffer(data,dtype='<f4').reshape(-1,2)
    frames=round(RATE*LENGTH)
    audio=track[:frames].copy()
    n=round(.62*RATE)
    if len(track)<frames+n:raise ValueError('Expected the complete supplied recording')
    t=np.arange(frames)/RATE
    audio[:n]+=track[frames:frames+n]*ease(.61,.014,t[:n,None])
    gain=1.93+1.64*(ease(7.35,4.31,t)+ease(31.2,34.18,t))
    audio*=(10**(gain/20))[:,None]
    audio*=min(1.,.835/np.max(abs(audio)))
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(RATE),'-ac','2',
            '-i','-','-c:a','pcm_s24le',str(target)],input=audio.tobytes(),check=True)

def frames(indices,workers):
    # Bounded queue keeps memory use independent of the length of the Short.
    if workers==1:
        for i in indices:yield picture(i/FPS)
        return
    from concurrent.futures import ProcessPoolExecutor
    from collections import deque
    with ProcessPoolExecutor(max_workers=workers) as pool:
        queue=deque()
        for i in indices:
            queue.append(pool.submit(picture,i/FPS))
            if len(queue)>=2*workers:yield queue.popleft().result()
        for pending in queue:yield pending.result()

def render(recording,final,workers):
    import tempfile
    if final.exists():raise FileExistsError(final)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'loop.wav'
        if recording is None:
            sp.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
                    '-t',str(LENGTH),str(wav)],check=True)
        else:soundtrack(recording,wav)
        args=['ffmpeg','-hide_banner','-loglevel','error','-n',
              '-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-',
              '-i',str(wav),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
              '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
              '-c:v','libx264','-preset','fast','-threads','5','-crf','15','-g','60',
              '-c:a','aac','-b:a','256k','-ar','48000','-t',str(LENGTH),
              '-movflags','+faststart',str(final)]
        start=time.perf_counter()
        with sp.Popen(args,stdin=sp.PIPE) as encoder:
            for i,frame in enumerate(frames(range(FRAMES),workers)):
                encoder.stdin.write(frame)
                if (i+1)%60==0 or i==FRAMES-1:
                    print(f'{i+1:4d}/{FRAMES}   {time.perf_counter()-start:.1f} s',flush=True)
            encoder.stdin.close()
            if encoder.wait():raise RuntimeError('FFmpeg failed')
        print('Saved',final,flush=True)
if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output',type=Path,default=Path('New-Year-2027.mp4'))
    cli.add_argument('--jobs',type=int,default=min(4,os.cpu_count() or 1))
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--silent',action='store_true')
    mode.add_argument('--stills',nargs='+',metavar='SECONDS')
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--audio',type=Path)
    args=cli.parse_args()
    if args.stills:
        for s in args.stills:
            t=float(s)
            if not 0<=t<=LENGTH:cli.error('Out of range')
            if not cv.imwrite('frame_'+str(t)+'.png',picture(t)[:,:,::-1]):raise IOError(s)
    elif args.check:
        assert np.array_equal(picture(0.),picture(LENGTH))
        assert FRAMES==1065 and len(score)==20
        print('Loop endpoints match. Rendering',FRAMES,'unique time samples.')
    else:
        render(args.audio,args.output,max(1,args.jobs))





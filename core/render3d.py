"""3D v2: rasterizador próprio (numpy + numba), z-buffer, sombras suaves, oclusão e malhas arredondadas.
Biblioteca: cenários e personagens 3D (usada por cenas.py)."""
import math,sys,os
from functools import lru_cache
import numpy as np
from numba import njit,prange
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from comum import *
from render2d import grad

SS=1.5;RW,RH=int(W*SS),int(H*SS)
TAU=2*math.pi

def lin(c): return (np.array(c,np.float32)/255.)**2.2
def smooth(a,b,x):
    u=min(1.,max(0.,(x-a)/(b-a)));return u*u*(3-2*u)
def mix(a,b,u): return np.array(a,float)*(1-u)+np.array(b,float)*u
def norm(v):
    v=np.asarray(v,float);return v/(np.linalg.norm(v)+1e-12)
def Rx(a): c,s=math.cos(a),math.sin(a);return np.array(((1,0,0),(0,c,-s),(0,s,c)))
def Ry(a): c,s=math.cos(a),math.sin(a);return np.array(((c,0,s),(0,1,0),(-s,0,c)))
def Rz(a): c,s=math.cos(a),math.sin(a);return np.array(((c,-s,0),(s,c,0),(0,0,1)))

# ------------------------------------------------------------------ malhas
class M:
    __slots__=('V','N','C','A','F','cast')
    def __init__(s,V,N,F,col,emis=0.,spec=.08,mat=0,cast=True):
        s.V=np.asarray(V,np.float32);s.N=np.asarray(N,np.float32);s.F=np.asarray(F,np.int32)
        n=len(s.V)
        s.C=np.empty((n,3),np.float32);s.C[:]=col if isinstance(col,np.ndarray) and col.ndim==2 else lin(col)
        s.A=np.empty((n,3),np.float32);s.A[:]=(emis,spec,mat)
        s.cast=np.full(len(s.F),cast)
    def tf(s,R,t):
        o=M.__new__(M);R=np.asarray(R,np.float32)
        o.V=s.V@R.T+np.asarray(t,np.float32);o.N=s.N@R.T;o.C=s.C;o.A=s.A;o.F=s.F;o.cast=s.cast
        return o
def join(ms):
    off=np.cumsum([0]+[len(m.V) for m in ms[:-1]])
    return (np.concatenate([m.V for m in ms]),np.concatenate([m.N for m in ms]),np.concatenate([m.C for m in ms]),
            np.concatenate([m.A for m in ms]),np.concatenate([m.F+o for m,o in zip(ms,off)]).astype(np.int32),
            np.concatenate([m.cast for m in ms]))
@lru_cache(None)
def gridF(nu,nv):
    i=np.arange(nu*nv).reshape(nu,nv);a=i[:-1,:-1].ravel();b=i[1:,:-1].ravel();c=i[1:,1:].ravel();d=i[:-1,1:].ravel()
    return np.concatenate([np.stack([a,b,c],1),np.stack([a,c,d],1)])
def gridN(P,center=None,closed=False):
    du=np.gradient(P,axis=0);dv=np.gradient(P,axis=1)
    if closed:
        du[0]=du[-1]=P[1]-P[-2]
    N=np.cross(du,dv)
    l=np.linalg.norm(N,axis=2,keepdims=True)
    N=N/np.maximum(l,1e-12)
    c=P.reshape(-1,3).mean(0) if center is None else np.asarray(center)
    if np.sum(N*(P-c))<0: N=-N
    return N
@lru_cache(None)
def usphere(nu,nv):
    a=np.linspace(0,TAU,nu)[:,None];t=np.linspace(0,math.pi,nv)[None,:]
    P=np.stack([np.sin(t)*np.sin(a),np.cos(t)*np.ones_like(a),np.sin(t)*np.cos(a)],2)
    return P.reshape(-1,3)
def ell(c,r,col,nu=22,nv=14,**kw):
    u=usphere(nu,nv);r=np.asarray(r,float)
    N=u/r;N/=np.linalg.norm(N,axis=1,keepdims=True)
    return M(u*r+c,N,gridF(nu,nv),col,**kw)
def tube(pts,rad,col,seg=10,caps=True,closed=False,**kw):
    pts=np.asarray(pts,float);n=len(pts)
    rad=np.full(n,rad,float) if np.isscalar(rad) else np.asarray(rad,float)
    T=np.gradient(pts,axis=0)
    if closed: T[0]=T[-1]=pts[1]-pts[-2]
    T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-12)
    up=np.array((0.,0,1)) if abs(T[0][2])<.9 else np.array((1.,0,0))
    X=np.empty((n,3));x=norm(np.cross(up,T[0]))
    for i in range(n):
        x=norm(x-T[i]*(x@T[i]));X[i]=x
    Y=np.cross(T,X)
    a=np.linspace(0,TAU,seg)
    Nn=X[:,None,:]*np.cos(a)[None,:,None]+Y[:,None,:]*np.sin(a)[None,:,None]
    P=pts[:,None,:]+Nn*rad[:,None,None]
    ms=[M(P.reshape(-1,3),Nn.reshape(-1,3),gridF(n,seg),col,**kw)]
    if caps and not closed:
        for i in(0,-1): ms.append(ell(pts[i],(rad[i],)*3,col,12,8,**kw))
    return ms
def capsule(a,b,r1,r2,col,**kw):
    a=np.asarray(a,float);b=np.asarray(b,float)
    return tube([a+(b-a)*u for u in np.linspace(0,1,5)],np.linspace(r1,r2,5),col,seg=14,**kw)
def torus(c,R,r,col,axis='z',n=36,**kw):
    a=np.linspace(0,TAU,n)
    rx,ry=(R,R) if np.isscalar(R) else R
    if axis=='z': P=np.stack([rx*np.cos(a),ry*np.sin(a),0*a],1)
    elif axis=='y': P=np.stack([rx*np.cos(a),0*a,ry*np.sin(a)],1)
    else: P=np.stack([0*a,ry*np.sin(a),rx*np.cos(a)],1)
    return tube(P+c,r,col,seg=8,closed=True,**kw)
def lathe(prof,col,a0=0,a1=TAU,nu=48,folds=0.,nf=11,**kw):
    prof=np.asarray(prof,float)  # (y,rx,rz)
    a=np.linspace(a0,a1,nu)[:,None];y=prof[:,0][None,:]
    k=np.linspace(1,0,len(prof))[None,:]
    m=1+folds*np.sin(a*nf)*k
    P=np.stack([prof[:,1][None,:]*np.sin(a)*m,np.broadcast_to(y,m.shape),prof[:,2][None,:]*np.cos(a)*m],2)
    N=gridN(P,center=(0,prof[:,0].mean(),0),closed=(a1-a0)>6.28)
    return M(P.reshape(-1,3),N.reshape(-1,3),gridF(nu,len(prof)),col,**kw)
def rbox(c,size,col,r=.05,sub=2,**kw):
    h=np.asarray(size,float)/2;r=min(r,h.min()*.98)
    def coords(i):
        e=h[i]-r
        edge=np.array((0,.3,.65))*r
        return np.concatenate([-h[i]+edge,np.linspace(-e,e,sub+1),h[i]-edge[::-1]])
    ms=[]
    for ax in range(3):
        u,v=[i for i in range(3) if i!=ax]
        for s in(-1,1):
            cu,cv=coords(u),coords(v)
            P=np.zeros((len(cu),len(cv),3));P[...,ax]=s*h[ax];P[...,u]=cu[:,None];P[...,v]=cv[None,:]
            I=np.clip(P,-(h-r),h-r);D=P-I;D/=np.maximum(np.linalg.norm(D,axis=2,keepdims=True),1e-12)
            ms.append(M((I+D*r+c).reshape(-1,3),D.reshape(-1,3),gridF(len(cu),len(cv)),col,**kw))
    return ms
def quad(p0,p1,p2,p3,col,n=(0,0,1),sub=1,**kw):
    u=np.linspace(0,1,sub+1)[:,None,None];v=np.linspace(0,1,sub+1)[None,:,None]
    p0,p1,p2,p3=[np.asarray(p,float) for p in(p0,p1,p2,p3)]
    P=(p0*(1-u)+p1*u)*(1-v)+(p3*(1-u)+p2*u)*v
    return M(P.reshape(-1,3),np.tile(norm(n),((sub+1)**2,1)),gridF(sub+1,sub+1),col,**kw)

# ------------------------------------------------------------------ personagens
SKIN=(240,184,148);INK=(48,28,32);LIP=(166,70,74)
HR=np.array((.62,.60,.57))
def zs(x,y,d=0.):
    q=1-(x/HR[0])**2-(y/HR[1])**2
    return HR[2]*math.sqrt(max(q,.02))+d
def on_face(pts,rad,col,d=.012,**kw):
    return tube([(x,y,zs(x,y,d)) for x,y in pts],rad,col,seg=8,**kw)
@lru_cache(None)
def headmesh(who):
    m=ell((0,0,0),HR,SKIN,56,40,spec=.1)
    V=m.V
    for s in(-1,1):  # blush pintado nos vértices
        d2=((V[:,0]-s*.36)/.15)**2+((V[:,1]+.17)/.10)**2+((V[:,2]-.43)/.25)**2
        w=np.exp(-d2*1.3)[:,None]*(.55 if who=='filha' else .45)
        m.C=m.C*(1-w)+lin((232,108,104))*w
    return m
def haircap(col,front,side,back,part=0.,thick=.1,nu=72,nv=22):
    a=np.linspace(0,TAU,nu)
    ca=np.cos(a);sa=np.sin(a)
    tm=np.where(ca>0,side+(front-side)*np.abs(ca)**1.6,side+(back-side)*np.abs(ca))
    tm=tm+part*np.exp(-((np.angle(np.exp(1j*(a-.55)))/.55)**2))
    u=np.linspace(0,1,nv)
    th=tm[:,None]*u[None,:]
    f=1.012+thick*np.sqrt(np.maximum(0,1-u**5))[None,:]+.010*np.sin(a*17)[:,None]*u[None,:]
    f=f*np.ones((nu,1))
    P=np.stack([HR[0]*np.sin(th)*sa[:,None],HR[1]*np.cos(th),HR[2]*np.sin(th)*ca[:,None]],2)*f[...,None]
    N=P/np.linalg.norm(P,axis=2,keepdims=True)
    return M(P.reshape(-1,3),N.reshape(-1,3),gridF(nu,nv),col,spec=.22)
@lru_cache(None)
def hairparts(who):
    if who=='mae':
        c=(198,195,205)
        ms=[haircap(c,.74,1.62,2.35,thick=.09)]
        ms.append(ell((0,.66,-.12),(.30,.24,.28),c,spec=.22))
        ms+=torus((0,.55,-.10),(.23,.21),.035,(160,150,168),axis='y')
        for k in range(3):  # mechas penteadas para o coque
            x=(k-1)*.22
            ms+=tube([(x*1.6,.42,.45),(x*1.2,.59,.28),(x*.6,.65,.06)],[.012,.030,.012],(224,222,230),seg=6)
    else:
        c=(78,44,34)
        ms=[haircap(c,.76,1.75,2.45,part=.20,thick=.11)]
        # cabelo comprido atrás
        ms.append(lathe([(-1.02,.50,.30),(-.8,.66,.42),(-.4,.69,.52),(0,.665,.60),(.25,.58,.55)],c,a0=math.radians(100),a1=math.radians(260),folds=.025,nf=22,spec=.22))
        for s in(-1,1):
            ms+=tube([(s*.54,.30,.19),(s*.625,.0,.17),(s*.62,-.35,.17),(s*.57,-.68,.19),(s*.52,-.88,.22)],[.07,.13,.12,.10,.025],c,spec=.22)
        ms+=tube([(.20,.57,.35),(-.06,.52,.485),(-.30,.40,.49),(-.47,.22,.40)],[.03,.075,.07,.015],(92,52,40),spec=.22)
        ms+=torus((.50,.35,.36),(.07,.07),.028,(236,190,90),axis='z')
        for k,x in enumerate((-.36,-.18,0,.18,.36)):
            ms+=tube([(x*.45,.55,-.45),(x*.9,.25,-.62),(x*1.25,-.15,-.65),(x*1.35,-.6,-.52),(x*1.3,-.98,-.36)],
                     [.012,.04,.045,.04,.008],(96,56,42) if k%2 else (62,34,28),seg=7,spec=.2)
    return ms
def lid(cx,cy,cut,slant,col):
    rx,ry,rz=.136,.165,.095
    xs=np.linspace(-rx*.999,rx*.999,15)
    top=ry*np.sqrt(1-(xs/rx)**2)
    low=np.clip(cut*ry+slant*xs,-top,top)
    u=np.linspace(0,1,8)[None,:]
    Y=top[:,None]*(1-u)+low[:,None]*u
    Z=rz*np.sqrt(np.maximum(0,1-(xs[:,None]/rx)**2-(Y/ry)**2))
    base=zs(cx,cy,-.012)
    P=np.stack([xs[:,None]*np.ones_like(u)+cx,Y+cy,Z+base+.004],2)
    N=np.stack([P[...,0]-cx,P[...,1]-cy,(P[...,2]-base)*2.5],2);N/=np.linalg.norm(N,axis=2,keepdims=True)
    edge=[(cx+x,cy+y,base+rz*math.sqrt(max(0,1-(x/rx)**2-(y/ry)**2))+.012) for x,y in zip(xs,low)]
    return [M(P.reshape(-1,3),N.reshape(-1,3),gridF(15,8),col)]+tube(edge,.017,INK,seg=6)
def face(who,mood,blink,tear,gaze,talk,t):
    mae=who=='mae';ms=[]
    EX,EY=.225,-.015
    brow=(150,140,150) if mae else (66,36,30)
    for s in(-1,1):
        cx=s*EX;base=zs(cx,EY,-.012)
        closed=blink or mood=='alivio'
        if closed:
            up=.05 if mood=='alivio' else -.025
            ms+=on_face([(cx+u*.11,EY+up*(1-u*u)) for u in np.linspace(-1,1,9)],.022,INK,d=.015)
        else:
            ms.append(ell((cx,EY,base),(.128,.155,.075),(250,246,240),22,16,spec=.3,emis=.14))
            gx,gy=gaze
            ix,iy=cx+gx*.045-s*.008,EY+gy*.045-.008
            k=1.08 if mood=='surpresa' else 1.
            ms.append(ell((ix,iy,base+.060),(.078/k,.094/k,.030),(98,58,40),spec=.4,emis=.1))
            ms.append(ell((ix,iy,base+.080),(.045/k,.056/k,.016),(28,14,16),spec=.4))
            ms.append(ell((ix+.028,iy+.036,base+.098),(.020,.022,.008),(255,255,255),10,8,emis=1.))
            ms.append(ell((ix-.024,iy-.030,base+.096),(.009,.009,.005),(255,255,255),8,6,emis=.8))
            cut,sl={'feliz':(.78,-s*.0),'triste':(.46,-s*.34),'surpresa':(1.05,0),'brava':(.38,s*.42),'neutro':(.68,0)}[mood]
            skin=(228,170,138)
            ms+=lid(cx,EY,cut,sl,skin)
        # sobrancelhas
        inner,mid,outer={'triste':(.305,.255,.185),'feliz':(.262,.312,.262),'surpresa':(.30,.355,.30),
            'brava':(.150,.215,.270),'neutro':(.23,.255,.23),'alivio':(.29,.27,.215)}[mood]
        ms+=on_face([(s*.09,EY+inner),(s*.215,EY+mid),(s*.35,EY+outer)],[.026,.034,.018] if mae else [.021,.028,.013],brow,d=.028)
        # orelhas e brincos
        ms.append(ell((s*.61,-.05,-.02),(.075,.13,.09),SKIN))
        ms.append(ell((s*.645,-.20,.03),(.038,.038,.038),(236,190,90),12,8,spec=.9))
    ms.append(ell((0,-.125,zs(0,-.125,.0)),(.062,.052,.058),(228,158,128),spec=.15))
    my=-.30
    if talk is not None:
        o=.025+.09*talk
        ms.append(ell((0,my,zs(0,my,-.028)),(.105,o,.05),(96,30,40)))
        ms+=on_face([(math.cos(a)*.107,my+math.sin(a)*o) for a in np.linspace(0,TAU,20)],.016,LIP)
    elif mood=='surpresa':
        ms.append(ell((0,my-.02,zs(0,my-.02,-.025)),(.070,.088,.045),(96,30,40)))
        ms+=on_face([(math.cos(a)*.073,my-.02+math.sin(a)*.09) for a in np.linspace(0,TAU,20)],.017,LIP)
    elif mood in('feliz','alivio'):
        xs=np.linspace(-1,1,13)
        top=[(u*.17,my+.035*u*u) for u in xs]
        bot=[(u*.17,my+.035-.125*(1-u*u)) for u in xs]
        P=np.array([[(x,y,zs(x,y,.006)) for x,y in((a[0],a[1]),(b[0],b[1]))] for a,b in zip(top,bot)])
        ms.append(M(P.reshape(-1,3),np.tile((0,-.1,1.),(26,1)),gridF(13,2),(104,34,44)))
        ms+=on_face([(u*.115,my+.035*u*u*.5-.016) for u in np.linspace(-1,1,9)],.019,(250,244,236),d=.01)
        ms+=on_face(top,.017,LIP,d=.014);ms+=on_face(bot,.020,LIP,d=.014)
    elif mood=='triste':
        ms+=on_face([(u*.125,my-.01-.062*u*u) for u in np.linspace(-1,1,13)],.022,LIP)
    elif mood=='brava':
        ms+=on_face([(u*.12,my-.01-.03*u*u+.008*u) for u in np.linspace(-1,1,11)],.022,LIP)
    else:
        ms+=on_face([(u*.10,my+.012*u*u) for u in np.linspace(-1,1,9)],.021,LIP)
    if mae:
        wr=(204,138,112)
        for s in(-1,1):
            ms+=on_face([(s*.17,-.19),(s*.215,-.255),(s*.22,-.32)],[.006,.010,.004],wr,d=.004)
            ms+=on_face([(s*.37,.01),(s*.425,.025)],[.008,.003],wr,d=.004)
            # óculos
            gz=zs(s*EX,EY,.118)
            a_=np.linspace(0,TAU,36);rx_=.172*np.cos(a_)
            ms+=tube(np.stack([s*EX+rx_,EY-.005+.168*np.sin(a_),gz-.32*np.maximum(0,s*rx_)],1),.0145,(112,74,66),seg=8,closed=True,spec=.8)
            ms+=tube([(s*(EX+.17),EY+.03,gz-.055),(s*.54,EY+.05,.36),(s*.64,EY+.03,.02)],.0135,(112,74,66),seg=6,spec=.8)
        ms+=tube([(-.056,EY+.035,zs(EX,EY,.118)),(0,EY+.065,zs(0,0,.03)),(.056,EY+.035,zs(EX,EY,.118))],.0135,(112,74,66),seg=6,spec=.8)
    if tear:
        for s in(-1,1):
            u=(t*.55+(0 if s<0 else .45))%1
            x=s*(.255+.05*u);y=-.175-.26*u
            ms+=tube([(x-s*.012,y+.075,zs(x,y+.075,.02)),(x,y,zs(x,y,.034))],[.006,.033],(150,208,255),seg=10,spec=1.,emis=.35)
            ms+=on_face([(s*.215,-.15),(s*.25,-.22),(x,y+.07)],.009,(176,206,236),d=.008,emis=.25,spec=1.)
    return ms
def ik(S,T,l1,l2,pole):
    S=np.asarray(S,float);T=np.asarray(T,float);d=T-S;L=np.linalg.norm(d)
    L2=min(max(L,.12),l1+l2-1e-3);u=d/(L+1e-12);T=S+u*L2
    a=(l1*l1-l2*l2+L2*L2)/(2*L2);h=math.sqrt(max(0,l1*l1-a*a))
    p=np.asarray(pole,float);p=norm(p-u*(p@u))
    return S+u*a+p*h,T

class P:
    """personagem; hands em coordenadas locais (olha para +z). hands[0] = x negativo."""
    def __init__(s,who,x,z,yaw=0,mood='neutro',t=0,head=(0,0,0),hands=(None,None),tear=False,gaze=(0,0),talk=None,walk=None,sit=0.):
        s.who=who;s.R=Ry(yaw);off=0 if who=='mae' else 1.7
        br=.012*math.sin(t*2.3+off)
        bob=0 if walk is None else .05*abs(math.sin(walk))
        s.o=np.array((x,bob,z))
        mae=who=='mae';dress=(142,82,142) if mae else (42,132,146);dk=(112,60,114) if mae else (28,102,116)
        up=br-sit
        ms=[]
        # pernas
        for i,sg in enumerate((-1,1)):
            az=0;ay=0
            if walk is not None:
                az=.28*math.sin(walk+i*math.pi);ay=.13*max(0,math.cos(walk+i*math.pi))
            ms+=capsule((sg*.19,.85-sit*.6,0),(sg*.19,.14+ay,az),.13,.095,SKIN)
            ms.append(ell((sg*.19,.095+ay,az+.07),(.16,.11,.25),(62,36,40),spec=.4))
        # saia
        hem=.46
        ms.append(lathe([(hem,.67,.52),(hem+.16,.62,.49),(.92-sit*.5,.50,.40),(1.24-sit,.39,.31)],dress,folds=.045))
        ms+=torus((0,hem+.005,0),(.665,.515),.022,dk,axis='y',n=48)
        # tronco
        ms.append(lathe([(1.18+up*.5-sit*.5,.385,.31),(1.40+up,.40,.325),(1.66+up,.47,.335),(1.84+up,.43,.285),(1.95+up,.30,.22),(2.02+up,.15,.14)],dress))
        ms+=torus((0,1.22-sit,0),(.397,.318),.040,(236,222,200) if mae else dk,axis='y')
        ms+=capsule((0,1.90+up,0),(0,2.12+up,0),.15,.15,SKIN)
        if mae:
            cream=(246,234,212)
            ms.append(lathe([(.66-sit*.12,.668,.535),(.92-sit*.5,.545,.44),(1.22-sit,.42,.338)],cream,a0=-.95,a1=.95,nu=24))
            ms.append(lathe([(1.22-sit,.42,.338),(1.42+up,.428,.352),(1.64+up,.488,.358)],cream,a0=-.52,a1=.52,nu=14))
            for sg in(-1,1):
                ms+=tube([(sg*.24,1.63+up,.315),(sg*.25,1.84+up,.262),(sg*.19,1.98+up,.17)],.025,cream,seg=8)
            ms+=torus((0,.96-sit*.5,.425),(.13,.01),.014,(210,190,160),axis='z')
        else:
            for sg in(-1,1):  # gola
                ms+=tube([(sg*.02,1.80+up,.332),(sg*.16,1.92+up,.272),(sg*.23,1.98+up,.17)],[.035,.045,.03],(240,230,212),seg=8)
            for k in range(3): ms.append(ell((0,1.68-.16*k+up,.340-.006*k),(.032,.032,.022),(240,230,212),10,8,spec=.5))
        # braços
        s.hand=[]
        for i,sg in enumerate((-1,1)):
            S=np.array((sg*.43,1.79+up,0))
            H=hands[i]
            if H is None:
                swing=0 if walk is None else .3*math.sin(walk+(1-i)*math.pi)
                H=(sg*.65,.93-sit+br,.09+swing)
            E,H=ik(S,H,.46,.46,(sg*1.,-.35,-.55))
            s.hand.append(s.o+s.R@H)
            ms.append(ell(S,(.165,.17,.16),dress,16,12))
            ms+=capsule(S,E,.15,.12,dress)
            if mae:
                W_=E+(H-E)*.86
                ms+=capsule(E,W_,.12,.095,dress)
                ms+=capsule(E+(H-E)*.76,W_,.108,.108,(236,222,200))
                ms+=capsule(W_,H,.07,.07,SKIN)
            else:
                ms+=capsule(E,H,.095,.07,SKIN)
            ms.append(ell(H,(.105,.115,.095),SKIN,16,12))
            ms+=capsule(H+(-sg*.05,.02,.04),H+(-sg*.09,.09,.08),.043,.032,SKIN)
        # cabeça
        hy,hp,hr=head
        HRm=Ry(hy)@Rx(hp)@Rz(hr);pivot=np.array((0,2.03+up,0));hc=pivot+HRm@np.array((0,.50,.01))
        blink=(t+off*1.3)%3.4<.13
        talkv=talk
        hm=[headmesh(who)]+hairparts(who)+face(who,mood,blink,tear,gaze,talkv,t)
        ms+=[m.tf(HRm,hc) for m in hm]
        s.ms=[m.tf(s.R,s.o) for m in ms]
        s.head=s.o+s.R@hc
    def local(s,p): return s.R.T@(np.asarray(p,float)-s.o)

def to_local(x,z,yaw,p): return Ry(yaw).T@(np.asarray(p,float)-np.array((x,0,z)))

# ------------------------------------------------------------------ objetos e cenários
WOOD=(146,92,58);WOODD=(104,62,42);CREAM=(238,222,196);GOLD=(222,174,86)
def cup(x,y,z,handle=1,col=(244,226,200),band=(190,92,76)):
    ms=[lathe([(y,.10,.10),(y+.03,.135,.135),(y+.27,.168,.168)],col,spec=.5,nu=32),
        lathe([(y+.025,.10,.10),(y+.27,.140,.140)],(205,185,165),nu=32),
        lathe([(y+.215,.001,.001),(y+.216,.140,.140)],(76,40,24),nu=32,spec=.7)]
    ms+=torus((x*0,y+.27,0),.154,.016,col,axis='y',spec=.5)+torus((0,y+.12,0),.152,.014,band,axis='y')
    ms+=torus((handle*.185,y+.15,0),(.07,.085),.026,col,spec=.5)
    ms.append(lathe([(y-.005,.25,.25),(y+.022,.235,.235),(y+.022,.001,.001)],col,spec=.5,nu=32))
    return [m.tf(np.eye(3),(x,0,z)) for m in ms]
def bule(c,tilt):
    col=(196,84,66)
    ms=[ell((0,0,0),(.23,.25,.23),col,spec=.7),lathe([(-.25,.15,.15),(-.19,.19,.19)],(150,60,50)),
        ell((0,.24,0),(.13,.05,.13),col,spec=.7),ell((0,.31,0),(.045,.045,.045),GOLD,spec=.9)]
    ms+=tube([(-.18,-.05,0),(-.31,.03,0),(-.37,.17,0),(-.43,.21,0)],[.075,.055,.040,.030],col,spec=.7)
    ms+=torus((.23,.01,0),(.12,.15),.032,(150,60,50))
    R=Rz(tilt)
    return [m.tf(R,c) for m in ms],np.asarray(c)+R@np.array((-.45,.215,0))
def table(x,z,w,d,top,cloth=None):
    ms=rbox((x,top-.065,z),(w,.13,d),WOOD,r=.045,spec=.3,mat=5)
    for a in(-1,1):
        for b in(-1,1): ms+=capsule((x+a*(w/2-.16),top-.1,z+b*(d/2-.14)),(x+a*(w/2-.12),.02,z+b*(d/2-.12)),.085,.06,WOODD)
    if cloth:
        ms+=rbox((x,top+.006,z),(w*.62,.018,d+.04),cloth,r=.008,mat=3)
        ms+=rbox((x,top-.11,z+d/2+.022),(w*.62,.24,.016),cloth,r=.008,mat=3)
    return ms
def chair(x,z,yaw,seat=.74):
    ms=rbox((0,seat,0),(1.0,.12,.8),WOOD,r=.05,mat=5)
    for a in(-.42,.42):
        ms+=capsule((a,0,.3),(a,seat,.3),.06,.065,WOODD)
        ms+=capsule((a,0,-.34),(a,2.02,-.40),.065,.065,WOODD)
        ms.append(ell((a,2.07,-.40),(.095,.095,.095),WOOD,spec=.4))
    ms+=rbox((0,1.82,-.40),(.84,.25,.08),WOOD,r=.035,mat=5)+rbox((0,1.40,-.39),(.84,.13,.07),WOOD,r=.03,mat=5)
    return [m.tf(Ry(yaw),(x,0,z)) for m in ms]
WZ=-2.4
def wallpiece(x0,x1,y0,y1,col):
    return quad((x0,y0,WZ),(x1,y0,WZ),(x1,y1,WZ),(x0,y1,WZ),col,sub=2,mat=2,spec=0,cast=False)
def room(wall,floor,door=None):
    ms=[quad((-7,0,WZ),(7,0,WZ),(7,0,7),(-7,0,7),floor,n=(0,1,0),sub=14,mat=1,spec=.12,cast=False)]
    if door is None: ms.append(wallpiece(-6,6,0,9,wall))
    else:
        x,w,h=door
        ms+=[wallpiece(-6,x-w/2,0,9,wall),wallpiece(x+w/2,6,0,9,wall),wallpiece(x-w/2,x+w/2,h,9,wall)]
    trim=tuple(int(c*.55) for c in wall)
    spans=[(-6,6)] if door is None else [(-6,door[0]-door[1]/2-.12),(door[0]+door[1]/2+.12,6)]
    for a,b in spans:
        ms+=rbox(((a+b)/2,.14,WZ+.03),(b-a,.28,.08),trim,r=.03,sub=4,cast=False)
        ms+=rbox(((a+b)/2,1.12,WZ+.02),(b-a,.08,.06),trim,r=.025,sub=4,cast=False)
    return ms
def sky(x0,x1,y0,y1,top,bot,z,e=1.):
    m=quad((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),top,sub=10,emis=e,spec=0,cast=False)
    u=np.clip((m.V[:,1]-y0)/(y1-y0),0,1)[:,None]
    m.C=(lin(bot)*(1-u)+lin(top)*u).astype(np.float32)
    return m
def window(x,y,w,h,top,bot,moon=False,sun=False,curtain=None):
    z=WZ+.012
    ms=[sky(x-w/2,x+w/2,y,y+h,top,bot,z,e=.92)]
    # morros ao longe
    hill=tuple(int(c*.5) for c in bot) if not moon else (26,32,62)
    for cx,rx,ry in((x-w*.2,w*.42,h*.2),(x+w*.27,w*.3,h*.15)):
        a=np.linspace(0,math.pi,24)
        outer=np.stack([np.clip(cx+rx*np.cos(a),x-w/2,x+w/2),y+ry*np.sin(a),0*a+z+.006],1)
        inner=outer.copy();inner[:,1]=y
        Pg=np.stack([inner,outer],1)
        ms.append(M(Pg.reshape(-1,3),np.tile((0,0,1.),(48,1)),gridF(24,2),hill,emis=.85,cast=False))
    if moon:
        ms.append(ell((x+w*.22,y+h*.74,z+.01),(.19,.19,.004),(232,238,255),emis=1.,cast=False))
        for dx,dy in((-.3,.8),(-.12,.62),(.35,.42),(-.36,.5),(.06,.88)):
            ms.append(ell((x+w*dx,y+h*dy,z+.01),(.018,.018,.003),(220,228,255),8,6,emis=1.,cast=False))
    if sun: ms.append(ell((x+w*.2,y+h*.36,z+.003),(.24,.24,.003),(255,236,170),emis=1.,cast=False))
    frame=(236,216,188)
    for cx,cy,sx,sy in((x,y-.04,w+.24,.12),(x,y+h+.04,w+.24,.12),(x-w/2-.05,y+h/2,.12,h+.2),(x+w/2+.05,y+h/2,.12,h+.2),(x,y+h/2,.065,h),(x,y+h*.55,w,.065)):
        ms+=rbox((cx,cy,WZ+.06),(sx,sy,.1),frame,r=.025,cast=False)
    ms+=rbox((x,y-.13,WZ+.14),(w+.42,.09,.30),frame,r=.03)
    if curtain:
        ms+=tube([(x-w/2-.5,y+h+.28,WZ+.2),(x+w/2+.5,y+h+.28,WZ+.2)],.035,WOODD)
        for s in(-1,1):
            n=26;u=np.linspace(0,1,n)[:,None];v=np.linspace(0,1,14)[None,:]
            width=.50-.22*np.exp(-((v-.38)/.17)**2)
            X=x+s*(w/2+.34)-s*(u-.45)*width
            Y=(y+h+.28)*(1-v)+(y-.55)*v+0*u
            Z=WZ+.2+.06*np.sin(u*5*math.pi)+0*v
            Pc=np.stack([X,Y,Z],2)
            Nc=gridN(Pc,center=(x+s*(w/2+.34),y+h/2,WZ-3))
            ms.append(M(Pc.reshape(-1,3),Nc.reshape(-1,3),gridF(n,14),curtain,spec=.05))
            ms+=torus((x+s*(w/2+.34),y+h*.62+.0,WZ+.2),(.15,.09),.03,GOLD,axis='y')
    return ms
def shelf(x,y,w=1.1):
    ms=rbox((x,y,WZ+.2),(w,.09,.38),WOOD,r=.025,mat=5)
    for dx,r,h,c in((-.34,.14,.34,(214,150,96)),(.02,.12,.27,(110,150,130)),(.34,.11,.38,(232,206,170))):
        ms.append(lathe([(y+.04,r*.9,r*.9),(y+.1,r,r),(y+h,r,r),(y+h+.05,r*.65,r*.65)],c,spec=.6,nu=24).tf(np.eye(3),(x+dx*w/1.1,0,WZ+.22)))
        ms.append(ell((x+dx*w/1.1,y+h+.07,WZ+.22),(r*.7,.05,r*.7),WOODD))
    return ms
def clock(x,y):
    z=WZ+.06
    ms=[ell((x,y,z),(.38,.38,.05),(244,234,214),32,16,spec=.3)]
    ms+=torus((x,y,z+.02),.38,.045,WOODD,spec=.4)
    for k in range(12):
        a=k*TAU/12
        ms.append(ell((x+.29*math.sin(a),y+.29*math.cos(a),z+.052),(.016,.016,.008),INK,8,6))
    ms+=tube([(x,y,z+.065),(x,y-.17,z+.065)],.024,INK)+tube([(x,y,z+.075),(x,y+.26,z+.075)],.016,INK)  # 6h
    ms.append(ell((x,y,z+.085),(.035,.035,.02),(180,70,60),10,8))
    return ms
def plant(x,y,z,s=1.):
    ms=[lathe([(y,.12*s,.12*s),(y+.24*s,.17*s,.17*s)],(190,104,70),nu=24).tf(np.eye(3),(x,0,z))]
    ms+=torus((x,y+.24*s,z),.17*s,.03*s,(172,90,62),axis='y')
    rnd=np.random.RandomState(int(abs(x*100))+3)
    for k in range(11):
        a=k*2.4;r=.05+.12*rnd.rand();h=.30+.28*rnd.rand()
        ms+=tube([(x,y+.2*s,z),(x+math.sin(a)*r*s*.6,y+(h*.8)*s,z+math.cos(a)*r*s*.5),(x+math.sin(a)*r*s*1.6,y+h*s,z+math.cos(a)*r*s)],[.012*s,.062*s,.01*s],(86+k*4,134+k*3,84),seg=7)
    return ms
def picture(x,y):
    z=WZ+.04
    ms=rbox((x,y,z),(.9,1.08,.06),GOLD,r=.025,spec=.6)+rbox((x,y,z+.02),(.74,.92,.05),(190,214,214),r=.01)
    ms.append(ell((x,y-.30,z+.045),(.24,.17,.012),(42,132,146)))
    ms.append(ell((x,y+.02,z+.046),(.25,.31,.012),(78,44,34)))
    ms.append(ell((x,y+.005,z+.062),(.165,.19,.012),SKIN))
    ms.append(ell((x-.02,y+.15,z+.075),(.20,.10,.012),(78,44,34)))
    for s in(-1,1): ms.append(ell((x+s*.065,y+.015,z+.078),(.019,.026,.006),INK,8,6))
    ms+=tube([(x-.06,y-.07,z+.08),(x,y-.1,z+.08),(x+.06,y-.07,z+.08)],.011,LIP,seg=6)
    return ms
def lamp(x,y,on=True):
    z=-.6
    ms=tube([(x,y+.35,z),(x,y+4,z)],.018,INK)
    ms.append(lathe([(y,.50,.50),(y+.12,.45,.45),(y+.30,.26,.26),(y+.40,.07,.07)],(66,132,120),spec=.6,cast=False).tf(np.eye(3),(x,0,z)))
    ms+=torus((x,y,z),.50,.025,GOLD,axis='y',cast=False)
    ms.append(ell((x,y+.03,z),(.22,.13,.22),(255,226,170),emis=1. if on else .1,cast=False))
    return ms
def doorframe(x,w,h):
    c=(112,70,50)
    ms=[]
    for s in(-1,1): ms+=rbox((x+s*(w/2+.06),h/2,WZ+.05),(.16,h,.18),c,r=.04,sub=4,cast=False)
    ms+=rbox((x,h+.06,WZ+.05),(w+.32,.17,.18),c,r=.04,sub=4,cast=False)
    return ms
def doorleaf(x,w,h,ang,note=False):
    """dobradiça à direita; ang>0 abre para dentro da sala"""
    col=(150,90,60);dk=(122,72,50)
    ms=rbox((-w/2,h/2,0),(w-.03,h-.03,.1),col,r=.025,sub=4,mat=5,spec=.2)
    for cy,sy in((h*.73,h*.34),(h*.25,h*.32)):
        ms+=rbox((-w/2,cy,.045),(w*.68,sy,.04),dk,r=.018,mat=5)
        ms+=rbox((-w/2,cy,.062),(w*.52,sy-.24,.03),col,r=.014,mat=5)
    ms.append(ell((-w+.17,h*.47,.11),(.075,.075,.07),GOLD,spec=1.))
    ms.append(ell((-w+.17,h*.47,.06),(.10,.10,.02),(170,130,60),spec=.8))
    return [m.tf(Ry(ang),(x+w/2,0,WZ-.02)) for m in ms]
def note(c,roll=0.,s=1.):
    ms=rbox((0,0,0),(.56,.44,.016),(255,246,220),r=.007)
    for m in ms: m.A[:,0]=.22
    for i in range(3):
        y=.09-.095*i;n=22;L=.20 if i<2 else .12
        ms+=tube([(-.20+(L+.20)*k/(n-1),y+.012*math.sin(k*2.3+i)*(k%7!=6),.018) for k in range(n)],.0095,(110,78,92),seg=5)
    ms+=tube([(.17,-.13,.02),(.14,-.10,.02),(.17,-.115,.02),(.20,-.10,.02),(.17,-.13,.02)],.011,(196,70,86),seg=6)
    return [m.tf(Rz(roll)*s,c) for m in ms]
def suitcase(c,yaw=0):
    ms=rbox((0,0,0),(.28,.58,.78),(156,74,52),r=.11,spec=.4)
    for z in(-.2,.2): ms+=rbox((0,0,z),(.30,.60,.07),(104,48,36),r=.02)
    ms+=torus((0,.34,0),(.14,.09),.03,INK,axis='x')
    return [m.tf(Ry(yaw),c) for m in ms]
def outside(x,top,bot,ground):
    ms=[sky(x-3.2,x+3.2,-.2,4.6,top,bot,WZ-2.2,e=.86)]
    ms.append(quad((x-3,.004,WZ-2.2),(x+3,.004,WZ-2.2),(x+3,.004,WZ),(x-3,.004,WZ),ground,n=(0,1,0),sub=6,cast=False))
    for dx,r,h in((-.75,.8,1.0),(.2,.55,.7),(.9,.9,1.25)):
        ms.append(ell((x+dx,.1,WZ-2.1),(r,h,.1),(120,100,92),emis=.55,cast=False))
    ms.append(ell((x+.25,2.65,WZ-2.15),(.34,.34,.02),(255,240,190),emis=1.,cast=False))
    return ms

# ------------------------------------------------------------------ renderizador
@njit(parallel=True,fastmath=True,cache=True)
def raster(sx,sy,q,F,skip,w,h,zb,tid,bc):
    nb=24;bh=(h+nb-1)//nb
    for b in prange(nb):
        y0=b*bh;y1=min(h,y0+bh)
        for i in range(F.shape[0]):
            if skip[i]: continue
            a=F[i,0];c=F[i,1];d=F[i,2]
            ax=sx[a];ay=sy[a];bx=sx[c];by=sy[c];cx=sx[d];cy=sy[d]
            lo=max(y0,int(math.floor(min(ay,by,cy))));hi=min(y1,int(math.ceil(max(ay,by,cy)))+1)
            if lo>=hi: continue
            xl=max(0,int(math.floor(min(ax,bx,cx))));xh=min(w,int(math.ceil(max(ax,bx,cx)))+1)
            if xl>=xh: continue
            area=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            if abs(area)<1e-8: continue
            inv=1./area
            for y in range(lo,hi):
                py=y+.5
                for x in range(xl,xh):
                    px=x+.5
                    w1=((px-ax)*(cy-ay)-(py-ay)*(cx-ax))*inv
                    w2=((bx-ax)*(py-ay)-(by-ay)*(px-ax))*inv
                    w0=1.-w1-w2
                    if w0>=-1e-5 and w1>=-1e-5 and w2>=-1e-5:
                        z=w0*q[a]+w1*q[c]+w2*q[d]
                        if z>zb[y,x]:
                            zb[y,x]=z;tid[y,x]=i;bc[y,x,0]=w1;bc[y,x,1]=w2

@njit(parallel=True,fastmath=True,cache=True)
def ssao(tid,bc,F,V,N,q,cam,right,up,fwd,focal,step,lw,lh):
    pos=np.zeros((lh,lw,3),np.float32);nor=np.zeros((lh,lw,3),np.float32);dep=np.full((lh,lw),1e9,np.float32)
    for y in prange(lh):
        for x in range(lw):
            Y=y*step+step//2;X=x*step+step//2
            i=tid[Y,X]
            if i<0: continue
            a=F[i,0];b=F[i,1];c=F[i,2]
            w1=bc[Y,X,0];w2=bc[Y,X,1];w0=1-w1-w2
            w0*=q[a];w1*=q[b];w2*=q[c];s=w0+w1+w2;w0/=s;w1/=s;w2/=s
            px=0.;py=0.;pz=0.;nx=0.;ny=0.;nz=0.
            px=w0*V[a,0]+w1*V[b,0]+w2*V[c,0]-cam[0];py=w0*V[a,1]+w1*V[b,1]+w2*V[c,1]-cam[1];pz=w0*V[a,2]+w1*V[b,2]+w2*V[c,2]-cam[2]
            nx=w0*N[a,0]+w1*N[b,0]+w2*N[c,0];ny=w0*N[a,1]+w1*N[b,1]+w2*N[c,1];nz=w0*N[a,2]+w1*N[b,2]+w2*N[c,2]
            l=math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9
            pos[y,x,0]=px*right[0]+py*right[1]+pz*right[2]
            pos[y,x,1]=px*up[0]+py*up[1]+pz*up[2]
            pos[y,x,2]=-(px*fwd[0]+py*fwd[1]+pz*fwd[2])
            nor[y,x,0]=(nx*right[0]+ny*right[1]+nz*right[2])/l
            nor[y,x,1]=(nx*up[0]+ny*up[1]+nz*up[2])/l
            nor[y,x,2]=-(nx*fwd[0]+ny*fwd[1]+nz*fwd[2])/l
            dep[y,x]=-pos[y,x,2]
    ao=np.ones((lh,lw),np.float32)
    R=.42;NS=20
    for y in prange(lh):
        for x in range(lw):
            if dep[y,x]>1e8: continue
            rp=focal/step*R/dep[y,x]
            rot=((x*7+y*13)%16)*.3927
            occ=0.
            for k in range(NS):
                r=rp*math.sqrt((k+.5)/NS);a=k*2.39996+rot
                X=int(x+r*math.cos(a)+.5);Y=int(y+r*math.sin(a)+.5)
                if X<0 or Y<0 or X>=lw or Y>=lh or dep[Y,X]>1e8: continue
                vx=pos[Y,X,0]-pos[y,x,0];vy=pos[Y,X,1]-pos[y,x,1];vz=pos[Y,X,2]-pos[y,x,2]
                d2=vx*vx+vy*vy+vz*vz
                if d2<R*R and d2>1e-5:
                    vn=(vx*nor[y,x,0]+vy*nor[y,x,1]+vz*nor[y,x,2])/math.sqrt(d2)
                    if vn>.12: occ+=(vn-.12)*(1-d2/(R*R))
            ao[y,x]=max(.35,1.-occ*2.1/NS*1.4)
    out=np.ones((lh,lw),np.float32)
    for y in prange(lh):
        for x in range(lw):
            s=0.;n=0.
            for dy in range(-2,3):
                for dx in range(-2,3):
                    Y=min(max(y+dy,0),lh-1);X=min(max(x+dx,0),lw-1)
                    wgt=max(0.,1.-abs(dep[Y,X]-dep[y,x])*3.)+1e-4
                    s+=ao[Y,X]*wgt;n+=wgt
            out[y,x]=s/n
    return out

@njit(parallel=True,fastmath=True,cache=True)
def shade(tid,bc,F,V,N,C,A,q,cam,L,suncol,amb_sky,amb_gnd,rimcol,pl,blobs,sm,sx0,sx1,sbase,sscale,ao,step,bg,out,mask):
    h,w=tid.shape;lh,lw=ao.shape;SN=sm.shape[0]
    for y in prange(h):
        for x in range(w):
            i=tid[y,x]
            if i<0:
                for k in range(3): out[y,x,k]=bg[k]
                mask[y,x]=0.
                continue
            a=F[i,0];b=F[i,1];c=F[i,2]
            w1=bc[y,x,0];w2=bc[y,x,1];w0=1-w1-w2
            w0*=q[a];w1*=q[b];w2*=q[c];s=w0+w1+w2;w0/=s;w1/=s;w2/=s
            px=w0*V[a,0]+w1*V[b,0]+w2*V[c,0];py=w0*V[a,1]+w1*V[b,1]+w2*V[c,1];pz=w0*V[a,2]+w1*V[b,2]+w2*V[c,2]
            nx=w0*N[a,0]+w1*N[b,0]+w2*N[c,0];ny=w0*N[a,1]+w1*N[b,1]+w2*N[c,1];nz=w0*N[a,2]+w1*N[b,2]+w2*N[c,2]
            l=math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9;nx/=l;ny/=l;nz/=l
            r=w0*C[a,0]+w1*C[b,0]+w2*C[c,0];g=w0*C[a,1]+w1*C[b,1]+w2*C[c,1];bl=w0*C[a,2]+w1*C[b,2]+w2*C[c,2]
            emis=w0*A[a,0]+w1*A[b,0]+w2*A[c,0];spec=A[a,1];mat=int(A[a,2]+.5)
            # texturas procedurais
            if mat==1:
                u=px/.52;iu=math.floor(u);fr=u-iu
                v=(pz+(iu*0.737)%1.*3.)/2.3;iv=math.floor(v);fv=v-iv
                k=.86+.28*((math.sin(iu*12.99+iv*78.23)*437.58)%1.)
                k*=1+.05*math.sin(px*47+3*math.sin(pz*2.1+iu))
                if fr<.025 or fr>.975 or fv<.006: k*=.55
                r*=k;g*=k;bl*=k
            elif mat==2:
                u=(px/.46)%1.
                k=1.055 if u<.5 else .955
                du=((px/.46)%1.)-.25;dv=((py+(0. if (math.floor(px/.92)%2)==0 else .0))/.46)%1.-.5
                if du*du*1.0+dv*dv<.008: k*=1.22
                if py<1.12: k=.78 if ((px/.3)%1.)>.04 else .6
                r*=k;g*=k;bl*=k
            elif mat==3:
                cu=1. if ((px/.16)%1.)<.5 else 0.
                cv=1. if (((pz if abs(ny)>.5 else py)/.16)%1.)<.5 else 0.
                k=(cu+cv)*.5
                r=r*(1-k*.45);g=g*(1-k*.7);bl=bl*(1-k*.7)
            elif mat==5:
                k=1+.045*math.sin(py*38+px*3+2.5*math.sin(px*2.2+pz*5))
                r*=k;g*=k;bl*=k
            vx=cam[0]-px;vy=cam[1]-py;vz=cam[2]-pz
            l=math.sqrt(vx*vx+vy*vy+vz*vz);vx/=l;vy/=l;vz/=l
            ndl=nx*L[0]+ny*L[1]+nz*L[2]
            sh=1.
            if ndl>-.25:
                u=(px*sx0[0]+py*sx0[1]+pz*sx0[2]-sbase[0])*sscale
                v=(px*sx1[0]+py*sx1[1]+pz*sx1[2]-sbase[1])*sscale
                d=px*L[0]+py*L[1]+pz*L[2]+.045+.06*(1-max(ndl,0.))
                if u>8 and v>8 and u<SN-9 and v<SN-9:
                    acc=0.
                    iu=int(u);iv=int(v);fu=u-iu;fv=v-iv
                    for dy in range(-2,3):
                        for dx in range(-2,3):
                            X=iu+dx*3;Y=iv+dy*3
                            s00=1. if sm[Y,X]<=d else 0.
                            s10=1. if sm[Y,X+1]<=d else 0.
                            s01=1. if sm[Y+1,X]<=d else 0.
                            s11=1. if sm[Y+1,X+1]<=d else 0.
                            acc+=(s00*(1-fu)+s10*fu)*(1-fv)+(s01*(1-fu)+s11*fu)*fv
                    sh=acc/25.
            # oclusão ambiente
            au=min(max(x/step-.5,0.),lw-1.001);av=min(max(y/step-.5,0.),lh-1.001)
            iu=int(au);iv=int(av);fu=au-iu;fv=av-iv
            occ=(ao[iv,iu]*(1-fu)+ao[iv,iu+1]*fu)*(1-fv)+(ao[iv+1,iu]*(1-fu)+ao[iv+1,iu+1]*fu)*fv
            for j in range(blobs.shape[0]):
                if abs(py-blobs[j,1])<.03 and ny>.7:
                    dx=(px-blobs[j,0])/blobs[j,3];dz=(pz-blobs[j,2])/blobs[j,4]
                    dd=dx*dx+dz*dz
                    if dd<1: occ*=1-blobs[j,5]*(1-dd)*(1-dd*.3)
            hemi=ny*.5+.5
            wrap=max(0.,(ndl+.3)/1.3)
            if mat==2: wrap=max(0.,ndl)*.9+.12
            lr=amb_gnd[0]+(amb_sky[0]-amb_gnd[0])*hemi;lg=amb_gnd[1]+(amb_sky[1]-amb_gnd[1])*hemi;lb=amb_gnd[2]+(amb_sky[2]-amb_gnd[2])*hemi
            lr*=occ;lg*=occ;lb*=occ
            k=wrap*sh*(.55+.45*occ)
            lr+=suncol[0]*k;lg+=suncol[1]*k;lb+=suncol[2]*k
            spr=0.;spg=0.;spb=0.
            hx=L[0]+vx;hy=L[1]+vy;hz=L[2]+vz;l=math.sqrt(hx*hx+hy*hy+hz*hz)+1e-9
            sp=max(0.,(nx*hx+ny*hy+nz*hz)/l)**40*spec*sh
            spr+=suncol[0]*sp;spg+=suncol[1]*sp;spb+=suncol[2]*sp
            for j in range(pl.shape[0]):
                dx=pl[j,0]-px;dy=pl[j,1]-py;dz=pl[j,2]-pz
                d2=dx*dx+dy*dy+dz*dz;d=math.sqrt(d2)+1e-9
                nd=max(0.,((nx*dx+ny*dy+nz*dz)/d+.25)/1.25)
                att=nd/(1+d2/(pl[j,6]*pl[j,6]))*(.6+.4*occ)
                lr+=pl[j,3]*att;lg+=pl[j,4]*att;lb+=pl[j,5]*att
            ndv=max(0.,nx*vx+ny*vy+nz*vz)
            if mat!=1 and mat!=2:
                rim=(1-ndv)**3*(.35+.65*max(0.,ny+.3))*occ
                lr+=rimcol[0]*rim;lg+=rimcol[1]*rim;lb+=rimcol[2]*rim
            r=r*lr*(1-emis)+r*emis+spr
            g=g*lg*(1-emis)+g*emis+spg
            bl=bl*lb*(1-emis)+bl*emis+spb
            out[y,x,0]=r;out[y,x,1]=g;out[y,x,2]=bl
            mask[y,x]=emis if emis>.5 else 0.

@njit(parallel=True,fastmath=True,cache=True)
def tonemap(out,lut,dst):
    h,w,_=out.shape;n=lut.shape[0]
    for y in prange(h):
        for x in range(w):
            for k in range(3):
                v=int(max(0.,out[y,x,k])*2000.)
                dst[y,x,k]=lut[v if v<n else n-1]
def _lut():
    x=np.arange(5000)/2000.
    y=np.where(x<.72,x,.72+.28*(1-np.exp(-(x-.72)/.28)))
    return (np.clip(y,0,1)**(1/2.2)*255+.5).astype(np.uint8)
LUT=_lut()
_yy,_xx=np.mgrid[0:H//4,0:W//4]
_v=1-.34*np.clip(np.hypot((_xx-W/8)/(W/6.1),(_yy-H/8.6)/(H/6.6))-.55,0,1)**1.3
VIG=Image.fromarray((_v*255).astype(np.uint8)).resize((W,H),Image.BICUBIC)
VIG=Image.merge('RGB',(VIG,VIG,VIG))

SM=1536
class Cam:
    def __init__(s,target,dist,yaw=0,pitch=.12,focal=3200):
        s.t=np.array(target,float)
        s.pos=s.t+dist*np.array((math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)))
        s.f=norm(s.t-s.pos);s.r=norm(np.cross(s.f,(0,1,0)));s.u=np.cross(s.r,s.f);s.F=focal;s.dist=dist
    def project(s,p):
        v=np.asarray(p,float)-s.pos;z=v@s.f
        return W/2+s.F*(v@s.r)/z, H/2-s.F*(v@s.u)/z

def draw(cam,meshes,light,blobs=(),steam=(),t=0,dof=True):
    V,N,C,A,F,cast=join(meshes)
    cp=cam.pos.astype(np.float32);rv=cam.r.astype(np.float32);uv=cam.u.astype(np.float32);fv=cam.f.astype(np.float32)
    d=V-cp;z=d@fv;focal=cam.F*SS
    zc=np.maximum(z,.1)
    sx=(RW/2+focal*(d@rv)/zc).astype(np.float32);sy=(RH/2-focal*(d@uv)/zc).astype(np.float32);q=(1./zc).astype(np.float32)
    skip=(z[F]<.5).any(1)
    zb=np.full((RH,RW),0,np.float32);tid=np.full((RH,RW),-1,np.int32);bc=np.zeros((RH,RW,2),np.float32)
    raster(sx,sy,q,F,skip,RW,RH,zb,tid,bc)
    # mapa de sombra
    L=norm(light['dir']);a=norm(np.cross((0,1,0),L));b=np.cross(L,a)
    a=a.astype(np.float32);b=b.astype(np.float32);Lf=L.astype(np.float32)
    center=np.array((0,1.8,-1.0))
    span=8.5;scale=SM/span
    base=np.array((center@a-span/2,center@b-span/2),np.float32)
    lx=((V@a-base[0])*scale).astype(np.float32);ly=((V@b-base[1])*scale).astype(np.float32);ld=(V@Lf).astype(np.float32)
    sm=np.full((SM,SM),-1e9,np.float32);t2=np.zeros((SM,SM),np.int32);b2=np.zeros((SM,SM,2),np.float32)
    raster(lx,ly,ld,F,~cast,SM,SM,sm,t2,b2)
    step=6;lw,lh=RW//step,RH//step
    ao=ssao(tid,bc,F,V,N,q,cp,rv,uv,fv,focal,step,lw,lh)
    pl=np.array(light.get('points',[]) or [(0,0,0,0,0,0,1)],np.float32)
    bl=np.array(list(blobs) or [(0,-99,0,1,1,0)],np.float32)
    out=np.empty((RH,RW,3),np.float32);mask=np.empty((RH,RW),np.float32)
    shade(tid,bc,F,V,N,C,A,q,cp,Lf,np.float32(light['sun']),np.float32(light['sky']),np.float32(light['ground']),
          np.float32(light['rim']),pl,bl,sm,a,b,base,np.float32(scale),ao,step,lin(light.get('bg',(30,20,30))),out,mask)
    dst=np.empty((RH,RW,3),np.uint8);tonemap(out,LUT,dst)
    im=Image.fromarray(dst).resize((W,H),Image.BOX)
    if dof:  # fundo levemente desfocado
        depth=np.where(zb[3::6,3::6]>0,1./np.maximum(zb[3::6,3::6],1e-6),99.)
        k=np.clip((depth-cam.dist-1.1)/1.6,0,1)
        if k.max()>0:
            mk=Image.fromarray((k*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)).resize((W,H),Image.BILINEAR)
            small=im.resize((W//2,H//2),Image.BOX).filter(ImageFilter.GaussianBlur(1.7)).resize((W,H),Image.BILINEAR)
            im=Image.composite(small,im,mk)
    # brilho das fontes de luz
    em=Image.fromarray((mask[::6,::6]*255).astype(np.uint8))
    if em.getbbox():
        halo=ImageChops.multiply(im.resize(em.size,Image.BOX),Image.merge('RGB',(em,em,em)))
        halo=halo.filter(ImageFilter.GaussianBlur(9)).resize((W,H),Image.BILINEAR).point(lambda v:int(v*.30))
        im=ImageChops.screen(im,halo)
    if steam:
        lay=Image.new('L',(W//4,H//4));dr=ImageDraw.Draw(lay)
        for (px,py,pz,amt) in steam:
            for k in range(14):
                u=(t*.33+k/14)%1
                p=(px+.10*math.sin(u*7+t*1.3+px*3)*u+.03*math.sin(k*2.1),py+u*.75,pz)
                X,Y=cam.project(p);rad=cam.F/cam.dist*(.025+.075*u)/4
                al=int(135*amt*math.sin(math.pi*min(1,u*1.05))*(1-u*.55))
                dr.ellipse((X/4-rad,Y/4-rad*1.5,X/4+rad,Y/4+rad*1.5),fill=max(0,al))
        lay=lay.filter(ImageFilter.GaussianBlur(4.5)).resize((W,H),Image.BILINEAR)
        im=Image.composite(Image.new('RGB',(W,H),(255,244,232)),im,lay)
    return ImageChops.multiply(im,VIG).convert('RGBA')

# ------------------------------------------------------------------ cenários
def amb(c,k): return tuple(lin(c)*k)

@lru_cache(None)
def set0():
    ms=room((184,108,92),(150,98,70))
    ms+=window(.55,2.35,1.75,2.15,(150,116,160),(255,178,104),sun=True,curtain=(236,200,150))
    ms+=clock(-1.20,3.86)+shelf(-1.34,2.92,1.1)
    ms+=plant(1.2,2.27,WZ+.18,.9)
    ms+=shelf(-1.5,2.05,.9)
    return ms
@lru_cache(None)
def set1():
    ms=room((96,92,142),(118,84,84))
    ms+=window(-.80,2.45,1.45,1.95,(18,26,66),(72,92,150),moon=True,curtain=(130,96,130))
    ms+=picture(.92,3.38)+lamp(.12,4.42)
    ms+=plant(-1.42,2.37,WZ+.18,.8)
    return ms
D2=(.98,1.70,3.55)
@lru_cache(None)
def set2():
    ms=room((142,150,186),(140,100,92),door=D2)+doorframe(*D2)+outside(D2[0],(96,128,200),(250,164,110),(150,112,96))
    ms+=clock(-1.20,4.25)+picture(-1.45,3.10)
    ms+=rbox((D2[0],.025,-1.75),(1.5,.05,.85),(172,90,76),r=.02,mat=3)
    return ms
D3=(-.62,1.66,3.60)
@lru_cache(None)
def set3():
    ms=room((150,104,98),(128,88,66),door=D3)+doorframe(*D3)+outside(D3[0],(22,30,70),(86,98,150),(70,70,96))
    ms+=window(1.38,2.55,.95,1.55,(20,28,68),(84,100,156),moon=True,curtain=(190,126,104))
    ms+=shelf(1.42,1.95,.9)+rbox((D3[0],.025,-1.75),(1.5,.05,.85),(120,124,96),r=.02,mat=3)
    # arandela
    ms+=rbox((.52,3.55,WZ+.07),(.16,.34,.1),GOLD,r=.04,spec=.7,cast=False)
    ms.append(lathe([(3.62,.20,.20),(3.98,.13,.13)],(255,214,150),emis=.85,cast=False).tf(np.eye(3),(.52,0,WZ+.24)))
    return ms
D4=(.42,1.84,3.60)
@lru_cache(None)
def set4():
    ms=room((216,138,106),(156,104,72),door=D4)+doorframe(*D4)+outside(D4[0],(112,150,214),(255,184,104),(176,132,98))
    ms+=clock(-1.42,4.3)+shelf(-1.5,3.0,.95)+plant(-1.62,3.05,WZ+.22,.01)
    ms+=plant(-1.62,0,WZ+.5,1.9)
    ms+=rbox((D4[0],.025,-1.75),(1.5,.05,.85),(176,96,76),r=.02,mat=3)
    return ms

# ------------------------------------------------------------------ objetos de cena (adereços)
def bolo(x,y,z):
    ms=[lathe([(y,.34,.34),(y+.2,.34,.34),(y+.2,.001,.001)],(222,170,110),nu=40,spec=.1),
        lathe([(y+.2,.34,.34),(y+.26,.31,.31),(y+.26,.001,.001)],(255,236,226),nu=40,spec=.3),
        lathe([(y+.09,.345,.345),(y+.11,.345,.345)],(150,70,70),nu=40)]
    ms+=[lathe([(y-.02,.46,.46),(y,.44,.44),(y,.001,.001)],(244,226,200),nu=40,spec=.4)]
    ms+=[lathe([(y+.26,.012,.012),(y+.42,.012,.012)],(240,120,120),nu=8),ell((0,y+.46,0),(.022,.04,.022),(255,190,70))]
    return [m.tf(np.eye(3),(x,0,z)) for m in ms]
def panela(x,y,z):
    ms=[lathe([(y,.26,.26),(y+.30,.30,.30),(y+.34,.30,.30)],(176,176,186),spec=.8,nu=36),
        lathe([(y+.30,.28,.28),(y+.30,.001,.001)],(224,150,70),nu=36),
        lathe([(y+.34,.33,.33),(y+.36,.30,.30)],(120,120,130),nu=36)]
    ms+=torus((.33,y+.28,0),.07,.022,(90,90,100),axis='z')+torus((-.33,y+.28,0),.07,.022,(90,90,100),axis='z')
    return [m.tf(np.eye(3),(x,0,z)) for m in ms]
def pao(x,y,z):
    ms=[ell((0,y+.11,0),(.34,.13,.17),(196,128,68),spec=.2)]
    for i in(-1,0,1): ms+=rbox((i*.12,y+.2,0),(.03,.012,.14),(226,176,112),r=.005)
    return [m.tf(np.eye(3),(x,0,z)) for m in ms]
def flores(x,y,z):
    ms=[lathe([(y,.12,.12),(y+.16,.16,.16),(y+.30,.12,.12)],(120,150,170),spec=.6,nu=24)]
    cols=[(240,90,100),(250,210,90),(250,250,246),(240,130,170),(250,160,70)]
    import random as _r;r=_r.Random(5)
    for i in range(9):
        a=i*2.4;h=.34+.2*r.random();dx=.12*math.cos(a)*r.random()*1.6;dz=.12*math.sin(a)*r.random()*1.6
        ms+=tube([(0,y+.3,0),(dx*.5,y+.3+h*.5,dz*.5),(dx,y+.3+h,dz)],.008,(70,130,70),seg=5)+[ell((dx,y+.34+h,dz),(.07,.07,.05),cols[i%5],nu=12,nv=8)]
    return [m.tf(np.eye(3),(x,0,z)) for m in ms]
def caixa(x,y,z,yaw=0.):
    ms=rbox((0,y+.15,0),(.5,.3,.4),(196,70,86),r=.02)+rbox((0,y+.32,0),(.54,.06,.44),(170,50,70),r=.015)
    ms+=rbox((0,y+.15,0),(.07,.31,.41),(250,214,120),r=.01)+rbox((0,y+.19,0),(.51,.31,.07),(250,214,120),r=.01)
    ms+=torus((.06,y+.39,0),(.09,.05),.02,(250,214,120),axis='z')+torus((-.06,y+.39,0),(.09,.05),.02,(250,214,120),axis='z')
    return [m.tf(Ry(yaw),(x,0,z)) for m in ms]
def moldura(c,yaw=0.):
    ms=rbox((0,0,0),(.62,.78,.05),(176,120,60),r=.02)+rbox((0,0,.03),(.46,.62,.012),(246,236,216),r=.004)
    ms+=[ell((0,.1,.045),(.1,.11,.03),(236,176,140)),ell((0,.13,.06),(.12,.1,.03),(80,50,40)),ell((0,-.14,.045),(.17,.15,.03),(60,110,130))]
    return [m.tf(Ry(yaw),c) for m in ms]
def guardachuva(c,roll=0.):
    ms=[lathe([(-.55,.012,.012),(-.45,.05,.05),(.1,.1,.1),(.7,.012,.012)],(190,50,60),nu=24,folds=.04,nf=8)]
    ms+=tube([(0,-.55,0),(0,-.95,0),(.1,-1.05,0),(.2,-.95,0)],.022,(60,40,36),seg=8)
    return [m.tf(Rz(roll),c) for m in ms]
def telefone(c,yaw=0.):
    ms=rbox((0,0,0),(.2,.4,.05),(30,34,44),r=.03,spec=.6)+rbox((0,0,.028),(.17,.35,.006),(110,150,200),r=.006)
    return [m.tf(Ry(yaw),c) for m in ms]
def vestido(c):
    ms=[lathe([(.0,.46,.46),(.55,.30,.30),(.95,.13,.13)],(236,150,180),nu=36,spec=.2),lathe([(.95,.13,.13),(1.12,.17,.17)],(236,150,180),nu=24),
        ]+tube([(0,1.15,0),(0,1.3,0),(.07,1.36,0),(.12,1.31,0)],.012,(160,160,170),seg=6)
    for s in(-1,1): ms+=tube([(s*.1,1.12,0),(s*.07,1.28,0)],.02,(236,150,180),seg=6)
    return [m.tf(np.eye(3),c) for m in ms]

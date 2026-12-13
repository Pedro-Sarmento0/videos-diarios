"""Transforma a descrição de uma cena (texto curto) em quadros 2D ou 3D."""
import re,math
import numpy as np
from comum import W,H
OBJETOS=('bilhete','carta','foto','telefone','caixa','guardachuva','bolo','panela','pao','flores','mala','vestido')
CENARIOS=('cozinha_manha','cozinha_noite','porta_tarde','porta_noite','porta_manha')
def interpreta(c):
    """c = (cenario, personagens, props, legenda)
    personagens: 'mae:triste/feliz@-.6>.2!'  -> quem:humor[/humor depois]@x[>x final][!=chora]
    props: 'mesa2' (mesa com 2 xícaras), 'mesa0', 'papel', 'aberta' (porta aberta), pode combinar: 'mesa1 papel'"""
    cen,pers,props,leg=c;assert cen in CENARIOS,cen
    chars=[]
    for tok in pers.split():
        m=re.fullmatch(r'(mae|filha):(\w+)(?:/(\w+))?@(-?[\d.]+)(?:>(-?[\d.]+))?(!)?',tok);assert m,tok
        q,h,h2,x0,x1,ch=m.groups();x0=float(x0);chars.append(dict(quem=q,humor=h,humor2=h2,x0=x0,x1=float(x1) if x1 else x0,chora=bool(ch)))
    mesa=None;papel=False;aberta=False;objs=set()
    for pr in props.split():
        if pr.startswith('mesa'): mesa=int(pr[4:] or 0)
        elif pr=='papel': papel=True
        elif pr=='aberta': aberta=True
        else:
            assert pr in OBJETOS,pr;objs.add(pr)
    if mesa is None and objs&{'bolo','panela','pao','flores'}: mesa=0
    return dict(cenario=cen,chars=chars,mesa=mesa,papel=papel,aberta=aberta,legenda=leg,objs=objs)
def smooth(a,b,x): u=min(1,max(0,(x-a)/(b-a)));return u*u*(3-2*u)

# ------------------------------------------------------------------ 3D
_R=None
def r3():
    global _R
    if _R is None:
        import render3d as R;_R=R
    return _R
def _luz(R,n,p):
    a=R.amb
    if n=='cozinha_manha':
        return dict(dir=(-.55,.62,.56),sun=a((255,214,170),.92),sky=a((205,180,200),.74),ground=a((150,100,86),.52),rim=a((255,186,120),.62),
            points=[(1.3,3.2,-1.5,*a((255,160,90),.8),1.3),(0,3.0,3.0,*a((255,220,190),.16),4)])
    if n=='cozinha_noite':
        return dict(dir=(-.62,.60,.50),sun=a((150,180,255),.66),sky=a((130,138,205),.66),ground=a((106,80,106),.50),rim=a((150,186,255),.70),
            points=[(.12,4.0,-.2,*a((255,196,128),1.55),1.7),(-.2,2.4,2.6,*a((255,204,170),.22),2.5)])
    if n=='porta_tarde':
        return dict(dir=(-.45,.68,.58),sun=a((255,226,204),.86),sky=a((176,184,226),.72),ground=a((130,104,110),.5),rim=a((255,188,136),.75),
            points=[(R.D2[0],2.4,-2.9,*a((255,186,124),1.3),1.5)])
    if n=='porta_noite':
        return dict(dir=(.50,.60,.62),sun=a((255,206,170),.70),sky=a((160,148,196),.68),ground=a((120,84,80),.48),rim=a((140,170,255),.62),
            points=[(.52,3.75,-1.9,*a((255,190,112),1.7),1.1),(-1.2,2.6,2.2,*a((255,214,180),.20),2.5)])
    return dict(dir=(-.50,.64,.58),sun=a((255,222,170),.98),sky=a((224,194,200),.76),ground=a((172,118,88),.55),rim=a((255,204,120),.85),
        points=[(R.D4[0],2.8,-2.9,*a((255,206,130),1.4),1.8),(0,3.0,3.0,*a((255,224,190),.14),4)])
def cena3d(sp,k,p,t):
    R=r3();n=sp['cenario'];M=R.mix
    setf={'cozinha_manha':R.set0,'cozinha_noite':R.set1,'porta_tarde':R.set2,'porta_noite':R.set3,'porta_manha':R.set4}[n]
    tgt={'cozinha_manha':(.05,2.18,0),'cozinha_noite':(.0,2.12,0),'porta_tarde':(.0,2.14,0),'porta_noite':(.0,2.1,0),'porta_manha':(.0,2.1,0)}[n]
    dist={'cozinha_manha':10.9,'cozinha_noite':11.0,'porta_tarde':10.9,'porta_noite':10.6,'porta_manha':11.2}[n]
    dr=1 if k%2==0 else -1;e=smooth(0,1,p)
    if len(sp['chars'])==1 and sp['objs']&{'bilhete','carta','foto','caixa','telefone','guardachuva'}: dist=dist*.78
    cam=R.Cam(tgt,dist-1.3*e if dr>0 else dist-1.3*(1-e),yaw=(.16-.22*e) if dr>0 else (-.2+.2*e),pitch=.14,focal=3150)
    TOP=1.30;ms=list(setf());blobs=[];chars=sp['chars'];dois=len(chars)>1
    for i,c in enumerate(chars):
        mv=smooth(.05,.6,p);x=(c['x0']+(c['x1']-c['x0'])*mv)*1.1;anda=abs(c['x1']-c['x0'])>.01 and .05<p<.6
        outro=[o for j,o in enumerate(chars) if j!=i];lado=0
        if outro: lado=1 if (outro[0]['x0']+outro[0]['x1'])/2>(c['x0']+c['x1'])/2 else -1
        mood=c['humor2'] if (c['humor2'] and p>.5) else c['humor']
        yaw=.30*lado+(.2*(1 if c['x1']>c['x0'] else -1) if anda else 0)
        olhar=(.55*lado,-.15) if dois else (.35*math.sin(t*.4),-.25)
        zc=0 if n.startswith('porta') else -.3
        ch=P(R,c['quem'],x,zc,yaw,mood,t,head=(.15*lado*(0 if anda else 1),.04,0),tear=c['chora'] and p>.45,gaze=olhar,walk=t*8.5 if anda else None)
        ms+=ch.ms;blobs.append((x,0,zc,.9,.8,.62))
    steam=[]
    if sp['mesa'] is not None:
        coz=n.startswith('cozinha');zt={'cozinha_manha':.92,'cozinha_noite':.95}.get(n,1.3);topo=TOP if coz else .9
        ms+=R.table(0,zt,3.0 if coz else 1.6,1.05 if coz else .66,topo,cloth=(236,214,190))
        top=topo+.016;nn=sp['mesa'];xs=[0] if nn==1 else [-.5,.5] if nn==2 else []
        for j,x in enumerate(xs):
            ms+=R.cup(x,top,zt+.08,1 if j else -1,band=(52,128,140) if j else (190,92,76));steam.append((x,top+.3,zt+.08,.6))
        blobs.append((0,0,zt,.9,.65,.35))
        if sp['papel']: ms+=R.rbox((0,top+.03,zt+.1),(.55,.03,.4),(242,232,212),r=.01)
    ob=sp['objs'];zt2=zt if sp['mesa'] is not None else 0;tp=(topo+.016) if sp['mesa'] is not None else 0
    if sp['mesa'] is not None:
        if 'bolo' in ob: ms+=R.bolo(0,tp,zt)
        if 'panela' in ob: ms+=R.panela(0,tp,zt+.05)
        if 'pao' in ob: ms+=R.pao(0,tp,zt+.05)
        if 'flores' in ob: ms+=R.flores(.9,tp,zt)
        if 'bolo' in ob or 'panela' in ob or 'pao' in ob: steam.append((0,tp+.5,zt,.8))
    if 'mala' in ob: ms+=R.suitcase((1.25,.39,.5),.5)
    if 'vestido' in ob: ms+=R.vestido((1.5,1.35,-.5))
    if chars:
        hx=chars[0]['x0']*1.1
        if 'bilhete' in ob or 'carta' in ob: ms+=R.note((hx,1.8,.62),.05,1.4)
        if 'foto' in ob: ms+=R.moldura((hx,1.62,.6),0.)
        if 'caixa' in ob: ms+=R.caixa(hx,1.38,.55)
        if 'telefone' in ob: ms+=R.telefone((hx+.55,2.4,.4),-.3)
        if 'guardachuva' in ob: ms+=R.guardachuva((hx+.95,2.1,.45),-.08)
    door={'porta_tarde':R.D2,'porta_noite':R.D3,'porta_manha':R.D4}.get(n)
    if door:
        ang=(-1.75 if n=='porta_tarde' else 2.05)*(1 if sp['aberta'] else 0)
        ms+=R.doorleaf(*door,float(ang))
    return R.draw(cam,ms,_luz(R,n,p),blobs=blobs,steam=steam,t=t,dof=True)
def P(R,quem,x,z,yaw,mood,t,**kw): return R.P(quem,float(x),float(z),float(yaw),mood,t,**kw)

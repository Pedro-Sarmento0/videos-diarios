"""Estilo 2D: personagens desenhados com rosto, cenários em camadas."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from comum import W,H
INK=(18,14,24,255);INKL=(40,24,30,255);SKIN=(232,176,140,255)
def grad(a,b):
    t=np.linspace(0,1,H)[:,None,None]
    return Image.fromarray(np.repeat((np.array(a)*(1-t)+np.array(b)*t),W,1).astype(np.uint8)).convert('RGBA')
def glow(im,x,y,r,col,a=150):
    l=Image.new('RGBA',(W,H));d=ImageDraw.Draw(l);d.ellipse((x-r,y-r,x+r,y+r),fill=col+(a,))
    im.alpha_composite(l.filter(ImageFilter.GaussianBlur(r*.55)))
def janela(im,x,y,w,h,sky):
    d=ImageDraw.Draw(im);d.rectangle((x-22,y-22,x+w+22,y+h+22),fill=INK);d.rectangle((x,y,x+w,y+h),fill=sky)
    d.line((x+w//2,y,x+w//2,y+h),fill=INK,width=18);d.line((x,y+h//2,x+w,y+h//2),fill=INK,width=18)
def sala(a,b,sky,gl,piso=(35,24,30,255)):
    im=grad(a,b);janela(im,300,430,480,520,sky);glow(im,540,700,gl[0],gl[1],gl[2])
    ImageDraw.Draw(im).rectangle((0,1500,W,H),fill=piso);return im
def mesa(d,y,xicaras):
    d.rectangle((190,y,890,y+34),fill=INK)
    for x in(240,810): d.rectangle((x,y,x+30,y+330),fill=INK)
    n=len(xicaras)
    for x in xicaras:
        d.rounded_rectangle((x-42,y-80,x+42,y),14,fill=(225,205,180,255));d.arc((x+22,y-66,x+72,y-18),270,90,fill=(225,205,180,255),width=12)
def papel(d,y):
    d.rounded_rectangle((420,y-110,660,y),10,fill=(240,230,210,255))
    for i in range(3): d.line((450,y-85+i*28,630,y-85+i*28),fill=(120,100,100,255),width=6)
@lru_cache(None)
def fundo(c):
    if c=='cozinha_manha': return sala((58,40,66),(150,92,80),(244,170,110,255),(230,(255,200,130),150))
    if c=='cozinha_noite':
        im=sala((24,28,58),(70,66,100),(36,48,96,255),(70,(220,230,255),210));return im
    if c=='porta_tarde':
        im=grad((120,140,180),(238,170,130));glow(im,820,520,200,(255,220,160));d=ImageDraw.Draw(im)
        d.rectangle((0,1480,W,H),fill=(48,36,44,255));d.rectangle((90,620,470,1480),fill=(70,48,58,255));d.polygon([(50,630),(280,420),(510,630)],fill=INK)
        d.rectangle((200,1030,360,1480),fill=(255,205,130,255));return im
    if c=='porta_noite':
        im=sala((46,32,40),(120,76,66),(30,34,70,255),(300,(255,190,110),110));return im
    return sala((88,60,80),(232,150,100),(255,196,128,255),(280,(255,215,150),150))   # porta_manha
@lru_cache(maxsize=300)
def boneco(who,mood,blink,tear):
    im=Image.new('RGBA',(720,1200));d=ImageDraw.Draw(im)
    def P(*p): return [v*2 for v in p]
    def el(b,f,o=INKL,w=3): d.ellipse(P(*b),fill=f,outline=o,width=w*2 if o else 0)
    def ln(p,f,w): d.line(P(*p),fill=f,width=w*2,joint='curve')
    def pg(p,f): d.polygon(P(*p),fill=f,outline=INKL,width=5)
    mae=who=='mae'
    mood={'alivio':'feliz'}.get(mood,mood)
    hair=(190,186,196,255) if mae else (66,36,30,255);dress=(122,74,128,255) if mae else (44,112,128,255)
    if mae: el((215,45,285,115),hair)
    else: d.rounded_rectangle(P(84,80,276,330),150,fill=hair,outline=INKL,width=5)
    for x in(145,193): d.rounded_rectangle(P(x,470,x+24,580),20,fill=SKIN,outline=INKL,width=5)
    el((130,560,178,596),INKL);el((184,560,232,596),INKL)
    pg((140,260,220,260,278,490,82,490),dress)
    for s,x in((-1,140),(1,220)):
        ln((x,285,x+s*55,370,x+s*38,420),dress,30);el((x+s*38-17,408,x+s*38+17,442),SKIN)
    if mae: pg((155,300,205,300,232,470,128,470),(236,224,206,255))
    else:
        for y in(310,345,380): el((174,y,186,y+12),(236,224,206,255),None)
    d.rectangle(P(163,230,197,275),fill=SKIN);el((100,70,260,260),SKIN)
    d.pieslice(P(97,60,263,230),180,360,fill=hair)
    if mae: pg((100,145,112,105,180,92,248,105,260,145,215,112,180,125,140,112),hair)
    else: pg((98,150,115,85,200,70,255,100,262,150,225,125,180,108,130,135),hair)
    for x in(148,212):
        if blink: ln((x-14,170,x,176,x+14,170),INKL,5)
        else:
            el((x-15,154,x+15,188),(255,255,255,255),INKL,2);el((x-8,162,x+8,182),(70,44,34,255),None);el((x-3,164,x+3,170),(255,255,255,255),None)
        s=1 if x<180 else -1
        by={'triste':(140,132),'feliz':(134,134),'surpresa':(128,128),'brava':(132,146),'neutro':(134,134)}[mood]
        ln((x-s*17,by[0],x+s*17,by[1]),(100,80,80,255) if mae else INKL,6)
        if mae: ln((x-s*22,190,x-s*30,198),(180,120,100,255),2)
    ln((180,182,175,206,184,208),(176,112,90,255),4)
    for x in(122,214): el((x,198,x+26,214),(228,130,120,140),None)
    if mood=='triste': d.arc(P(158,224,202,258),200,340,fill=INKL,width=10)
    elif mood=='feliz': d.chord(P(154,200,206,240),0,180,fill=(130,50,60,255),outline=INKL,width=4)
    elif mood=='surpresa': el((169,218,191,244),(130,50,60,255))
    elif mood=='neutro': ln((164,232,196,232),INKL,5)
    else: el((160,216,200,240),(130,50,60,255))
    if mae:
        for x in(148,212): el((x-23,148,x+23,196),None,(90,70,70,255),3)
        ln((171,170,189,170),(90,70,70,255),3)
    if tear:
        for x in(134,224): el((x,190,x+13,212),(150,205,255,230),None)
    return im.resize((360,600),Image.LANCZOS)
def poe(im,who,mood,x,y,s,t,tear=False,flip=False):
    off=0 if who=='mae' else 1.7
    b=boneco(who,mood,(t+off)%3.3<.13,tear);br=1+.008*math.sin(t*2.4+off)
    b=b.resize((int(360*s),int(600*s*br)),Image.LANCZOS)
    if flip: b=b.transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(b,(int(x-180*s),int(y-590*s*br)))
def cena2d(sp,k,p,t):
    """sp = dict da cena (veja cenas.interpreta)"""
    im=fundo(sp['cenario']).copy();d=ImageDraw.Draw(im)
    chars=sp['chars'];esc=1.5 if len(chars)==1 else 1.3
    mx=sp['mesa']
    if mx is not None:
        base=1230 if sp['cenario']!='porta_tarde' else 1230
        n=mx;xs=[540] if n==1 else [450,630] if n==2 else []
        if sp['cenario']!='porta_tarde': mesa(d,base,xs)
        if sp['papel']: papel(d,base-4)
    for c in chars:
        a=c['x0']+(c['x1']-c['x0'])*min(1,p*1.8)
        mood=c['humor2'] if (c['humor2'] and p>.5) else c['humor']
        poe(im,c['quem'],mood,540+a*300,1520,esc,t,tear=c['chora'] and p>.45)
    z=1.02+.09*(p if k%2==0 else 1-p);cw,ch=W/z,H/z;x=(W-cw)/2;y=(H-ch)*.6
    return im.resize((W,H),Image.BILINEAR,box=(x,y,x+cw,y+ch))
fim2d=grad((30,22,40),(90,55,70))

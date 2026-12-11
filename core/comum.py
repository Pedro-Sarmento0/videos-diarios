"""Texto, partículas e gravação do vídeo (compartilhado entre o 2D e o 3D)."""
import math,random,subprocess,textwrap
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,24
F='/usr/share/fonts/truetype/dejavu/'
font=ImageFont.truetype(F+'DejaVuSerif-Bold.ttf',58);title=ImageFont.truetype(F+'DejaVuSerif-Bold.ttf',84);small=ImageFont.truetype(F+'DejaVuSerif.ttf',42)
random.seed(3)
dust=[(random.randrange(W),random.randrange(H),random.uniform(15,45),random.uniform(0,6),random.randint(2,4)) for _ in range(45)]
def text(d,s,f,y,a):
    d.multiline_text((W/2,y),s,font=f,fill=(255,248,236,a),anchor='ma',align='center',spacing=18,stroke_width=4,stroke_fill=(0,0,0,int(a*.8)))
def quebra(s,larg=27): return "\n".join(textwrap.wrap(s.replace("\n"," "),larg))
def render(saida,scene,end,historia,durs,audio):
    """scene(k,p,t)->RGBA ; durs = segundos de cada cena ; audio = arquivo de áudio já mixado"""
    out=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',audio,
        '-c:v','libx264','-crf','23','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',saida],stdin=subprocess.PIPE)
    g=0;n=len(historia['cenas'])
    for k,dur in enumerate(durs):
        frames=int(round(dur*FPS))
        cap=quebra(historia['cenas'][k][3]) if k<n else ""
        for i in range(frames):
            tt=g/FPS
            fr=scene(k,i/frames,tt) if k<n else end.copy()
            l=Image.new('RGBA',(W,H));d=ImageDraw.Draw(l)
            for px,py,v,ph,r in dust:
                yy=(py-v*tt)%H;xx=px+25*math.sin(tt+ph);d.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(255,230,190,80))
            al=int(255*max(0,min(1,i/FPS*1.5,(frames-i)/FPS*2)))
            if k<n:
                nl=cap.count("\n")+1;top=1850-(nl*76+64)
                d.rounded_rectangle((40,top,1040,1850),30,fill=(0,0,0,int(al*.5)));text(d,cap,font,top+28,al)
                if k==0: text(d,quebra(historia['titulo'],18),title,170,al)
            else:
                text(d,quebra(historia['final'],20),title,760,al);text(d,"História fictícia",small,1100,al)
            fr.alpha_composite(l)
            fade=max(0,min(1,i/12,(frames-i)/12))
            if fade<1: fr=Image.blend(Image.new('RGBA',(W,H),(0,0,0,255)),fr,fade)
            out.stdin.write(fr.convert('RGB').tobytes());g+=1
    out.stdin.close();assert out.wait()==0

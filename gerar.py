"""Gera o vídeo do dia.   python gerar.py [--historia N] [--estilo 2d|3d] [--saida video.mp4]
Sem argumentos: história e estilo vêm da data (começa em INICIO, alterna 2D e 3D, volta ao 1 depois da 30)."""
import sys,os,json,argparse,datetime,tempfile
sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),p) for p in('core','historias')]
from historias import HISTORIAS
import cenas,audio,comum
INICIO=datetime.date(2026,12,12)
def hoje_br(): return (datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).date()
def escolhe(args):
    d=(hoje_br()-INICIO).days
    n=args.historia or (d%len(HISTORIAS))+1
    estilo=args.estilo or ('2d' if d%2==0 else '3d')
    return n,estilo
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--historia',type=int);ap.add_argument('--estilo',choices=['2d','3d']);ap.add_argument('--saida',default='video.mp4')
    ap.add_argument('--sem-voz',action='store_true');ap.add_argument('--so-prever',action='store_true')
    a=ap.parse_args();n,estilo=escolhe(a);H=HISTORIAS[n-1];print(f'História {n}: {H["titulo"]} ({estilo})')
    sps=[cenas.interpreta(c) for c in H['cenas']]
    tmp=tempfile.mkdtemp()
    narr=[(None,0.)]*len(sps) if a.sem_voz else audio.narrar([c[3] for c in H['cenas']],tmp)
    com_voz=any(x for x,_ in narr)
    durs=[max(7.0,d+1.3) if x else 8.0 for x,d in narr]+[4.0]
    inicios=[];s=0.
    for d in durs[:-1]: inicios.append(s);s+=d
    total=sum(durs)
    if estilo=='2d':
        import render2d;cena=lambda k,p,t:render2d.cena2d(sps[k],k,p,t);fim=render2d.fim2d
    else:
        cena=lambda k,p,t:cenas.cena3d(sps[k],k,p,t);import render2d;fim=render2d.fim2d
    if a.so_prever:
        from PIL import Image
        im=Image.new('RGB',(360*5,640))
        for k in range(5): im.paste(cena(k,.6,3+k).convert('RGB').resize((360,640)),(360*k,0))
        im.save(a.saida);return
    mus=os.path.join(tmp,'m.wav');audio.musica(total,n,mus)
    mix=os.path.join(tmp,'mix.m4a');audio.mixar(total,inicios,narr,mus,mix)
    comum.render(a.saida,cena,fim,H,durs,mix)
    meta=dict(historia=n,estilo=estilo,titulo=H['titulo'],com_voz=com_voz,duracao=round(total),
      legenda=f"{H['titulo']} — {H['final']}\n\nHistória fictícia.\n#drama #saudade #historiasdevida #emocao #fy",
      cenas=[c[3] for c in H['cenas']])
    json.dump(meta,open(os.path.splitext(a.saida)[0]+'.json','w'),ensure_ascii=False,indent=1);print(meta)
main()

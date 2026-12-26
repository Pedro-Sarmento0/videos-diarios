"""Narração (Edge TTS, gratuito), música de fundo gerada e mixagem final."""
import asyncio,os,subprocess,wave,json
import numpy as np
VOZ=('pt-BR-ThalitaMultilingualNeural','+0%','+0Hz')   # voz escolhida em 24/12/2026
def _dur(arq):
    o=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',arq],capture_output=True,text=True)
    return float(o.stdout.strip())
def narrar(textos,pasta,voz=VOZ):
    """devolve lista de (arquivo|None, duração). Se o serviço de voz falhar, devolve None (vídeo sai só com música)."""
    try:
        import edge_tts
    except Exception as e:
        print('edge-tts indisponível:',e);return [(None,0.)]*len(textos)
    async def um(i,t):
        arq=os.path.join(pasta,f'n{i}.mp3')
        for tent in range(3):
            try:
                await edge_tts.Communicate(t,voz[0],rate=voz[1],pitch=voz[2]).save(arq)
                if os.path.getsize(arq)>1000: return arq
            except Exception as e:
                print('tentativa',tent,'falhou:',e);await asyncio.sleep(2)
        return None
    async def todos(): return [await um(i,t) for i,t in enumerate(textos)]
    arqs=asyncio.run(todos())
    if any(a is None for a in arqs):
        print('voz falhou; seguindo sem narração');return [(None,0.)]*len(textos)
    return [(a,_dur(a)) for a in arqs]
def musica(total,semente,saida):
    sr=44100;n=int(sr*total);a=np.zeros(n)
    acordes=[(220,261.6,329.6),(174.6,220,261.6),(261.6,329.6,392),(196,246.9,293.7)]
    if semente%2: acordes=[(196,246.9,293.7),(220,261.6,329.6),(174.6,220,261.6),(164.8,196,246.9)]
    t=0.;i=0;nn=np.arange(sr*3)/sr
    while t<total-3:
        c=acordes[(i//6)%4];f=[c[0],c[1],c[2],c[0]*2,c[2],c[1]][i%6]
        tom=(np.sin(2*np.pi*f*nn)+.3*np.sin(4*np.pi*f*nn)+.1*np.sin(6*np.pi*f*nn))*np.exp(-1.7*nn)*np.minimum(1,nn*90)
        p=int(t*sr);e=min(n,p+len(tom));a[p:e]+=tom[:e-p];t+=.55;i+=1
    a*=.5/np.abs(a).max();a[-sr*2:]*=np.linspace(1,0,sr*2)
    with wave.open(saida,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32767).astype(np.int16).tobytes())
FORA=('porta','rua','parque','quintal','praca','ponto')
def ambiente(total,trechos,saida):
    """sons de cada lugar, sintetizados. trechos = [(início, duração, local, clima, luz)]"""
    sr=44100;a=np.zeros(int(sr*total)+sr);rng=np.random.default_rng(7)
    def suaviza(x,k): return np.convolve(x,np.ones(k)/k,'same')
    for ini,dur,local,clima,luz in trechos:
        n=int(sr*dur);t=np.arange(n)/sr;s=np.zeros(n)
        def toque(quando,som,ganho):
            p=int(quando*sr);e=min(n,p+len(som))
            if p<n: s[p:e]+=ganho*som[:e-p]
        def bipe(f0,f1,d,decai=0.):
            m=int(sr*d);u=np.arange(m)/sr;f=np.linspace(f0,f1,m)
            return np.sin(2*np.pi*np.cumsum(f)/sr)*np.sin(np.pi*np.arange(m)/m)*np.exp(-decai*u)
        fora=local in FORA
        if clima=='chuva':
            r=rng.standard_normal(n);s+=(r-suaviza(r,6))*(.10 if fora else .045)+suaviza(rng.standard_normal(n),60)*(.25 if fora else .1)
        if clima=='vento' and fora: s+=suaviza(rng.standard_normal(n),220)*(1.1+.8*np.sin(2*np.pi*.35*t))
        if local in('rua','ponto'):
            s+=suaviza(rng.standard_normal(n),300)*(.9+.6*np.sin(2*np.pi*.22*t+1))
        if local=='praca': r=rng.standard_normal(n);s+=(r-suaviza(r,3))*.018
        if fora and clima!='chuva':
            if luz=='noite':
                for q in np.arange(.2,dur,.75):
                    for j in range(4): toque(q+j*.05,bipe(4300,4300,.03),.035)
            else:
                for q in np.arange(.5,dur,1.7):
                    for j in range(int(rng.integers(2,5))): toque(q+j*.13,bipe(2600,4100,.09),.06)
        if local in('cozinha','sala','quarto','escola'):
            for q in np.arange(.5,dur,1.0): toque(q,bipe(1900,1700,.025,90),.12)
        if local=='hospital':
            for q in np.arange(.4,dur,1.1): toque(q,bipe(960,960,.12),.07)
        if local=='igreja': toque(.3,bipe(523,523,2.8,1.4)+.5*bipe(1244,1244,2.8,2.2),.09)
        f=min(n//2,int(sr*.25));s[:f]*=np.linspace(0,1,f);s[-f:]*=np.linspace(1,0,f)
        p=int(sr*ini);a[p:p+n]+=s
    a=np.clip(a[:int(sr*total)],-1,1)
    with wave.open(saida,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32767).astype(np.int16).tobytes())
def mixar(total,inicios,narr,mus,saida,amb=None):
    """inicios[i] = segundo em que a fala i começa ; narr = [(arq,dur)] ; mus = wav da música"""
    ent=['-i',mus];filt=[];rotulos=[]
    falas=[(ini,a) for ini,(a,d) in zip(inicios,narr) if a]
    for j,(ini,a) in enumerate(falas):
        ent+=['-i',a];ms=int((ini+.35)*1000)
        filt.append(f'[{j+1}:a]aresample=44100,adelay={ms}|{ms},volume=1.6[v{j}]');rotulos.append(f'[v{j}]')
    if falas:
        filt.append(''.join(rotulos)+f'amix=inputs={len(falas)}:normalize=0:duration=longest[voz]')
        filt.append('[0:a]volume=.30[m]')
        base=['[m]','[voz]'];alvo=-16
    else:
        filt.append('[0:a]volume=1[m]');base=['[m]'];alvo=-18
    if amb:
        ent+=['-i',amb];filt.append(f'[{len(falas)+1}:a]volume=.55[amb]');base.append('[amb]')
    filt.append(''.join(base)+f'amix=inputs={len(base)}:normalize=0:duration=first[mx]');filt.append(f'[mx]loudnorm=I={alvo}:TP=-1.5[saida]')
    subprocess.run(['ffmpeg','-y','-loglevel','error',*ent,'-filter_complex',';'.join(filt),'-map','[saida]','-t',f'{total:.2f}','-ac','2',saida],check=True)

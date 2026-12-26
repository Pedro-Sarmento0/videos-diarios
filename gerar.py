"""Gera o vídeo do dia.  python gerar.py [--historia N] [--sem-voz] [--saida video.mp4]
--historia N força uma das 30 histórias prontas (não usa os agentes)."""
import os,sys,json,argparse,datetime,tempfile,subprocess
RAIZ=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[RAIZ,os.path.join(RAIZ,'core'),os.path.join(RAIZ,'historias')]
import audio,agentes,reserva
FPS=24;MOTOR=os.path.join(RAIZ,'motor');HIST=os.path.join(RAIZ,'historico.json')
def remotion(cmd,*args):
    extra=[f"--browser-executable={os.environ['CHROME']}",'--chrome-mode=chrome-for-testing'] if os.environ.get('CHROME') else []
    subprocess.run(['npx','remotion',cmd,'src/index.tsx','Video',*args,'--gl=swangle','--log=error',*extra],cwd=MOTOR,check=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--historia',type=int);ap.add_argument('--sem-voz',action='store_true');ap.add_argument('--saida',default='video.mp4')
    a=ap.parse_args();saida=os.path.abspath(a.saida)
    dia=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).date().toordinal()
    try: historico=json.load(open(HIST))
    except (OSError,ValueError): historico={}
    origem='agentes';rel=[]
    if not a.historia and os.environ.get('GEMINI_API_KEY'):
        try: titulo,final,elenco,cenas,rel=agentes.criar(historico,dia)
        except Exception as e: rel=[f'Os agentes falharam: {e}'];origem='reserva'
    else:
        origem='reserva'
        if not a.historia: rel=['Sem GEMINI_API_KEY: os 7 agentes não rodaram.']
    if origem=='reserva': titulo,final,elenco,cenas=reserva.historia(a.historia or dia%30+1)
    print(titulo,origem,rel)
    tmp=tempfile.mkdtemp();textos=[c['texto'] for c in cenas]+[final]
    narr=[(None,0.)]*len(textos) if a.sem_voz else audio.narrar(textos,tmp)
    durs=[max(3.5,d+.8) if x else 6.0 for x,d in narr]
    ultima=dict(cenas[-1],camera='alto',objetos=[])
    todas=cenas+[ultima]
    for c,d in zip(todas,durs): c['frames']=int(round(d*FPS))
    props=os.path.join(tmp,'props.json')
    json.dump(dict(elenco=elenco,cenas=[{k:v for k,v in c.items() if k!='texto'} for c in todas]),open(props,'w'))
    mudo=os.path.join(tmp,'mudo.mp4')
    remotion('render',mudo,f'--props={props}','--concurrency=2','--crf=20')
    total=sum(c['frames'] for c in todas)/FPS
    inicios=[sum(c['frames'] for c in todas[:i])/FPS for i in range(len(todas))]
    mus=os.path.join(tmp,'m.wav');audio.musica(total,dia%2,mus)
    amb=os.path.join(tmp,'a.wav');audio.ambiente(total,[(i,c['frames']/FPS,c['local'],c.get('clima','limpo'),c['luz']) for i,c in zip(inicios,todas)],amb)
    mix=os.path.join(tmp,'mix.m4a');audio.mixar(total,inicios,narr,mus,mix,amb)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',mudo,'-i',mix,'-map','0:v:0','-map','1:a:0','-vf','scale=1080:1920:flags=lanczos',
        '-c:v','libx264','-crf','22','-pix_fmt','yuv420p','-c:a','copy','-shortest','-movflags','+faststart',saida],check=True)
    # folha com um quadro do meio de cada cena, para o verificador final
    meios=[int((inicios[i]+todas[i]['frames']/FPS*.75)*FPS) for i in range(len(cenas))]
    folha=os.path.splitext(saida)[0]+'-folha.jpg'
    sel='+'.join(f'eq(n\\,{m})' for m in meios)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',saida,'-vf',f"select='{sel}',scale=270:480,tile=4x{(len(meios)+3)//4}",'-frames:v','1',folha],check=True)
    aprovado,motivos,obs=None,[],[]
    if origem=='agentes':
        try: aprovado,motivos,obs=agentes.verificar(folha,titulo,cenas)
        except Exception as e: aprovado,motivos=False,[f'o verificador não conseguiu conferir: {e}']
        rel.append('Agente 7 (verificador): '+('APROVADO' if aprovado else 'REPROVADO: '+'; '.join(motivos)))
        if obs: rel.append('Observações (não reprovam): '+'; '.join(obs))
    com_voz=any(x for x,_ in narr)
    meta=dict(titulo=titulo,origem=origem,aprovado=aprovado,com_voz=com_voz,duracao=round(total),relatorio=rel,
        legenda=f"{titulo} — {final}\n\nHistória fictícia.\n#drama #saudade #historiasdevida #emocao #fy",cenas=[c['texto'] for c in cenas])
    json.dump(meta,open(os.path.splitext(saida)[0]+'.json','w'),ensure_ascii=False,indent=1);print(meta)
    historico.setdefault('titulos',[]).append(titulo);historico.setdefault('visuais',[]).extend(f"{p['jacket']}/{p['hair']}" for p in elenco.values())
    json.dump({k:v[-60:] for k,v in historico.items()},open(HIST,'w'),ensure_ascii=False)
main()

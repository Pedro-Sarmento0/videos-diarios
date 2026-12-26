"""Os 7 agentes, usando o plano gratuito do Gemini (variável GEMINI_API_KEY).
1 roteirista · 2 personagens · 3 revisor · 4 estilo · 5 supervisor · 6 juiz · 7 verificador final."""
import os,re,json,time,base64,urllib.request,urllib.error
API='https://generativelanguage.googleapis.com/v1beta/'
LOCAIS=('cozinha','sala','quarto','porta','rua','parque','quintal','praca','ponto','hospital','escola','igreja'); CLIMAS=('limpo','chuva','vento'); ESTAMPAS=('lisa','listras','flores','xadrez'); LUZ=('dia','tarde','noite'); CAM=('geral','medio','close','alto')
EXPR=('neutral','sad','smile','smile_closed','nervous','relief','shock','pained','stern','laugh','grin')
OBJ=('xicara','carta','bolo','flores','telefone','foto','caixa','mala','bicicleta')
_modelo=None;_ultima=0.;_nomes=[]
def _http(url,corpo=None):
    req=urllib.request.Request(url,data=json.dumps(corpo).encode() if corpo else None,
        headers={'Content-Type':'application/json','x-goog-api-key':os.environ['GEMINI_API_KEY']})
    with urllib.request.urlopen(req,timeout=180) as r: return json.load(r)
def modelo():
    global _modelo
    if _modelo: return _modelo
    if os.environ.get('GEMINI_MODEL'): _modelo=os.environ['GEMINI_MODEL'];return _modelo
    nomes=_nomes[:]=[m['name'].split('/')[-1] for m in _http(API+'models?pageSize=200')['models'] if 'generateContent' in m.get('supportedGenerationMethods',[])]
    flash=[n for n in nomes if re.fullmatch(r'gemini-[\d.]+-flash',n)] or [n for n in nomes if 'flash' in n]
    _modelo=max(flash,key=lambda n:float((re.findall(r'\d+(?:\.\d+)?',n) or ['0'])[0]));print('modelo:',_modelo);return _modelo
def troca_modelo():
    """se o modelo principal estiver lento ou sobrecarregado, passa para um 'flash-lite'"""
    global _modelo
    lite=[n for n in _nomes if re.fullmatch(r'gemini-[\d.]+-flash-lite',n)]
    if lite:
        _modelo=max(lite,key=lambda n:float(re.findall(r'\d+(?:\.\d+)?',n)[0]));print('trocando para o modelo',_modelo,flush=True)
def pergunta(papel,pedido,imagem=None,busca=False):
    """faz uma pergunta a um agente e devolve o JSON da resposta. Respeita o limite do plano grátis."""
    global _ultima
    partes=[{'text':pedido+'\n\nResponda SOMENTE com um objeto JSON válido.'}]
    if imagem: partes.append({'inline_data':{'mime_type':'image/jpeg','data':base64.b64encode(open(imagem,'rb').read()).decode()}})
    corpo={'system_instruction':{'parts':[{'text':papel}]},'contents':[{'role':'user','parts':partes}]}
    if busca: corpo['tools']=[{'google_search':{}}]
    else: corpo['generationConfig']={'responseMimeType':'application/json'}
    for tent in range(6):
        time.sleep(max(0,13-(time.time()-_ultima)));_ultima=time.time()
        try:
            r=_http(API+f'models/{modelo()}:generateContent',corpo)
            txt=''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'])
            return json.loads(txt[txt.index('{'):txt.rindex('}')+1])
        except urllib.error.HTTPError as e:
            print('API',e.code)
            if busca: corpo.pop('tools',None);corpo['generationConfig']={'responseMimeType':'application/json'};busca=False
            elif e.code in(429,500,503):
                if tent>=1: troca_modelo()
                time.sleep(30*(tent+1))
            else: raise
        except (TimeoutError,ConnectionError,urllib.error.URLError) as e:
            print('sem resposta:',e,flush=True);troca_modelo()
            if busca: corpo.pop('tools',None);corpo['generationConfig']={'responseMimeType':'application/json'};busca=False
        except (ValueError,KeyError,IndexError) as e: print('resposta inválida:',e)
    raise RuntimeError('o agente não respondeu')

BASE='Você trabalha numa equipe que faz um vídeo vertical curto e fictício de drama, saudade e recomeço, em português do Brasil, com personagens de desenho em cenário 3D. '
PAPEIS={
 1:BASE+'Você é o ROTEIRISTA. Escreve ganchos fortes, conflito claro, uma virada e um final que emociona. Narração simples de ouvir.',
 2:BASE+'Você é o criador de PERSONAGENS. Cada vídeo tem um elenco novo, visualmente diferente dos anteriores.',
 3:BASE+'Você é o REVISOR DE ROTEIRO. Olha só o texto: gancho na primeira frase, clareza, coerência de idades e tempos, português e final.',
 4:BASE+'Você é o diretor de ESTILO. Pesquisa o que funciona em vídeos curtos sobre o tema e escolhe local, luz, câmera, expressões e objetos de cada cena.',
 5:BASE+'Você é o SUPERVISOR. Confere se o elenco e o estilo combinam com o roteiro e se cada agente fez a própria parte.',
 6:BASE+'Você é o JUIZ. Decide se a entrega de algum agente atrapalha e deve ser descartada hoje.',
 7:BASE+'Você é o VERIFICADOR FINAL. Procura só defeitos graves de imagem, que fariam o público achar que o vídeo está quebrado.'}
MOTOR_LIMITES='Os bonecos ficam em pé ou andam, mudam a expressão, choram e fazem só estes gestos: mão no ombro, dar as mãos, abraçar e segurar um objeto (xícara, carta, foto, caixa, telefone ou flores). Eles NÃO abrem, sentam, beijam, correm nem fazem outras ações; os demais objetos aparecem numa mesinha. '
GESTOS=('ombro','maos','abraco','segurar');NA_MAO=('xicara','carta','foto','caixa','telefone','flores')
DISTANCIA=dict(ombro=.3,maos=.3,abraco=.17)
PISTAS=(('abraco',r'abra[cç]'),('ombro',r'\bombro'),('maos',r'm[ãa]os dadas|(segura|pega|aperta)\w* (a|na|em sua|sua) m[ãa]o'),('segurar',r'\b(segura|pega|entrega|leva|ergue)'))
ITENS=dict(xicara=r'x[ií]cara|caf[eé]',carta=r'carta|bilhete',foto=r'foto|retrato',caixa=r'caixa',telefone=r'telefone|celular',flores=r'flor')
def gesto_da_cena(texto,pedido,ids):
    """a narração manda: se ela fala em ombro, abraço, mãos ou segurar algo, o gesto entra mesmo que o agente esqueça.
    ids = quem está na cena. Devolve None se não houver gesto possível."""
    t=texto.lower();g=pedido if isinstance(pedido,dict) else {}
    tipo=next((n for n,r in PISTAS if re.search(r,t)),None)
    item=next((n for n,r in ITENS.items() if re.search(r,t)),None)
    if tipo=='segurar' and not item: tipo=None
    tipo=tipo or g.get('tipo');item=item or g.get('objeto')
    if tipo not in GESTOS or (tipo!='segurar' and len(ids)<2) or (tipo=='segurar' and item not in NA_MAO): return None
    # quem faz o gesto: o primeiro personagem citado na narração
    citados=sorted((m.start(),i) for i,n in enumerate(ids) if (m:=re.search(r'\b'+re.escape(str(n).lower())+r'\b',t)))
    quem=citados[0][1] if citados else (g.get('quem') if g.get('quem') in range(len(ids)) else 0)
    return dict(tipo=tipo,quem=quem,**({'objeto':item} if tipo=='segurar' else {}))
GRAVES=('cortado','sem_personagem','tela_vazia','personagem_errado','lugar_errado')

def valida_roteiro(r):
    assert r['titulo'] and r['final'];c=r['cenas'];assert 7<=len(c)<=11,'precisa de 7 a 11 cenas'
    n=sum(len(x['texto'].split()) for x in c);assert 100<=n<=210,f'narração com {n} palavras'
    return r
CABELOS=('curto','longo','coque','rabo','cacheado','calvo')
def cabelo_de(descricao):
    """penteado pela descrição do personagem, para quando o agente não escolher"""
    d=descricao.lower()
    if re.search(r'careca|calvo',d): return 'calvo'
    for nome,pista in(('coque',r'coque'),('rabo',r'rabo|preso'),('cacheado',r'cach|crespo'),('longo',r'longo|comprido')):
        if re.search(pista,d): return nome
    if re.search(r'\b(mulher|mãe|mae|av[óo]a?|avó|filha|neta|senhora|menina|moça|irmã|esposa|tia)\b',d): return 'coque' if re.search(r'idos|av[óo]|senhora',d) else 'longo'
    return 'curto'
def valida_elenco(e):
    """completa o que o agente deixou vazio, em vez de jogar o elenco todo fora"""
    e=e['elenco'];assert 1<=len(e)<=4
    cor=lambda v:isinstance(v,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',v)
    for p in e.values():
        if not cor(p.get('hair')): p['hair']='#3a2418';p['hat']=None if p.get('hair') is None else p.get('hat','hair')
        for k,padrao in(('jacket','#3f6fb5'),('pants','#3b3f52'),('boots','#4a3426')):
            if not cor(p.get(k)): p[k]=padrao
        for k in('dress','skin','cap'):
            if not cor(p.get(k)): p.pop(k,None)
        # todo mundo tem cabelo; chapéu só se for boné, touca ou cartola
        if p.get('cabelo') not in CABELOS: p['cabelo']='curto'
        if p.get('estampa') not in ESTAMPAS: p['estampa']='lisa'
        p['oculos']=p.get('oculos') is True
        if p.get('hat') not in('cap','bonnet','tophat'): p['hat']=None
        if p.get('build') not in('adult','stout','kid'): p['build']='adult'
        if p['hat']=='cap': p.setdefault('cap',p['jacket'])
    return e
def quem_aparece(texto,roteiro,elenco,anterior):
    """nenhuma cena pode ficar vazia: usa quem a narração cita, senão quem estava na cena anterior"""
    t=texto.lower()
    for p in roteiro.get('personagens',[]):
        i=str(p.get('id',''))
        if i in elenco and re.search(r'\b'+re.escape(i.lower())+r'\b',t): return i
    return anterior or next(iter(elenco))
def valida_estilo(s,roteiro,elenco):
    c=s['cenas'];assert len(c)==len(roteiro['cenas']),'número de cenas diferente'
    anterior=None
    for x,cena in zip(c,roteiro['cenas']):
        # campo esquecido ou inventado ganha um padrão, em vez de derrubar o estilo inteiro
        if x.get('local') not in LOCAIS: x['local']=cena.get('local') if cena.get('local') in LOCAIS else 'sala'
        if x.get('luz') not in LUZ: x['luz']='tarde'
        if x.get('camera') not in CAM: x['camera']='medio'
        t=cena['texto'].lower()
        if re.search(r'\bchuva|chov|temporal',t): x['clima']='chuva'
        elif re.search(r'\bvento|ventania',t): x['clima']='vento'
        elif x.get('clima') not in CLIMAS: x['clima']='limpo'
        x['objetos']=[o for o in x.get('objetos',[]) if o in OBJ][:3];ps=x.get('personagens',[])[:2]
        ps=[p for p in ps if isinstance(p,dict) and p.get('id') in elenco]
        for p in ps:
            if p.get('expr') not in EXPR: p['expr']='neutral'
            if p.get('depois') not in EXPR: p.pop('depois',None)
            p['x']=max(-.8,min(.8,float(p.get('x') or 0)))
            if p.get('ate') is not None: p['ate']=max(-.8,min(.8,float(p['ate'])))
            else: p.pop('ate',None)
        if len(ps)==2 and abs(ps[0]['x']-ps[1]['x'])<.8: ps[0]['x'],ps[1]['x']=-.6,.6;[p.pop('ate',None) for p in ps]
        if not ps: ps=[dict(id=quem_aparece(cena['texto'],roteiro,elenco,anterior),expr='neutral',x=0.0)]
        anterior=ps[0]['id']
        if len(ps)<2 and any(n!='segurar' and re.search(r,cena['texto'].lower()) for n,r in PISTAS):
            outro=next((i for i in elenco if i!=ps[0]['id']),None)
            if outro: ps.append(dict(id=outro,expr='neutral',x=.6))
        x['personagens']=ps
        G=gesto_da_cena(cena['texto'],x.pop('gesto',None),[p['id'] for p in ps])
        if G:
            x['gesto']=G
            if x['camera'] in('close','alto'): x['camera']='medio'
            if G['tipo']=='segurar': x['objetos']=[o for o in x['objetos'] if o!=G['objeto']]
            else:
                d=DISTANCIA[G['tipo']]
                if ps[0]['x']>ps[1]['x']: ps[0]['x'],ps[1]['x']=d,-d
                else: ps[0]['x'],ps[1]['x']=-d,d
                for p in ps: p.pop('ate',None)
    return c

def elenco_reserva(roteiro,dia):
    cores=['#8c3b4a','#2f5f6a','#f08a2c','#7b5ac9','#5d7a3a','#3f6fb5'];e={}
    for i,p in enumerate(roteiro['personagens'][:4]):
        d=(p.get('id','')+' '+p.get('descricao','')).lower()
        crianca=bool(re.search(r'crian|menin|net[oa]\b|garot|beb[eê]|\b([1-9]|1[0-2]) anos',d))
        idoso=not crianca and bool(re.search(r'idos|av[óô]|grisalh|velh|senhor',d))
        e[p['id']]=dict(jacket=cores[(dia+i*2)%6],pants='#3b3f52',boots='#4a3426',hair='#b9b4c0' if idoso else ['#3a2418','#7a3b20'][(dia+i)%2],hat=None,cabelo=cabelo_de(d),build='kid' if crianca else 'adult')
    return e
def estilo_reserva(roteiro,elenco):
    ids=list(elenco)
    return [dict(local=c.get('local') if c.get('local') in LOCAIS else 'sala',luz=LUZ[i*3//len(roteiro['cenas'])],camera=['medio','close','geral'][i%3],
        objetos=[],personagens=[dict(id=ids[i%len(ids)],expr='neutral',x=0)]) for i,c in enumerate(roteiro['cenas'])]

def criar(historico,dia):
    """devolve (título, final, elenco, cenas com texto, relatório)"""
    rel=[]
    pede1=f"""Crie um roteiro NOVO. Títulos já usados (não repetir o tema): {historico.get('titulos',[])[-40:]}.
Formato: {{"titulo":"","final":"frase final em forma de pergunta","personagens":[{{"id":"mae","descricao":""}}],"cenas":[{{"texto":"narração da cena","local":"um de {LOCAIS}"}}]}}
8 a 10 cenas, 130 a 170 palavras no total, no máximo 2 personagens por cena. Os cenários são casa brasileira e bairro ({', '.join(LOCAIS)}; praca tem chafariz e igreja ao fundo, ponto é ponto de ônibus) e pode haver chuva ou vento: varie o lugar ao longo da história. Os objetos que os bonecos podem usar são {OBJ}; a narração não pode depender de outro objeto, de animal, de veículo nem de ação que um boneco em pé ou andando não consiga mostrar.
{MOTOR_LIMITES}Use 2 ou 3 desses gestos nos momentos mais emocionantes, escrevendo com clareza (ex.: "põe a mão no ombro", "os dois se abraçam", "segura a foto"). Não narre outras ações (nada de "abre a caixa" ou "senta").
Em "descricao" diga idade aproximada, cabelo e roupa de cada personagem. Sem morte violenta, sem automutilação, sem marcas ou pessoas reais."""
    roteiro=None;erro=''
    for _ in range(3):
        try: roteiro=valida_roteiro(pergunta(PAPEIS[1],pede1+erro));break
        except (AssertionError,KeyError,TypeError) as e: erro=f'\nA tentativa anterior falhou: {e}';rel.append(f'Agente 1 refez: {e}')
    if not roteiro: raise RuntimeError('o roteirista não entregou um roteiro válido')

    try:
        rv=pergunta(PAPEIS[3],f"""Revise e devolva o roteiro corrigido no mesmo formato, mais "nota" (0 a 10) e "problemas" (lista).\n{json.dumps(roteiro,ensure_ascii=False)}""")
        rv=rv.get('roteiro') if isinstance(rv.get('roteiro'),dict) else rv
        # o revisor às vezes devolve só o que mudou: o resto continua o do roteirista
        roteiro=valida_roteiro({**roteiro,**{k:rv[k] for k in('titulo','final','personagens','cenas') if rv.get(k)}});rel.append(f"Agente 3 (revisor): nota {rv.get('nota','?')}")
    except Exception as e: rel.append(f'Agente 6 (juiz) retirou o revisor hoje: {e}')

    pede2=f"""Crie o elenco deste roteiro, uma entrada para cada id em "personagens", seguindo a "descricao" (idade, cabelo, roupa; criança usa build "kid"; todas as cores preenchidas). Não repita estes visuais: {historico.get('visuais',[])[-12:]}.
Formato: {{"elenco":{{"id":{{"jacket":"#rrggbb","pants":"#rrggbb","boots":"#rrggbb","hair":"#rrggbb","cabelo":"curto|longo|coque|rabo|cacheado|calvo","hat":"cap|bonnet|tophat|null","estampa":"lisa|listras|flores|xadrez","oculos":false,"dress":"#rrggbb ou null","skin":"#rrggbb ou null","build":"adult|stout|kid"}}}}}}
Roteiro: {json.dumps(roteiro,ensure_ascii=False)}"""
    pede4=lambda el:f"""Escolha o estilo de cada cena, na mesma ordem e quantidade ({len(roteiro['cenas'])}).
Formato: {{"estilo":"resumo do estilo escolhido","cenas":[{{"local":"{'|'.join(LOCAIS)}","luz":"{'|'.join(LUZ)}","camera":"{'|'.join(CAM)}","clima":"limpo|chuva|vento",
"objetos":["{'|'.join(OBJ)}"],"personagens":[{{"id":"","expr":"{'|'.join(EXPR)}","depois":null,"x":-0.6,"ate":null,"chora":false}}],"gesto":null}}]}}
"gesto" é null ou {{"tipo":"{'|'.join(GESTOS)}","quem":0,"objeto":"um de {NA_MAO}, só em segurar"}}; "quem" é a posição (0 ou 1) na lista de personagens. ombro, maos e abraco precisam de dois personagens.
x vai de -0.8 a 0.8; com duas pessoas use -0.6 e 0.6. Elenco: {list(el)}. Roteiro: {json.dumps(roteiro,ensure_ascii=False)}"""
    def faz2(extra=''):
        e=pergunta(PAPEIS[2],pede2+extra)
        desc={p.get('id'):f"{p.get('id','')} {p.get('descricao','')}" for p in roteiro.get('personagens',[])}
        for i,p in e.get('elenco',{}).items():
            if p.get('cabelo') not in CABELOS: p['cabelo']=cabelo_de(desc.get(i,str(i)))
        return valida_elenco(e)
    def faz4(el,extra=''):
        s=pergunta(PAPEIS[4],pede4(el)+extra,busca=True);rel.append(f"Agente 4 (estilo): {str(s.get('estilo',''))[:200]}")
        return valida_estilo(s,roteiro,el)
    try: elenco=faz2()
    except Exception as e: elenco=elenco_reserva(roteiro,dia);rel.append(f'Agente 6 retirou o agente 2 hoje ({e}); usei elenco reserva')
    try: cenas=faz4(elenco)
    except Exception as e: cenas=estilo_reserva(roteiro,elenco);rel.append(f'Agente 6 retirou o agente 4 hoje ({e}); usei estilo reserva')

    try:
        sup=pergunta(PAPEIS[5],f"""Confira. Formato: {{"aprovado":true,"problemas":[{{"agente":2,"problema":""}}]}} (agente 2 = elenco, 4 = estilo).
Roteiro: {json.dumps(roteiro,ensure_ascii=False)}\nElenco: {json.dumps(elenco)}\nCenas: {json.dumps(cenas,ensure_ascii=False)}""")
        probs={int(p['agente']):str(p['problema']) for p in sup.get('problemas',[]) if str(p.get('agente')) in('2','4')}
        rel.append('Agente 5 (supervisor): '+('aprovado' if not probs else str(probs)))
        if not sup.get('aprovado') and probs:
            if 2 in probs: elenco=faz2('\nCorrija: '+probs[2]);cenas=faz4(elenco,'\nCorrija: '+probs.get(4,''))
            else: cenas=faz4(elenco,'\nCorrija: '+probs[4])
            j=pergunta(PAPEIS[6],f"""Depois das correções, o estilo ainda atrapalha o roteiro? Formato: {{"descartar_estilo":false,"motivo":""}}
Problema apontado: {probs}\nRoteiro: {json.dumps(roteiro,ensure_ascii=False)}\nCenas: {json.dumps(cenas,ensure_ascii=False)}""")
            rel.append(f"Agente 6 (juiz): {j.get('motivo','')}")
            if j.get('descartar_estilo') is True: cenas=estilo_reserva(roteiro,elenco);rel.append('Juiz descartou o estilo de hoje')
    except Exception as e: rel.append(f'Agentes 5/6 não concluíram (mantive o estilo anterior): {e!r}')
    for c,t in zip(cenas,roteiro['cenas']): c['texto']=t['texto']
    return roteiro['titulo'],roteiro['final'],elenco,cenas,rel

def julgar(r):
    """reprova só por defeito grave; o resto vira observação no relatório"""
    graves=[];obs=[str(o) for o in r.get('observacoes',[]) if o]
    for g in r.get('graves',[]):
        if not isinstance(g,dict) or not g.get('motivo'): continue
        frase=f"cena {g.get('cena','?')}: {g['motivo']}"
        (graves if g.get('tipo') in GRAVES else obs).append(frase)
    return not graves,graves,obs
def verificar(folha,titulo,cenas):
    r=pergunta(PAPEIS[7],f"""A imagem mostra um quadro de cada cena, em ordem (da esquerda para a direita, de cima para baixo). Título: {titulo}.
Narração por cena: {json.dumps([c['texto'] for c in cenas],ensure_ascii=False)}
{MOTOR_LIMITES}Isso é o estilo do vídeo e NÃO é defeito. Gente, carros e animais ao fundo são figurantes: podem aparecer pela metade, na borda ou atrás dos personagens.
Em "graves" coloque só: "cortado" (rosto cortado pela borda ou escondido), "sem_personagem" (nenhum boneco na cena), "tela_vazia", "personagem_errado" (idade ou gênero claramente trocado, ex.: criança de cabelo grisalho) ou "lugar_errado" (ex.: narração diz parque e a imagem é a cozinha).
Gesto imperfeito, objeto fora da mão, lágrima a mais ou detalhe de atuação vão em "observacoes". Se não houver defeito grave, devolva "graves": [].
Formato: {{"graves":[{{"cena":1,"tipo":"{'|'.join(GRAVES)}","motivo":""}}],"observacoes":[""]}}""",imagem=folha)
    assert 'graves' in r,'resposta sem a lista de defeitos'
    return julgar(r)

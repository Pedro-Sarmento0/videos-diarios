"""Sem chave do Gemini (ou se a API cair), usa uma das 30 histórias prontas no mesmo visual 3D."""
import re
from historias import HISTORIAS
EXP=dict(neutro='neutral',triste='sad',feliz='smile',brava='stern',surpresa='shock',alivio='relief')
ELENCO=dict(mae=dict(jacket='#8c3b4a',pants='#3b3f52',boots='#4a3426',dress='#c25a7a',hair='#b9b4c0',cabelo='coque',build='stout'),
    filha=dict(jacket='#f08a2c',pants='#3b5b9a',boots='#f4f1ea',hair='#3a2418',cabelo='longo'))
OBJ=dict(bilhete='carta',papel='carta',carta='carta',foto='foto',telefone='telefone',caixa='caixa',bolo='bolo',flores='flores',mala='mala')
def historia(n):
    H=HISTORIAS[n-1];cenas=[]
    for i,(cen,pers,props,texto) in enumerate(H['cenas']):
        ps=[]
        for t in pers.split():
            q,h,h2,x0,x1,ch=re.fullmatch(r'(mae|filha):(\w+)(?:/(\w+))?@(-?[\d.]+)(?:>(-?[\d.]+))?(!)?',t).groups()
            p=dict(id=q,expr=EXP[h],x=max(-.7,min(.7,float(x0))),chora=bool(ch))
            if h2: p['depois']=EXP[h2]
            ps.append(p)
        obj=[]
        for o in props.split():
            if o.startswith('mesa'): obj+=['xicara']*int(o[4:] or 0)
            elif o in OBJ: obj.append(OBJ[o])
        local,hora=cen.split('_')
        cenas.append(dict(local=local,luz=dict(manha='dia',tarde='tarde',noite='noite')[hora],camera=['medio','close','geral'][i%3],personagens=ps,objetos=obj[:3],texto=texto))
    return H['titulo'],H['final'],{k:v for k,v in ELENCO.items()},cenas

"""Roda só os agentes 1 a 6 (sem renderizar) para conferir a chave e o que cada um entrega."""
import json,agentes
titulo,final,elenco,cenas,rel=agentes.criar({},1)
print('TITULO:',titulo,'| FINAL:',final)
for r in rel: print('REL:',r)
print('ELENCO:',json.dumps(elenco,ensure_ascii=False))
for c in cenas: print('CENA:',c['local'],c['luz'],c['camera'],[(p['id'],p['expr']) for p in c['personagens']],'|',c['texto'])

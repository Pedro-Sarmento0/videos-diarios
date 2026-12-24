"""Gera a mesma frase em várias vozes gratuitas e manda por e-mail para escolher."""
import asyncio,os,smtplib
from email.message import EmailMessage
import edge_tts
FRASE=('Todo dia, às seis, dona Cida servia duas xícaras de café. A segunda sempre esfriava. '
       'Era da filha, que saiu batendo a porta há dez anos.')
VOZES=[('1-thalita','pt-BR-ThalitaMultilingualNeural'),('2-antonio','pt-BR-AntonioNeural'),('3-francisca-natural','pt-BR-FranciscaNeural'),
       ('4-ava','en-US-AvaMultilingualNeural'),('5-andrew','en-US-AndrewMultilingualNeural')]
async def gerar():
    ok=[]
    for nome,v in VOZES:
        try: await edge_tts.Communicate(FRASE,v).save(nome+'.mp3');ok.append(nome)
        except Exception as e: print(nome,'falhou:',e)
    return ok
ok=asyncio.run(gerar());assert ok,'nenhuma voz funcionou'
u=os.environ['GMAIL_USER'];m=EmailMessage();m['From']=u;m['To']=os.environ.get('DESTINO') or u
m['Subject']='🎙️ Escolha a voz do seu vídeo'
m.set_content('Ouça e responda no chat com o número da voz que preferir:\n'+'\n'.join(ok))
for n in ok: m.add_attachment(open(n+'.mp3','rb').read(),maintype='audio',subtype='mpeg',filename=n+'.mp3')
with smtplib.SMTP_SSL('smtp.gmail.com',465) as s: s.login(u,os.environ['GMAIL_APP_PASSWORD'].replace(' ',''));s.send_message(m)
print('amostras enviadas:',ok)

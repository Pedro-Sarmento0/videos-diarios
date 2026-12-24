"""Envia o vídeo por e-mail (Gmail). Usa as variáveis GMAIL_USER, GMAIL_APP_PASSWORD e DESTINO (secrets do GitHub)."""
import os,sys,json,smtplib
from email.message import EmailMessage
video=sys.argv[1] if len(sys.argv)>1 else 'video.mp4';meta=json.load(open(os.path.splitext(video)[0]+'.json'))
u=os.environ['GMAIL_USER'];senha=os.environ['GMAIL_APP_PASSWORD'].replace(' ','');dest=os.environ.get('DESTINO') or u
m=EmailMessage();m['From']=u;m['To']=dest
rep=meta['aprovado'] is False
m['Subject']=("⚠️ REPROVADO, chame o El Gato: " if rep else "🎬 Vídeo de hoje: ")+meta['titulo']
aviso='' if meta['com_voz'] else '\n⚠️ Saiu SEM narração (o serviço de voz falhou).\n'
if rep: aviso+='\n⚠️ O verificador final reprovou. NÃO poste sem olhar.\n'
if meta['origem']=='reserva': aviso+='\nHoje foi usada uma história pronta (sem os agentes).\n'
m.set_content(f"Vídeo de hoje · {meta['duracao']} s\n{aviso}\nLEGENDA SUGERIDA:\n{meta['legenda']}\n\nRELATÓRIO DOS AGENTES:\n"+"\n".join(meta['relatorio'])+"\n\nTexto:\n"+"\n".join('• '+c for c in meta['cenas']))
m.add_attachment(open(video,'rb').read(),maintype='video',subtype='mp4',filename="video.mp4")
with smtplib.SMTP_SSL('smtp.gmail.com',465) as s: s.login(u,senha);s.send_message(m)
print('enviado para',dest)

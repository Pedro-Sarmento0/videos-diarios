"""Envia o vídeo por e-mail (Gmail). Usa as variáveis GMAIL_USER, GMAIL_APP_PASSWORD e DESTINO (secrets do GitHub)."""
import os,sys,json,smtplib
from email.message import EmailMessage
video=sys.argv[1] if len(sys.argv)>1 else 'video.mp4';meta=json.load(open(os.path.splitext(video)[0]+'.json'))
u=os.environ['GMAIL_USER'];senha=os.environ['GMAIL_APP_PASSWORD'].replace(' ','');dest=os.environ.get('DESTINO') or u
m=EmailMessage();m['From']=u;m['To']=dest
m['Subject']=f"🎬 Vídeo de hoje: {meta['titulo']} ({meta['estilo'].upper()})"
aviso='' if meta['com_voz'] else '\n⚠️ Este vídeo saiu SEM narração (o serviço de voz falhou hoje). Dá para postar só com música ou narrar por cima no CapCut.\n'
m.set_content(f"Bom dia! Vídeo pronto para postar.\n\nHistória {meta['historia']}/30 · estilo {meta['estilo'].upper()} · {meta['duracao']} s\n{aviso}\nLEGENDA SUGERIDA:\n{meta['legenda']}\n\nTexto da história:\n"+"\n".join('• '+c for c in meta['cenas']))
m.add_attachment(open(video,'rb').read(),maintype='video',subtype='mp4',filename=f"{meta['historia']:02d}-{meta['estilo']}.mp4")
with smtplib.SMTP_SSL('smtp.gmail.com',465) as s: s.login(u,senha);s.send_message(m)
print('enviado para',dest)

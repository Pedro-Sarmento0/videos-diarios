# Vídeos diários

Todo dia, às 8h (Brasília), o GitHub gera um vídeo vertical de drama/saudade (~45 s) e manda para o seu Gmail,
com legenda e hashtags sugeridas. Um dia sai em **2D**, no outro em **3D**. São **30 histórias originais**
(`historias/historias.py`); depois da 30ª o ciclo recomeça.

## Configurar (uma vez)
1. Google: ative a **verificação em duas etapas** e crie uma **senha de app** em https://myaccount.google.com/apppasswords
2. Neste repositório: **Settings → Secrets and variables → Actions → New repository secret**, e crie:
   - `GMAIL_USER` = seu e-mail do Gmail
   - `GMAIL_APP_PASSWORD` = a senha de app (16 letras)
   - `DESTINO` = e-mail que recebe o vídeo (pode ser o mesmo)
3. **Actions → Vídeo diário → Run workflow** para testar (escolha história 1 e estilo 2d ou 3d).

## Como funciona
- `gerar.py` escolhe a história do dia, cria a narração (Edge TTS, gratuito), a música, e renderiza o vídeo.
- `enviar.py` manda o MP4 por e-mail. Uma cópia fica 3 dias na aba Actions → run → Artifacts.
- Se a voz falhar num dia, o vídeo sai só com música e o e-mail avisa.

## Limites
- Só duas personagens (a senhora e a moça) e cinco cenários; as histórias variam no texto e nas expressões.
- O GitHub pode atrasar o horário agendado em alguns minutos. Pausa os agendamentos se o repositório ficar 60 dias sem atividade.
- Para novas histórias, copie um bloco `h(...)` em `historias/historias.py` (formato explicado no topo do arquivo).

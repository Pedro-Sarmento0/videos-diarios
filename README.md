# Vídeos diários

Todo dia o GitHub cria um vídeo vertical de drama/saudade (personagens 2D em cenário 3D, baseado no visual da skill
`cartoon-3d-short`) e manda para o seu Gmail.

## Os 7 agentes (`agentes.py`, plano grátis do Gemini)
1 roteirista · 2 personagens novos · 3 revisor do roteiro · 4 estilo de cada cena · 5 supervisor ·
6 juiz (descarta a entrega ruim de um agente naquele dia) · 7 verificador final (se reprovar, o e-mail avisa).

## Configurar (uma vez)
Em **Settings → Secrets and variables → Actions**: `GMAIL_USER`, `GMAIL_APP_PASSWORD`, `DESTINO` e `GEMINI_API_KEY`
(crie de graça em https://aistudio.google.com/apikey). Sem a chave do Gemini, o vídeo usa uma das 30 histórias prontas.

Teste: **Actions → Vídeo diário → Run workflow**.

## O que é diferente da skill original
Motor próprio e mais simples (`motor/`): sem legendas, 720p ampliado para 1080x1920, música simples (sem a marcha
e os efeitos sonoros da skill) e sem as rodadas de revisão visual com o Claude.

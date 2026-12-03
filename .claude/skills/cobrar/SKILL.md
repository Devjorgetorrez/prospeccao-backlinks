---
name: cobrar
description: Follow-up do agente de prospecção de backlinks. Para quem recebeu o disparo e não respondeu, monta o follow-up individual (1º ou 2º) com o nome do site e um post real dele, dentro da cota da caixa, como rascunho no Gmail. Encerra quem passou do 2º sem resposta. Use na rotina diária do maestro, antes de disparar, ou quando pedirem "fazer os follow-ups".
---

# Cobrar (follow-up individual)

As 10 regras de follow-up estão no `CLAUDE.md`, seção 9. Resumo: só quem não respondeu, máximo 2, 1 e-mail por site, mesma caixa do disparo, sai antes dos lotes novos, sempre rascunho.

## Passo a passo
1. **Quem está devendo:**
   `python scripts/controle.py follow-ups --site <site>`
2. **Encerrar** quem passou do prazo do 2º:
   `python scripts/controle.py marcar --site <site> --dominio <d> --status encerrado-sem-resposta`
3. **Cota:** `python scripts/controle.py cota --site <site>`. Para cada caixa, pegue no máximo `livre` follow-ups dela (os mais antigos primeiro). O resto fica para amanhã.
4. **Para cada follow-up que cabe:**
   - Leia a home do site: `curl -s "https://r.jina.ai/https://<dominio>/"`. Escolha **um post real e recente** (título que aparece como link de artigo). Não achou um post? Pule o site hoje e anote no log; nunca invente título.
   - Marque: `python scripts/controle.py marcar --site <site> --dominio <d> --status rascunho-follow1` (ou `rascunho-follow2`).
5. **Guardião ANTES do Gmail** (`skill: cobrar`). Site que ele mandar tirar:
   `python scripts/controle.py desfazer --site <site> --dominio <d> --obs "<motivo>"`.
6. **Criar os rascunhos** (Gmail `create_draft`), um por site, na conta da caixa que fez o disparo:
   - `to`: [e-mail do site]
   - `subject` e `body`: `modelos.follow1` ou `modelos.follow2`, preenchendo `[nome do site]` (coluna `nome_site` da fila, ou o nome que aparece no site) e `[título de um post do site]`.
   - Texto simples. Aplique a etiqueta `Backlinks/<site>/Enviado` só se o Gmail permitir (opcional; sem permissão, pule).
7. **Releia cada rascunho** (`get_draft`, `messageFormat: PLAIN_TEXT`) e confirme que o texto é o do modelo e que **não aparece `google.com/url`** (o Gmail reescreve qualquer endereço de site); se aparecer, corrija com `update_draft` ou pare e avise o aluno.
8. Push único: "<n> follow-ups prontos para revisar no Gmail".

## Guardião
Siga `docs/ciclo-guardiao.md` (com a exceção de envio). Checklist em `guardiao.md` desta pasta.

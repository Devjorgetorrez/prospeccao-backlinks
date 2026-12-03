---
name: disparar
description: Primeiro contato do agente de prospecção de backlinks. Monta lotes de até 10 sites em cópia oculta, dentro da cota de cada caixa, e cria os rascunhos no Gmail para o aluno revisar e enviar. Nunca envia sozinho. Use na rotina diária do maestro depois de achar-email e cobrar, ou quando pedirem "montar os disparos".
---

# Disparar (cópia oculta)

**Nada é enviado.** O agente só cria rascunhos; o aluno revisa e clica em enviar.
Rode **depois** de `cobrar`: follow-ups usam a cota primeiro.

## Para cada caixa do `config.json`
1. **Quem vai no lote:**
   `python scripts/controle.py proximo-lote --site <site> --caixa <email>`
   Respeita sozinho: máximo 10, cota livre da caixa (aquecimento incluído), sem bloqueados e sem quem já foi contatado. `tamanho_lote` 0? Passe para a próxima caixa.
2. **Registrar o lote** (id: `L<AAAAMMDD>-<n>`, n sequencial do dia):
   `python scripts/controle.py registrar-lote --site <site> --caixa <email> --lote <id> --dominios <d1,d2,...>`
3. **Guardião ANTES do Gmail:** chame o `guardiao` com `skill: disparar` e `lote: <id>` (ver `docs/ciclo-guardiao.md`).
   - Site que o guardião mandar tirar: `python scripts/controle.py desfazer --site <site> --dominio <d> --obs "<motivo>"` (com `--bloquear` se o motivo for bloqueio ou descadastro).
   - Falha no modelo (endereço de site ou link, nome de site do destinatário, sem a linha do "não"): corrija o modelo no `config.json` e no `cadastro.md` e volte ao guardião.
4. **Criar o rascunho** (Gmail `create_draft`), só com o que passou:
   - `to`: [e-mail da própria caixa]
   - `bcc`: os e-mails do lote
   - `subject` e `body`: `modelos.disparo` do `config.json`, em texto simples (sem Markdown, sem HTML)
   - **Releia o rascunho** (`get_draft`, `messageFormat: PLAIN_TEXT`) e confirme que o texto é igual ao modelo e que **não aparece `google.com/url`**. Se aparecer, corrija com `update_draft` (só `body`) ou pare e avise o aluno. Nunca deixe seguir assim.
5. **Etiqueta (opcional):** só se o Gmail permitir etiquetar. Garanta a etiqueta `Backlinks/<site>/Enviado` (`list_labels`; se não existir, `create_label`) e aplique no `threadId` do rascunho (`label_thread`). Se der erro de permissão, **não tente outras ferramentas**: pule, anote `etiqueta: sem permissão` no `envio.log` e siga. A `vigiar-respostas` acha o envio pelo assunto e pelos destinatários.
6. Registre: `python scripts/log.py --site <site> --arquivo envio.log --texto "rascunho <id>: <n> sites, draft <draftId>"`.

## Ao final
Push único: "<n> rascunhos de disparo prontos para revisar no Gmail (<caixas>)".

## Atenção: uma conta Gmail por caixa
O rascunho é criado na conta Gmail conectada. Se o cadastro tiver 2 caixas e só uma estiver conectada, monte lotes só para a conectada e avise o aluno para conectar a outra.

## Guardião
Siga `docs/ciclo-guardiao.md` (com a exceção de envio). Checklist em `guardiao.md` desta pasta.

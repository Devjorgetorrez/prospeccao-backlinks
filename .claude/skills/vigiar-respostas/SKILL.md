---
name: vigiar-respostas
description: Alerta de resposta do agente de prospecção de backlinks. Lê o Gmail, descobre quais rascunhos o aluno já enviou, classifica cada resposta (positiva, negativa, ausência, devolvido, descadastro), atualiza o controle e manda push nas positivas. Nunca responde sozinho. Use a cada 2 horas pela rotina agendada, ou quando pedirem "ver quem respondeu".
---

# Vigiar respostas

## 1. O que o aluno já enviou
- **Disparos:** `search_threads` com `in:sent subject:"Proposta de troca de artigos" newer_than:14d`. Para cada mensagem enviada, pegue os destinatários em cópia oculta (`get_thread` se precisar). Cada e-mail que está no `controle.csv` como `rascunho-disparo`:
  `python scripts/controle.py marcar --site <site> --dominio <d> --status enviado --data <AAAA-MM-DD do envio>`
- **Follow-ups:** mesma busca com `subject:"Re: Proposta de troca"` e `to:<email do site>`. `rascunho-follow1` → `follow1`; `rascunho-follow2` → `follow2` (com a data do envio).
- **Rascunho parado há 3 dias úteis ou mais sem envio:** push lembrando o aluno de revisar.

## 2. Respostas
`search_threads` com `in:inbox newer_than:3d subject:("troca de artigos")` e também `from:(mailer-daemon OR postmaster) newer_than:3d`.
Para cada mensagem cujo remetente esteja no controle (`python scripts/controle.py por-email --site <site> --email <remetente>`), leia o texto (`get_thread`) e classifique:

| Classe | Exemplo | O que fazer |
|---|---|---|
| **positiva** | topa, quer saber mais, pede temas, pede preço | `marcar --status respondeu-positivo` + push |
| **negativa** | não tem interesse, não faz troca | `marcar --status respondeu-negativo` |
| **descadastro** | "não", "pare", "remova", "não envie mais" | `marcar --status descadastro` (vai para o bloqueio sozinho) |
| **ausência** | resposta automática de férias ou fora do escritório | **não muda o status**: `marcar --status <status atual> --adiar-ate <data de volta + 1 dia útil>` |
| **devolvido** | mailer-daemon, endereço não existe | `marcar --status devolvido` |

Pedido de preço ("cobro R$ X pelo post") conta como **positiva**, com a observação: `--obs "pediu pagamento"`. O aluno decide.

Na dúvida entre positiva e negativa: **positiva** (o aluno lê e decide).

## 3. Etiqueta (opcional) e push
- **A etiqueta é opcional.** O controle é o `controle.csv`; as respostas são achadas pelo assunto e pelo remetente (passos 1 e 2), nunca pela etiqueta.
- Respostas positivas e negativas: se o Gmail permitir etiquetar (`etiquetas: true` em `docs/conexoes.md` ou no teste da `conectar`), aplique `Backlinks/<site>/Respondeu` na conversa. Se der "permission" ou o teste disse que não pode, **pule a etiqueta sem avisar o aluno a cada rodada** e siga em frente.
- Para cada positiva:
  `python scripts/notificar.py --site <site> --mensagem "Respondeu: <dominio> — <resumo em até 12 palavras>"`
  (se voltar `ENVIAR_PUSH_CLAUDE`, use `PushNotification`).

## Regras
- **Nunca responda o site.** No máximo, crie um rascunho de resposta se o aluno pedir.
- Mensagem de remetente que não está no controle: ignore.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

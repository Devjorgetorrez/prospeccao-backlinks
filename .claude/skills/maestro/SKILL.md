---
name: maestro
description: Orquestrador do agente de prospecção de backlinks. Roda a rotina do dia para cada site cadastrado em sites/, chamando as skills na ordem certa, cada uma com seu guardião. Use quando pedirem "rodar a prospecção", "rotina do dia", "roda o agente de backlinks" ou numa tarefa agendada. Se não houver site cadastrado, manda para as skills conectar e cadastrar.
---

# Maestro

Lê `CLAUDE.md` (regras) e roda o dia de **cada site** de `sites/`, um de cada vez, isolados.

## Antes de tudo
1. Liste as pastas de `sites/`. Nenhuma? Diga ao aluno que precisa rodar `/conectar` e depois `/cadastrar`, e pare.
2. Para cada site, leia `sites/<site>/config.json`. Se `aprovado_pelo_aluno` não for `true`, pule o site e avise. Se o config tiver a chave `demonstracao`, pule também: é site de demonstração, nunca entra na rotina.

## Rotina diária (por site)
Rode as skills na ordem. Cada uma já chama o próprio guardião (`docs/ciclo-guardiao.md`).
Se uma skill terminar "APROVADO COM RESSALVA", siga em frente; a ressalva já foi avisada por push.

| Ordem | Skill | Observação |
|---|---|---|
| 1 | `vigiar-respostas` | Primeiro, para ninguém que respondeu receber follow-up hoje |
| 2 | `cobrar` | Follow-ups saem antes dos lotes novos (usam a cota primeiro) |
| 3 | `buscar-ubersuggest` | Fonte principal: raspa os sites que o aluno informou. Pula se a fila já tiver 3 dias de envio (cota livre × 3) |
| 4 | `buscar-google` | Opcional: só se o config tiver `buscas` e a Jina tiver saldo; senão pule sem avisar como falha |
| 5 | `filtrar` | |
| 6 | `achar-email` | |
| 7 | `disparar` | Usa o que sobrou da cota de cada caixa |
| 8 | `relatorio` | Só na última rodada do dia |

Para saber o tamanho da fila: `python scripts/controle.py resumo --site <site>` (campo `na_fila`) e `python scripts/controle.py cota --site <site>`.

## Agendamento
- **A cada 2 horas:** só `vigiar-respostas`.
- **Uma vez por dia, no `horario_rascunhos` do cadastro:** a rotina completa acima.
- No PC: tarefa agendada do Claude. Na VPS: cron chamando o Claude Code pela linha de comando (ver `docs/vps.md`).

## Regras
- **Não pergunte ao aluno qual etapa ou fonte vem primeiro nem qual é o próximo passo.** A ordem acima é fixa: execute, mostre o resultado e siga. Só pare para o que depende do aluno (aprovação de cadastro e modelos, revisão de rascunhos, chave ou conexão que falta).
- Um site nunca usa arquivo, caixa ou concorrente de outro.
- Toda chamada de agente é em primeiro plano (`run_in_background: false`).
- Se uma ferramenta cair (Ubersuggest, Jina ou Gmail), pule as etapas que dependem dela, siga com as outras e avise por push.

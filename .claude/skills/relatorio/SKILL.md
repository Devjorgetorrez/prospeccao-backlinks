---
name: relatorio
description: Resumo diário do agente de prospecção de backlinks. Junta os números do dia de cada site (encontrados, rascunhos, enviados, respostas, fila, cota) e manda por push. Use no fim da rotina diária do maestro ou quando pedirem "como foi o dia", "relatório da prospecção".
---

# Relatório do dia

Para cada site:
1. `python scripts/controle.py resumo --site <site>`
2. `python scripts/filtro.py resumo --site <site>`
3. Ressalvas do dia: linhas de hoje com "FALHOU" na rodada 3 em `log/guardiao.log`.
4. Monte uma mensagem de até 200 caracteres, começando com "Resumo":
   `Resumo <dd/mm>: <encontrados> e-mails novos, <rascunhos> rascunhos, <enviados> enviados, <respostas> respostas (<positivas> positivas). Fila: <na_fila>.`
   Com ressalva, acrescente: ` Atenção: <skill>.`
5. `python scripts/notificar.py --site <site> --mensagem "<mensagem>"` (se voltar `ENVIAR_PUSH_CLAUDE`, use `PushNotification`).

Se o aluno pedir na conversa, mostre também uma tabela com os mesmos números e os motivos de descarte mais comuns.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

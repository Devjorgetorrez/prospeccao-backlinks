---
name: buscar-ubersuggest
description: Fonte A do agente de prospecção de backlinks. Puxa no Ubersuggest os sites que linkam para os concorrentes de um site do aluno, dentro da cota liberada, e já passa tudo pelas camadas 1 e 2 do filtro na chegada. Use na rotina diária do maestro ou quando pedirem "buscar backlinks dos concorrentes".
---

# Buscar no Ubersuggest

Entrada: `sites/<site>/config.json` (`concorrentes`, `ubersuggest`).
Saída: linhas novas em `candidatos.csv`, `descartados.csv` e `para-analise.csv` (via `scripts/filtro.py`).

## Passo a passo
1. **Cota:** rode `user_limits`. Calcule quanto ainda pode usar hoje: o menor entre `uso_max_dia` menos o que o agente já usou hoje (linhas "consulta" de hoje em `log/ubersuggest.log`) e `reports.limit - reports.used - 10`. Zero ou menos? Pare, mande push "Cota do Ubersuggest no fim; prospecção continua amanhã" e encerre como PASSOU (não é falha).
2. **Qual concorrente:** leia `sites/<site>/estado-ubersuggest.json` (crie se não existir: `{"<concorrente>": 0, ...}` = próximo offset de cada um). Pegue os **2 concorrentes** com menor offset que ainda não estão esgotados (valor `"esgotado"`). O `teto_linhas` do config é só o teto de segurança: o concorrente acaba quando o Ubersuggest para de devolver linhas, não antes.
3. **Puxar** (para cada concorrente):
   - `backlinks` com `domain: <concorrente>`, `one_per_domain: true`, `limit: 100`, `offset: <estado>`, `order_by: domain_inlink_rank`.
   - **Primeira chamada vazia não é fim.** A primeira consulta de cada domínio/offset volta vazia (`done: false`, lista vazia): repita a **mesma** chamada até 3 vezes antes de concluir qualquer coisa.
   - **Ignore o campo `done`.** Ele vem `true` na primeira página e os dados continuam bem além (medido em 03/12/2026: um concorrente tinha linhas até o offset 700 e outro até o 650, com `done: true` em todas). Continue de 100 em 100.
   - **Só o fim de verdade encerra:** 3 chamadas seguidas e vazias no mesmo offset. Aí grave `"esgotado"` no estado. Parar em `done: true` é o erro que fazia 1.000 backlinks virarem 50.
   - **O fundo da lista é o que rende:** a lista vem por autoridade (topo = governo, universidade, plataforma). Os blogs pequenos e abordáveis ficam nas páginas de baixo. Vá até onde a cota permitir; o filtro (camadas 1 e 2) tira o lixo.
   - Cada página pesa ~25 mil tokens: chame o MCP por um **subagente** (primeiro plano) que grava só os campos `url_from`, `title`, `nofollow`, `domain_inlink_rank`, `last_visited`, `spam_score`, **`date_lost`** (link que não existe mais é descartado no filtro; sem esse campo ele não consegue) no JSON do passo 4 e devolve só a contagem.
   - Registre cada consulta: `python scripts/log.py --site <site> --arquivo ubersuggest.log --texto "consulta: <concorrente> offset <n>"` (chamada repetida por causa de página vazia não conta como consulta nova).
   - Atualize o offset no `estado-ubersuggest.json` a cada página gravada.
4. **Salvar o bruto:** junte as linhas (`backlinks`) num arquivo JSON em `sites/<site>/entrada/ubersuggest-<concorrente>-<AAAA-MM-DD>.json`.
5. **Filtrar na chegada (camadas 1 e 2):**
   `python scripts/filtro.py entrada --site <site> --origem ubersuggest --arquivo <arquivo>`
6. **Concorrente esgotado** (chegou ao teto): na próxima vez, use as páginas fortes dele. Pegue `domain_top_pages` do concorrente e consulte `backlinks` com `mode: url` nas 3 melhores páginas do nicho, mesma regra de paginação. Anote no estado como `"<concorrente>|<url>": offset`.

## Se o aluno usa CSV (`via: csv`)
Leia os arquivos novos de `sites/<site>/entrada/*.csv` e rode o mesmo `filtro.py entrada` em cada um. Depois renomeie para `.csv.feito`. Sem arquivo novo? Mande push lembrando de exportar.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

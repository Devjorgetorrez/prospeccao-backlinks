---
name: filtrar
description: Filtro de qualidade do agente de prospecção de backlinks. Fecha as 4 camadas: confere o que as camadas 1 e 2 já eliminaram na chegada e faz a camada 3, em que o Claude classifica cada site restante como blog ou portal independente abordável ou descarte. Use na rotina diária do maestro depois das buscas, ou quando pedirem "filtrar os candidatos".
---

# Filtrar

As camadas 1 e 2 já rodaram na chegada dos dados (`scripts/filtro.py entrada`, chamado pelas skills de busca). A camada 4 roda dentro de `achar-email`. **Esta skill faz a camada 3** e fecha o filtro.

## Camada 3 — análise do Claude

**Regra de 03/12/2026 (Jorge):** não descarte por "parece PBN" nem por "diretório": o agente não consegue julgar isso de fora. Camada 2 só tira spam (coluna), link que não existe e país. Descarte aqui só empresa grande ou institucional evidente pela home. Lista grande (centenas)? Aprove tudo e deixe a camada 4 (visita e e-mail) decidir.
1. Leia `sites/<site>/para-analise.csv` e o `config.json` (temas, temas proibidos, país, idioma).
2. Para cada linha, olhe `dominio`, `host`, `titulo` e `url_origem` e decida:
   - **aprovar:** blog ou portal independente, do país e idioma do aluno, que publica conteúdo e pode aceitar troca de artigos. Tema próximo ou complementar ao do aluno.
   - **descartar**, com motivo curto:
     - "empresa grande" (banco, fintech, SaaS, varejo, multinacional)
     - "institucional" (universidade sem .edu, prefeitura, associação, ONG, sindicato, hospital)
     - "diretório ou agregador" (lista de sites, ranking, perfis, catálogo, classificados)
     - "PBN ou spam" (título sem sentido, nome de pessoa aleatório, conteúdo genérico em massa)
     - "fora do tema" (sem relação com os temas do aluno)
     - "loja ou serviço" (e-commerce, landing page de produto, site de empresa local)
     - "notícia de grande portal" (veículo grande nacional, que não faz troca)
     - "tema proibido: <tema>"
   - Na dúvida entre aprovar e descartar: **aprove**. A camada 4 (visita ao site) ainda pode eliminar.
3. Grave a decisão num JSON em `sites/<site>/entrada/camada3-<AAAA-MM-DD>.json`:
   ```json
   {"blogexemplo.com.br": {"decisao": "aprovar"},
    "bancoxyz.com.br": {"decisao": "descartar", "motivo": "empresa grande"}}
   ```
   Todo domínio do `para-analise.csv` precisa estar no JSON.
4. Aplique: `python scripts/filtro.py camada3 --site <site> --arquivo <arquivo>`
5. Veja o resultado: `python scripts/filtro.py resumo --site <site>`

**Teste único para "empresa grande" (vale para toda empresa com blog corporativo: SaaS, fintech, contabilidade online, loja):** rode `backlinks_overview` do domínio no Ubersuggest. **1.000 ou mais domínios que linkam (`refDomains`) = empresa grande, descarta.** Abaixo disso, com blog ativo (post de verdade, não página de serviço), aprova. Escreva o número e o DA no `motivo`, também nas aprovações. Não decida "porte" por opinião.

**Blog independente não é empresa:** o corte de 1.000 vale para empresa com blog corporativo. Blog de pessoa ou de comunidade, sem produto à venda, não é cortado por esse número (descarte só se for portal de grande porte, como veículo de imprensa). Marca pessoal que vende palestra, curso ou mentoria conta como empresa. Antes de decidir um site duvidoso, **leia a home** (leitor da Jina) e escreva no motivo o que a home diz; não classifique em bloco nem por palpite.

**Reclassificar:** para corrigir uma decisão já aplicada (depois de conferir o site ou de um reparo do guardião), grave um novo `entrada/camada3-*.json` só com os domínios a mudar e rode `python scripts/filtro.py revisar --site <site> --arquivo <arquivo>`. Sites que já estão na fila de e-mail ou no controle não são mexidos.

Trabalhe em blocos de até 100 linhas por vez, se a lista for grande.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

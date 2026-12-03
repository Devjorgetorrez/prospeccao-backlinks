---
name: buscar-google
description: Fonte B do agente de prospecção de backlinks. Pesquisa os temas do site do aluno na busca da Jina para achar blogs do nicho e passa os resultados pelas camadas 1 e 2 do filtro. Use na rotina diária do maestro ou quando pedirem "buscar blogs por tema".
---

# Buscar por tema (Jina)

Entrada: `config.json` → `buscas`, `idioma`, `pais`.
Saída: linhas novas em `candidatos.csv`, `descartados.csv` e `para-analise.csv`.

**Opcional (desde 03/12/2026):** a fonte principal é `buscar-ubersuggest` sobre os sites que o aluno mandou raspar. Esta skill só roda se o `config.json` tiver `buscas` e a chave da Jina tiver saldo; sem isso, pule e siga para `filtrar`.

**Modo teste:** se o `config.json` tiver `modo_teste`, faça só `modo_teste.buscas` buscas (escolha as das temas diferentes) e pare quando juntar `modo_teste.sites` sites. Sem `modo_teste`, valem os números normais abaixo.

## Passo a passo
1. **Quais buscas:** pegue 10 buscas da lista `buscas`, em rodízio: as menos usadas primeiro (conte em `log/busca.log`). Toda semana, crie 5 variações novas a partir dos temas e acrescente no `config.json` (ex.: "blog <tema> <ano>", "<tema> para iniciantes blog", "melhores blogs de <tema>").
2. **Buscar** cada uma:
   - Com o MCP da Jina: `search_web` (aceita até 5 buscas por chamada).
   - Sem o MCP: `curl -s "https://s.jina.ai/?q=<busca codificada>" -H "Authorization: Bearer $JINA_API_KEY" -H "Accept: application/json"`.
   - Sem chave? Pare, mande push "Busca da Jina sem chave: rode /conectar" e encerre como PASSOU com ressalva.
   - Registre: `python scripts/log.py --site <site> --arquivo busca.log --texto "busca: <busca> (<n> resultados)"`.
3. **Variar para trazer mais:** as buscas devolvem cerca de 10 resultados cada (vem de tudo: tire YouTube, PDF e rede social antes de salvar). Se depois das 10 vierem menos de 30 sites únicos, faça mais buscas com variações até 30 ou até 20 buscas no dia.
4. **Salvar o bruto:** uma lista JSON com `{"url": ..., "title": ...}` de cada resultado em `sites/<site>/entrada/busca-<AAAA-MM-DD>.json`. Inclua só sites (tire PDF, vídeo, rede social).
5. **Filtrar na chegada:**
   `python scripts/filtro.py entrada --site <site> --origem busca --arquivo <arquivo>`

## Dica
Listas "melhores blogs de <tema>" são ouro: leia a página da lista com o leitor da Jina e inclua no bruto **os blogs citados nela**, não a lista em si.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

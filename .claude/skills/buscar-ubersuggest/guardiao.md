# Checklist do guardião — buscar-ubersuggest

Script: `python scripts/guardiao_checks.py --site <site> --skill buscar-ubersuggest`

**Por script:**
- [ ] 100 ou mais domínios novos hoje
- [ ] Nenhum domínio repetido
- [ ] `ja-linkam.txt` existe (quem já linka foi tirado)
- [ ] Consultas de hoje dentro do `uso_max_dia`

**Por julgamento:**
- [ ] Os concorrentes usados hoje estão no `config.json` (nenhum inventado)
- [ ] A paginação não parou em `done: true`: o log mostra consultas além da 1ª página, e quem foi marcado `esgotado` teve 3 chamadas vazias seguidas no mesmo offset
- [ ] O `estado-ubersuggest.json` avançou o offset dos concorrentes usados
- [ ] O arquivo bruto de hoje está em `entrada/` e o `filtro.py entrada` rodou nele (ver `log/filtro.log`)

**Exceções que contam como PASSOU:** cota do dia acabou (push enviado) ou todos os concorrentes esgotados (push pedindo novos concorrentes). Nesses casos, menos de 100 domínios não é falha.

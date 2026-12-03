# Checklist do guardião — buscar-google

Script: `python scripts/guardiao_checks.py --site <site> --skill buscar-google`

**Por script:**
- [ ] 10 ou mais buscas feitas hoje (no `modo_teste`: o número de `modo_teste.buscas`)
- [ ] 30 ou mais sites únicos hoje (no `modo_teste`: o número de `modo_teste.sites`)
- [ ] Nenhum site de outro país

**Por julgamento:**
- [ ] As buscas usadas vêm dos temas do cadastro (nenhuma de tema proibido)
- [ ] O bruto de hoje está em `entrada/` e o `filtro.py entrada` rodou nele
- [ ] Amostra de 10 sites: são blogs ou portais do nicho, não lojas, PDFs ou redes sociais

**Exceção que conta como PASSOU com ressalva:** falta a chave da Jina (push enviado).

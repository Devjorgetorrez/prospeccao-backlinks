# Checklist do guardião — cadastrar

Script: `python scripts/guardiao_checks.py --site <site> --skill cadastrar`

**Por script:**
- [ ] Perguntas obrigatórias preenchidas no `config.json`
- [ ] 1 ou mais sites para raspar (portal grande só gera aviso; o aluno decide)
- [ ] DA registrado para cada site da troca
- [ ] 3 modelos de e-mail salvos
- [ ] `aprovado_pelo_aluno: true`
- [ ] `cadastro.md` existe

**Por julgamento:**
- [ ] O site abre (teste com o leitor da Jina)
- [ ] As páginas de destino existem e são do site do aluno
- [ ] Os sites para raspar são exatamente os que o aluno informou (nenhum inventado, nenhum trocado)
- [ ] `cadastro.md` e `config.json` dizem a mesma coisa
- [ ] O modelo de disparo segue a estrutura elogio → sites com DA → proposta, sem nome de site, com no máximo 1 link e a linha do "não"
- [ ] `ja-linkam.txt` existe e tem domínios (ou o site é novo e não tem backlinks, anotado)

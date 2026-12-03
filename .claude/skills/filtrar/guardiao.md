# Checklist do guardião — filtrar

Script: `python scripts/guardiao_checks.py --site <site> --skill filtrar`

**Por script:**
- [ ] Nenhum aprovado com `spam_score` 31 ou mais
- [ ] Nenhum governo, universidade ou justiça aprovado
- [ ] Nenhuma plataforma, rede social ou encurtador aprovado
- [ ] Nenhum site do `bloqueio.txt` aprovado
- [ ] Todo descarte tem motivo
- [ ] Taxa de aprovação de 5% ou mais (com 20 ou mais analisados). Taxa baixa é sinal de filtro agressivo demais
- [ ] Nada pendente em `para-analise.csv`

**Por julgamento (abra 15 aprovados e 15 descartados da camada 3 de hoje):**
- [ ] Os aprovados são blogs ou portais independentes do nicho, no país e idioma do aluno
- [ ] Nenhum aprovado é empresa grande ou institucional evidente (PBN e diretório não são motivo de descarte)
- [ ] Nenhum descarte da camada 3 foi injusto (blog do nicho descartado sem motivo forte)

Se a taxa sair abaixo de 5%, diga qual parece ser a causa (ex.: "concorrente é portal grande", "busca trouxe lojas").

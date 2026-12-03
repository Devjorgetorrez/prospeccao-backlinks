# Checklist do guardião — vigiar-respostas

Script: `python scripts/guardiao_checks.py --site <site> --skill vigiar-respostas`

**Por script:**
- [ ] Toda resposta registrada tem status válido
- [ ] Todo descadastro está no `bloqueio.txt`
- [ ] Push enviado para cada resposta positiva de hoje

**Por julgamento (releia as respostas classificadas nesta rodada):**
- [ ] A classificação bate com o texto (ex.: "agora não, talvez no ano que vem" é negativa, não descadastro)
- [ ] Resposta automática de ausência não mudou o status, só adiou
- [ ] Nenhum e-mail foi enviado ou respondido pelo agente
- [ ] Todo rascunho que aparece em "Enviados" mudou de `rascunho-*` para `enviado`, `follow1` ou `follow2`

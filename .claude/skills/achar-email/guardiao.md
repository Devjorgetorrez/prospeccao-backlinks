# Checklist do guardião — achar-email

Script: `python scripts/guardiao_checks.py --site <site> --skill achar-email`

**Por script:**
- [ ] Todos os e-mails da fila têm formato válido
- [ ] E-mail é do domínio do site ou de provedor grátis (Gmail etc.)
- [ ] Nenhuma caixa de notificação, cursos, financeiro, RH, privacidade, no-reply e afins. Caixa de suporte ou ajuda só vale se for o **único** e-mail público do site e estiver com prioridade "baixa" na fila
- [ ] Página de origem anotada em todos
- [ ] Nenhum aprovado ficou sem tentativa (a checagem reprova se sobrar algum)

**Por julgamento (abra 5 linhas de hoje da fila com o leitor da Jina):**
- [ ] O e-mail está mesmo escrito na `pagina_origem`
- [ ] O Gmail aceito estava na página de contato **do próprio site** (não num comentário ou post de terceiro)
- [ ] Abra 3 sites de `contato-manual.csv` pelo HTML direto (`python -c` com `achar_email.ler_direto`) e confirme que não há e-mail escondido; se houver, a falha é do script
- [ ] Os descartes da camada 4 de hoje têm motivo (fora do ar, sem publicação desde…)
- [ ] Taxa de e-mail de hoje entre 25% e 85%. Fora disso, diga a causa provável (leitura bloqueada, sites só com formulário…)

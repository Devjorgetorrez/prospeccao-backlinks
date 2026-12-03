# Checklist do guardião — disparar

Script: `python scripts/guardiao_checks.py --site <site> --skill disparar --lote <id>`

**Por script:**
- [ ] Lote existe no `controle.csv`
- [ ] No máximo 10 sites no lote
- [ ] A caixa do lote está no cadastro
- [ ] Ninguém do `bloqueio.txt` no lote
- [ ] Ninguém que já foi contatado antes
- [ ] Cota da caixa respeitada (aquecimento incluído)
- [ ] Os modelos (disparo, follow1, follow2) sem nenhum endereço de site nem link: o Gmail os reescreve como `google.com/url` ao salvar o rascunho
- [ ] Modelo com a linha "se não tiver interesse, é só responder não"

**Por julgamento:**
- [ ] O modelo do disparo não tem nome de site do destinatário (é o mesmo texto para todos)
- [ ] O modelo segue elogio → sites do aluno com DA → proposta de troca, em texto simples
- [ ] Os e-mails do lote batem com os da `fila.csv`

**Exceção de envio:** liste cada site que deve sair do lote. Esses saem em qualquer rodada, inclusive na 3ª.

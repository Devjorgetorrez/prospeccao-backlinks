---
name: conectar
description: Primeiro passo do agente de prospecção de backlinks. Conduz o aluno, passo a passo, para ligar Ubersuggest (MCP), Jina, Gmail e push, testa cada um e mede a cota e o teto do Ubersuggest da conta dele. Use quando o aluno começar, quando pedir "conectar ferramentas", "configurar o agente", ou quando uma integração parar de funcionar.
---

# Conectar

Uma integração por vez. Explique em linguagem simples, espere o aluno fazer, **teste**, e só então siga. Nunca peça senha no chat.

## 1. Ubersuggest (MCP)
1. Veja se existe uma ferramenta do Ubersuggest disponível (nomes como `backlinks`, `user_limits`, `backlinks_overview`).
2. Se não existir: ensine a conectar o conector do Ubersuggest no Claude (Configurações → Conectores → Ubersuggest → Conectar, entrar com a conta dele). Peça para avisar quando terminar.
3. **Teste e meça:**
   - `user_limits` (grátis): anote `reports.limit` (cota diária) e `reports.used`.
   - `backlinks` num domínio conhecido do nicho com `one_per_domain: true`, `limit: 5`, em `offset` 0, 100, 500 e 800. O maior offset que ainda devolve dados é o **teto de sites por concorrente**.
   - Rode `user_limits` de novo e calcule quanto custou.
4. Defina `uso_max_dia` = 15% da cota diária (mínimo 5). Isso deixa cota para o trabalho normal do aluno.
5. **Avise o aluno**, por exemplo: "Seu plano permite 150 consultas por dia e mostra até 500 sites por concorrente. O agente vai usar no máximo 20 consultas por dia."
6. **Se o MCP não funcionar no plano dele:** `via: "csv"`. Ensine a exportar: Ubersuggest → Backlinks → domínio do concorrente → Exportar CSV, e salvar em `sites/<site>/entrada/`.

## 2. Jina
1. O leitor (`r.jina.ai`) funciona sem chave. Teste: `curl -s "https://r.jina.ai/https://example.com" | head -5`.
2. Para a busca, a chave é grátis: ensine a abrir jina.ai, clicar em "API", copiar a chave que aparece (vem com 10 milhões de tokens).
3. Peça para o aluno **guardar a chave como variável de ambiente** `JINA_API_KEY` (no Windows: Configurações → Sistema → Sobre → Configurações avançadas → Variáveis de ambiente; na VPS: no `~/.bashrc`). Nunca grave a chave em arquivo do projeto.
4. O MCP da Jina já vem configurado no `.mcp.json` da pasta do projeto (só as ferramentas `search_web` e `read_url`; a chave é lida da variável `JINA_API_KEY`, nunca fica no arquivo). Depois de definir a variável, o aluno **abre uma sessão nova** do Claude nesta pasta e aprova o servidor `jina` quando o Claude perguntar. Se o MCP estiver conectado, teste `search_web` com um tema do aluno. Se não, teste:
   `curl -s "https://s.jina.ai/?q=blog+financas" -H "Authorization: Bearer $JINA_API_KEY" | head -20`

## 3. Gmail
1. Veja se as ferramentas do Gmail estão disponíveis (`create_draft`, `search_threads`).
2. Se não: ensine a conectar o conector do Gmail no Claude com a conta **da caixa de envio**.
3. **Teste:** crie um rascunho para o próprio e-mail do aluno, assunto "Teste do agente de backlinks". Peça para ele conferir na pasta Rascunhos e apagar.
3b. **Teste de etiqueta:** crie a etiqueta `Backlinks/teste` (`create_label`) e tente aplicá-la no rascunho de teste (`label_thread`). Funcionou? Apague a etiqueta e anote `etiquetas: true`. Deu "permission"? Anote `etiquetas: false` e diga ao aluno: "O Gmail conectado não deixa o agente etiquetar. Tudo funciona sem etiqueta; se quiser as etiquetas, desconecte e conecte o Gmail de novo aceitando todas as permissões (modificar e-mails / gerenciar etiquetas)." Nunca trave a conexão por isso.
4. Explique as caixas: 1 caixa = até 25 e-mails por dia; para 50, 2 caixas num **domínio secundário** (ex.: `seusite-contato.com.br`), para não arriscar o e-mail principal. Caixa nova começa com 10 por dia.

## 4. Push
1. **No PC:** use `PushNotification` com "Teste do agente de backlinks". Se o resultado disser que não foi enviado porque o aluno está no terminal, está funcionando; explique que o aviso chega no celular quando o Remote Control estiver ligado.
2. **Na VPS:** ensine o ntfy: instalar o app ntfy no celular, inscrever num tópico com nome difícil (ex.: `backlinks-seunome-8f3k2`), e testar:
   `curl -d "Teste do agente de backlinks" https://ntfy.sh/<topico>`

## 5. Guardar
As medições vão para o `config.json` de cada site na skill `cadastrar` (`ubersuggest`, `push`). Enquanto não houver site, anote em `docs/conexoes.md`: data, ferramentas OK, cota, teto, uso_max_dia, canal de push, etiquetas (true/false).

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

---
name: cadastrar
description: Cadastro de um site do aluno no agente de prospecção de backlinks. Faz só 3 perguntas (seu site, sites a raspar, e-mail de envio), preenche o resto sozinha, puxa o DA e quem já linka pelo Ubersuggest, gera os 3 modelos de e-mail para o aluno refinar e salva cadastro.md e config.json em sites/<site>/. Use quando o aluno cadastrar o primeiro site, adicionar outro site ou quiser mudar o cadastro.
---

# Cadastrar

Cria `sites/<site>/` com `cadastro.md` (fonte oficial, legível) e `config.json` (cópia que os scripts leem). Os dois mudam sempre juntos.

**Só 3 perguntas, numa única mensagem** (CLAUDE.md, seção 5). Dê exemplo em cada uma e espere a resposta.

1. **Qual o endereço do seu site?** (ex.: meusite.com.br)
2. **De quais sites você quer que eu prospecte backlinks?** Pode ser 1 ou vários: concorrentes ou referências (ex.: concorrente1.com.br, concorrente2.com.br). Eu pego quem linka para cada um e prospecto esses sites. Você escolhe e avalia.
   → **Não** pergunte segmento nem temas. **Não** recuse nem troque os sites; só se for portal grande (Exame, Globo, UOL) avise em uma linha que rende pouco e siga.
3. **Qual e-mail vai enviar?** (um só; explique depois do resumo que 1 caixa = até 25 por dia, e com 2 caixas chega a 50.)

→ Antes de seguir, abra o site (leitura direta). Não abriu? Peça para conferir o endereço. **Não faça nenhuma outra pergunta**: nome, sobre, troca, destino, rotina e regras têm padrão (abaixo).

## O agente preenche sozinho (padrões)
0. **Nome** na assinatura: do perfil do Gmail ou da parte antes do @. **Sobre:** da home. **Troca:** o próprio site (com DA). **Destino:** a home. **Regras do link:** nenhuma. **Rotina:** rascunhos 08:00, follow-up em 6 dias úteis. **Caixa:** nova até o aluno dizer o contrário. **Bloqueio:** vazio.
1. **DA** de cada site da troca: `backlinks_overview` → `domainAuthority`.
2. **Quem já linka** para o site do aluno: `backlinks` do próprio site, `one_per_domain: true`, paginando até o teto. Salve os domínios em `ja-linkam.txt` (um por linha).
3. **Ubersuggest e push:** copie as medições da skill `conectar` (`docs/conexoes.md`).
4. **Temas e idioma:** leia a home do site do aluno e dos sites para raspar e grave `temas` (3 a 5) no `config.json`; país e idioma pelo site do aluno. Mostre no resumo final. Não pergunte. (`buscas` da Jina só se o aluno pedir a busca extra.)
5. **Caixas:** `inicio_aquecimento` = hoje se nova; `ja_aquecida: true` se usada há meses.
6. **Bloqueio:** `bloqueio.txt` vazio; o aluno só acrescenta se pedir.

## Modelos de e-mail
Gere os 3 modelos de `CLAUDE.md` seção 9 com os dados do cadastro (lista de sites da troca com DA, nome do aluno). Mantenha a estrutura **elogio → sites com DA → proposta de troca**, objetiva.
Mostre ao aluno, aceite os ajustes dele e salve a versão final em `config.json` → `modelos` (`assunto` e `corpo` de `disparo`, `follow1`, `follow2`) e no `cadastro.md`.
Os sites da troca entram nos modelos pelo **nome** (o `<title>` da home, ex.: "Revista de Marketing"), **nunca pelo endereço nem por link**: o Gmail reescreve qualquer endereço como redirecionamento do Google ao salvar o rascunho. Guarde o nome em `sites_troca[].nome` do `config.json`. O disparo **não pode** ter nome de site do destinatário, nem endereço de site, nem link, e deve ter a linha "Se não tiver interesse, é só responder "não"."

## Salvar
1. Pasta: `sites/<dominio>/` (domínio sem `www`). Crie `log/`.
2. `cadastro.md`: a partir de `modelos/cadastro.modelo.md`.
3. `config.json`: no formato de `modelos/config.exemplo.json`.
4. Mostre o resumo final (inclui o que o agente preencheu sozinho: nome, temas, troca, caixa nova, rotina). Só com o "ok" do aluno, que vale como aprovação dos modelos: `aprovado_pelo_aluno: true` e a data no `cadastro.md`.

**Mudança de cadastro depois:** altere `cadastro.md` e `config.json` juntos e peça nova aprovação.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

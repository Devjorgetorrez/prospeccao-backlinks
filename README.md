# Agente de Prospecção de Backlinks

Agente para o Claude Code que acha sites do mesmo nicho, descobre o e-mail de contato, propõe **troca de artigos com link** e avisa quando alguém responde. Nada é enviado sem o aluno: o agente só cria rascunhos no Gmail.

## Como começar
1. Abra esta pasta no Claude Code.
2. Rode `/conectar`: liga Ubersuggest, Jina, Gmail e push, e mede a cota.
3. Rode `/cadastrar`: 3 perguntas (seu site, de quais sites prospectar backlinks, e-mail de envio).
4. Rode `/maestro`: roda a rotina do dia (busca, filtro, e-mail, rascunhos).

## O que você precisa
- Claude Code
- Conta no Ubersuggest (plano que você já tem), conectada como MCP
- Gmail conectado no Claude (para os rascunhos)
- Python 3 (sem dependências extras)
- Jina: o leitor funciona sem chave; a chave grátis só é necessária para a busca por tema (opcional)

## Onde está cada coisa
- `CLAUDE.md`: as regras oficiais do agente. Leia primeiro.
- `.claude/skills/`: as 11 skills (maestro, conectar, cadastrar, buscar-ubersuggest, filtrar, achar-email, disparar, cobrar, vigiar-respostas, relatorio, buscar-google opcional) e a `demonstracao`.
- `.claude/agents/guardiao.md`: o guardião que confere cada etapa.
- `scripts/`: a parte mecânica, em Python.
- `modelos/`: modelos de cadastro e de configuração.
- `sites/`: um site por pasta, criada pelo `/cadastrar`. Fica vazia na entrega e nunca vai para o Git.

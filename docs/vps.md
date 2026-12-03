# Rodar na VPS

O estado de cada site fica em `sites/<site>/`. Para sair do PC e ir para a VPS, copie a pasta do projeto inteira.

## O que muda em relação ao PC

| | PC | VPS |
|---|---|---|
| Comando Python | `python` | `python3` |
| Agendamento | Tarefa agendada do Claude | `cron` chamando o Claude Code pela linha de comando |
| Push | `PushNotification` (canal `claude`) | ntfy (`push.canal: "ntfy"` e `push.ntfy_topico` no `config.json`) |
| Chave da Jina | Variável de ambiente do Windows | `export JINA_API_KEY=...` no `~/.bashrc` |
| Ubersuggest, Jina e Gmail (MCP) | Conectores do Claude | Configurar os MCPs no Claude Code da VPS (`claude mcp add`) |

## Agendamento sugerido (cron)

```
# rotina completa, 08:00 de segunda a sexta
0 8 * * 1-5  cd "/caminho/Prospecção de Backlinks" && claude -p "Rode a skill maestro (rotina completa)." >> cron.log 2>&1
# vigiar respostas a cada 2 horas, das 8h às 20h
0 8-20/2 * * *  cd "/caminho/Prospecção de Backlinks" && claude -p "Rode a skill vigiar-respostas para todos os sites." >> cron.log 2>&1
```

## Pendente de confirmar (CLAUDE.md, seção 12)
- Acesso ao Gmail pela VPS: conector do Claude ou MCP próprio com autorização do Google.
- Permissões do Claude Code em modo não interativo (`claude -p`) para rodar os scripts e as ferramentas sem pedir confirmação.

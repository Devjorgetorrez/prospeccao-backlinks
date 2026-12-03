# Conexões medidas (preenchido pela skill `conectar`)

Este arquivo nasce vazio. A skill `conectar` testa cada ferramenta e grava aqui o que mediu.

| Ferramenta | Situação | Detalhe |
|---|---|---|
| Ubersuggest (MCP) | PENDENTE | cota diária, teto de sites por concorrente e custo por página |
| Jina: leitor | PENDENTE | funciona sem chave |
| Jina: busca (opcional) | PENDENTE | precisa de chave grátis |
| Gmail (MCP) | PENDENTE | conta conectada e se o conector permite etiquetas |
| Push | PENDENTE | canal `claude` (PC) ou ntfy (VPS) |

## Valores para o config.json (depois de medir)
- `ubersuggest`: `{"via": "mcp", "cota_diaria": <medido>, "uso_max_dia": <15% da cota>, "teto_linhas": 1000}`
- `push`: `{"canal": "claude", "ntfy_topico": ""}`

---
name: achar-email
description: Acha o e-mail de contato dos sites aprovados no agente de prospecção de backlinks, lendo o HTML de cada site direto (home, contato, anuncie, sobre, privacidade, sitemap; Jina só como plano B), e faz a camada 4 do filtro (site fora do ar ou sem publicação recente). Use na rotina diária do maestro depois de filtrar, ou quando pedirem "achar os e-mails".
---

# Achar e-mail

Entrada: `aprovados.csv` (só os ainda não processados).
Saída: `fila.csv` (com e-mail), `contato-manual.csv` (só formulário), `descartados.csv` (camada 4).

## Passo a passo
1. **Processe todos os aprovados que ainda não foram processados.** Não existe mais teto de 60: aprovado sem tentativa é e-mail perdido (medido em 03/12/2026: 15 de 45 aprovados de um site de teste nunca tinham sido lidos, e 14 deles tinham e-mail na home ou no contato).
2. Rode:
   `python scripts/achar_email.py --site <site>`
   - **Lê o HTML direto** (grátis, sem chave, 8 sites ao mesmo tempo). A Jina é só o plano B para site que só abre com JavaScript. Chave Jina sem saldo (402) é abandonada sozinha: nunca marca site como "fora do ar" por causa dela.
   - Para cada site: abre a home → descarta se fora do ar (direto **e** pela Jina) ou sem publicação há mais de 6 meses (confere home, /blog/ e feed, inclusive `pubDate`) → procura e-mail na home (inclusive o protegido pelo Cloudflare) → varre contato, fale-conosco, sobre, anuncie, privacidade, termos e o sitemap → aceita e-mail do domínio do site ou Gmail/Outlook do próprio site → recusa financeiro, notificação, RH, privacidade e no-reply. **Objetivo: o melhor contato.** Só se nenhuma página tiver outro e-mail, aceita uma caixa de **suporte ou ajuda** como último recurso, com `prioridade: baixa`.
   - `--manual` reprocessa a lista de contato manual. `--refazer-fora-do-ar` devolve para reavaliação os descartes da camada 4 por "fora do ar" ou "certificado". `--rapido` pula a varredura funda.
3. **Revisão rápida** dos que foram para `contato-manual.csv`: abra 3 com o leitor da Jina. Se achar o e-mail que o script perdeu (ex.: em imagem de texto, no rodapé de outra página), mova a linha para `fila.csv` com `pagina_origem` preenchida.
4. Mostre o resumo (com e-mail, manual, descartados, taxa).

## Regras
- Nunca invente e-mail nem "adivinhe" formato (contato@ sem estar escrito no site).
- E-mail de outro domínio (agência, advogado, quem fez o site) não entra.
- Site só com formulário vai para `contato-manual.csv`; o aluno decide se contata à mão.

## Guardião
Siga `docs/ciclo-guardiao.md`. Checklist em `guardiao.md` desta pasta.

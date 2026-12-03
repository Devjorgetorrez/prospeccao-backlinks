---
name: demonstracao
description: Roda a DEMONSTRAÇÃO completa do agente de prospecção de backlinks com a URL de um site, sem fazer perguntas, do cadastro até o rascunho no Gmail (nada é enviado). Use quando pedirem prospecção de um site e disserem que é demonstração, exemplo ou para o vídeo ("quero prospectar backlinks para o site X, faz uma demonstração"). Sem essas palavras, NÃO use: o caminho normal é cadastrar e maestro.
---

# Demonstração

O pedido de demonstração já autoriza: preencher o cadastro sozinho, dar o cadastro e os modelos como aprovados **só para a demonstração** e criar **um rascunho** no Gmail. Não autoriza enviar nada.

Quem assiste não é técnico. **Não faça perguntas** e não fale em script, JSON ou camada. Antes de cada etapa, diga em uma frase simples o que vai fazer; depois, o resultado em números.

**Na tela:** nas suas mensagens, mascare todo e-mail (`con***@site.com.br`), inclusive o da caixa de envio.

## 0. Conferir antes de começar
1. O endereço do site veio no pedido. Se não veio, peça só ele.
2. `sites/<site>/` já existe? Não misture nem apague: avise e pare.
3. **Jina (opcional):** a busca por tema não é mais obrigatória. Se a chave der 402, siga sem `buscar-google`; o leitor de e-mail não depende da Jina.
4. Para ler sites e buscar, use os scripts do projeto, não os conectores da Jina.
5. Não leia nem use nada da pasta `ensaios/`.

## 1. Cadastro (skill `cadastrar`, sem as rodadas de perguntas)
| Item | Valor |
|---|---|
| Nome na assinatura | um nome fictício (ex.: Ana Souza) |
| Sobre e 3 temas | da home do site |
| País e idioma | BR, pt (outro, se o site for claramente de outro) |
| Sites para raspar | os que a pessoa informou no pedido (obrigatório). Só se não vier nenhum: 2 a 3 do mesmo porte, pelo Ubersuggest |
| Sites da troca | o próprio site do pedido, com o DA medido na hora |
| Página de destino | a home do site |
| Caixa | a conectada na skill `conectar` |
| Resto | padrão do `CLAUDE.md` |
| `modo_teste` | `{"buscas": 5, "sites": 20}` |
| `demonstracao` | "Demonstração de <data>. Só rascunho, nada é enviado." |

`ja-linkam.txt`: na demonstração basta a 1ª página de 100 links. Anote isso no `cadastro.md`.

## 2. Etapas, nesta ordem
`buscar-ubersuggest` → `filtrar` → `achar-email` → `disparar` (`buscar-google` só se a Jina tiver saldo)

Siga o `SKILL.md` de cada uma, com o guardião (`docs/ciclo-guardiao.md`) em primeiro plano. Se o guardião rodar em segundo plano, espere o veredito antes da etapa seguinte. Quando ele reprovar algo, conte em uma frase simples o que ele pegou.

Para ganhar tempo:
- **Ubersuggest:** a 1ª consulta pode voltar vazia; repita uma vez. Peça até 60 linhas por concorrente e use só os concorrentes necessários para cumprir o modo teste e ter o que aprovar.
- **Cota da caixa:** o `controle.py` conta um site por vez. Antes do lote, some os usos de hoje de todos os sites que usam a mesma caixa.

## 3. Final
Mostre uma tabela: sites encontrados, aprovados, com e-mail e no rascunho. Diga, em poucas linhas:
- o rascunho está no Gmail para revisão e nada foi enviado (numa demonstração, **não é para enviar**);
- se os sites da troca forem de outro tema, que numa campanha real a troca é entre sites do mesmo tema;
- o que ficou com ressalva.

Não apague o rascunho nem mova a pasta por conta própria. Quando pedirem a limpeza: apague só o rascunho criado nesta demonstração (confira antes que ainda é rascunho) e mova `sites/<site>/` para `ensaios/<site>-<AAAA-MM-DD-HHMM>/`.

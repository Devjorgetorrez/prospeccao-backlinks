# Agente de Prospecção de Backlinks — padrão oficial

Este arquivo é a regra do agente. Toda skill, guardião e rotina deste projeto segue o que está aqui.
Mudou alguma regra? Atualize este arquivo primeiro, depois o código.

Versão aprovada com o Jorge em 28/10/2026. Revisada em 03/12/2026: a entrada passou a ser a lista de sites que o aluno manda raspar (seção 5), a leitura do Ubersuggest vai até o fim dos dados (seção 3) e o e-mail é lido direto do HTML (seção 7).

---

## 1. O que o agente faz

Raspa os backlinks dos sites que o **aluno escolhe** (concorrentes ou referências), acha o e-mail de contato de cada um, propõe **troca de artigos com link** e avisa quando alguém responde.

- **Público:** alunos, cada um com o próprio negócio, os próprios concorrentes e, às vezes, vários sites.
- **Meta:** **50 e-mails enviados por dia** por site (2 caixas × 25). Não precisa de mais que isso.
- **Custo para o aluno:** Ubersuggest (plano que ele já tem) + Jina (grátis) + domínio secundário e caixas de e-mail.

## 2. Regras que nunca mudam

1. **Nada é enviado sem o aluno.** O agente cria rascunhos no Gmail; o aluno revisa e envia.
2. **Volume saudável:** no máximo 25 e-mails por dia por caixa. Caixa nova começa com 10 por dia e sobe ao longo de 3 a 4 semanas.
3. **Nunca contatar o mesmo site duas vezes** fora das regras de follow-up. Quem pediu para não receber vai para a lista de bloqueio para sempre.
4. **Cada site do aluno roda isolado:** cadastro, concorrentes, caixas, filas e controle próprios.
5. **Tudo o que o agente precisa lembrar fica em arquivo** na pasta do site, nunca só na sessão. Assim roda no PC ou numa VPS.
6. **Guardião em toda etapa.** Nenhuma etapa avança sem passar no checklist (ver seção 7).
7. **Agentes e guardiões rodam sempre em primeiro plano** (`run_in_background: false`). Em rotina agendada, agente em segundo plano faz a execução parar sem voltar.
8. **Nunca usar a cota inteira do Ubersuggest.** Sempre sobra cota para o trabalho normal do aluno.
9. **Integração tem que ser fácil:** o próprio agente conduz o aluno, passo a passo, para conectar cada ferramenta.
10. **Não perguntar o que já está definido.** O agente só pergunta ao aluno o que depende dele (cadastro, aprovação de modelos, revisão de rascunhos). A ordem das etapas, qual fonte roda primeiro e o próximo passo do fluxo são decisão do agente: ele executa e avisa o que fez.

## 3. Ferramentas

| Ferramenta | Para que serve | Regras |
|---|---|---|
| **Ubersuggest (MCP)** | Backlinks dos concorrentes | Plano fixo, sem custo extra. A cota diária volta todo dia. Paginar a lista de um concorrente custa ~1 consulta. **O campo `done: true` não é o fim da lista:** os dados seguem bem além (medido em 03/12/2026: 700 domínios em um concorrente e 650 em outro, com `done: true` desde a 1ª página). A leitura só termina com 3 chamadas vazias seguidas no mesmo offset; a 1ª chamada de cada offset costuma voltar vazia e se repete. O fundo da lista (autoridade baixa) é onde estão os blogs abordáveis. O teto de sites por concorrente muda conforme o plano: o agente mede na conta de cada aluno e avisa. Se o MCP não funcionar no plano do aluno, o caminho é **exportar CSV** e o agente lê o arquivo. |
| **Jina (`mcp.jina.ai`)** | `search_web`: busca por tema (cerca de 10 resultados por busca, medido em 10/11/2026). `read_url`: lê os sites para achar o e-mail. | O leitor funciona **sem chave** (grátis, 20 páginas por minuto). A busca precisa de chave grátis (10 milhões de tokens). |
| **Gmail (MCP)** | Rascunhos, leitura das respostas e, quando a permissão existir, etiquetas | Etiquetas por site, **opcionais**: `Backlinks/<site>/Enviado`, `Backlinks/<site>/Respondeu`. Se o conector não tiver permissão de etiquetar (medido na `conectar`), o agente segue sem etiqueta: o controle de verdade é o `controle.csv` e a identificação é pelo assunto e pelo remetente. |
| **Push** | Avisos ao aluno | Sempre push (não perguntar no cadastro). No PC: notificação do Claude. Na VPS: ntfy ou Telegram. |

**Descartado:**
- **Brevo e qualquer e-mail marketing:** proíbem lista raspada, inclusive no envio pela API. Risco de suspensão.
- **WhatsApp e SMS para alerta:** custo e burocracia.
- **Busca pelo Chrome do aluno:** o Google pede "não sou robô".

## 4. Estrutura de pastas

```
Prospecção de Backlinks/
  CLAUDE.md                ← este arquivo
  .claude/skills/<skill>/  ← SKILL.md (o que fazer) + guardiao.md (checklist do guardião)
  .claude/agents/guardiao.md ← o agente guardião (olhos frescos, só confere)
  scripts/                 ← a parte mecânica, em Python sem dependências
    filtro.py              ← camadas 1 e 2 na chegada, camada 3 aplicada, resumo
    buscar_google.py       ← buscas por tema na Jina + leitura de listas "melhores blogs" + limpeza na fonte (camada 1)
    achar_email.py         ← leitor da Jina (leituras em paralelo com chave) + camada 4
    controle.py            ← cota das caixas, lotes, follow-ups, status
    guardiao_checks.py     ← itens do checklist que dá para medir por script
    notificar.py           ← push (Claude no PC, ntfy na VPS)
    log.py · comum.py
  docs/                    ← ciclo-guardiao.md, vps.md, conexoes.md
  modelos/                 ← cadastro.modelo.md, config.exemplo.json
  sites/
    <dominio-do-site>/
      cadastro.md          ← fonte oficial deste site (seção 5)
      config.json          ← cópia de máquina do cadastro; muda junto com o cadastro.md
      entrada/             ← dados brutos (Ubersuggest, busca, CSV exportado, decisões da camada 3)
      estado-ubersuggest.json ← até onde cada concorrente já foi lido
      candidatos.csv       ← tudo o que as buscas trouxeram, antes do filtro
      descartados.csv      ← o que o filtro eliminou, com camada e motivo
      para-analise.csv     ← passou nas camadas 1 e 2, espera a camada 3
      aprovados.csv        ← passou na camada 3, espera a busca de e-mail
      fila.csv             ← sites aprovados, com e-mail, esperando disparo
      contato-manual.csv   ← sites aprovados sem e-mail (só formulário)
      controle.csv         ← histórico de cada site contatado
      ja-linkam.txt        ← quem já linka para o site do aluno
      bloqueio.txt         ← nunca contatar
      log/                 ← resultado de cada rodada e de cada guardião
```

Comando Python: `python` no Windows, `python3` na VPS. Sempre rodar a partir da pasta do projeto: `python scripts/<script>.py ...`.

**`controle.csv`, colunas mínimas:** domínio · origem (ubersuggest | busca) · e-mail · caixa que enviou · status · data do disparo · data do follow-up 1 · data do follow-up 2 · data da resposta · observação.

**Status possíveis:** `na-fila` · `rascunho-disparo` · `enviado` · `rascunho-follow1` · `follow1` · `rascunho-follow2` · `follow2` · `respondeu-positivo` · `respondeu-negativo` · `ausente` · `devolvido` · `descadastro` · `encerrado-sem-resposta`.

## 5. Cadastro (`cadastro.md` de cada site)

Feito pela skill `cadastrar`. **Uma única rodada, 3 perguntas, todas obrigatórias** (decisão do Jorge, 03/12/2026):

1. ★ **Qual o endereço do seu site?**
2. ★ **De quais sites você quer que eu prospecte backlinks?** (1 ou mais; concorrentes ou referências. O aluno escolhe e avalia: o agente não recusa nem troca. Só avisa, em uma linha, se for portal grande.)
3. ★ **Qual e-mail vai enviar?** (um só; o agente explica depois que 1 caixa = até 25 por dia e que com 2 caixas chega a 50.)

Mais nada é perguntado. Ao responder, a prospecção já roda.

**O agente preenche sozinho (e mostra no resumo, para o aluno só corrigir se quiser):**
- Nome na assinatura: do perfil do Gmail ou da parte antes do @; sobre o site: da home.
- Temas, país e idioma: das homes do aluno e dos sites a raspar (padrão BR, pt).
- Sites oferecidos na troca: o próprio site, com o DA medido (Ubersuggest). Página de destino: a home. Regras do link: nenhuma.
- Caixa: nova (10 por dia, sobe em 3 a 4 semanas) até o aluno dizer que já é aquecida.
- Rotina: rascunhos às 08:00, follow-up em 6 dias úteis (modelos da seção 9), ninguém bloqueado.
- Quem já linka para o site do aluno, para não contatar.
- Cota diária e teto de sites por concorrente da conta do aluno, e quanto da cota o agente pode usar.

**Depois das perguntas:**
1. O agente gera os 3 modelos de e-mail (seção 9) com os dados do cadastro.
2. O aluno revisa e refina.
3. A versão aprovada fica salva no `cadastro.md` e vira o padrão oficial daquele site.
4. O agente mostra o resumo, o aluno aprova, e o fluxo começa.

**Vários sites:** para cada site novo, o aluno roda o cadastro de novo e nasce uma nova pasta em `sites/`.

## 6. Skills

São 11: 1 maestro + 10 que fazem o trabalho. Cada uma faz **uma coisa só** e tem um guardião.

| # | Skill | O que faz | Quando roda |
|---|---|---|---|
| — | `maestro` | Lê o `cadastro.md` de cada site e chama as skills na ordem | Todo dia |
| 0 | `conectar` | Conduz o aluno para ligar Ubersuggest, Jina, Gmail e push, e testa cada um. Mede a cota e o teto do Ubersuggest. | Uma vez |
| 1 | `cadastrar` | Faz 3 perguntas (seu site, sites a raspar, e-mail de envio), preenche o resto sozinha, gera os modelos de e-mail e salva o `cadastro.md` | Uma vez por site |
| 2 | `buscar-google` | **Opcional.** Pesquisa temas na Jina para achar blogs extras. Só roda se o `config.json` tiver `buscas` e a chave da Jina tiver saldo | Quando houver `buscas` |
| 3 | `buscar-ubersuggest` | **Fonte principal.** Pega os sites que linkam para cada site que o aluno mandou raspar, até o fim dos dados | Todo dia |
| 4 | `filtrar` | Elimina spam (coluna), link que não existe, país errado, governo e universidade (seção 8) | Todo dia |
| 5 | `achar-email` | Abre cada site aprovado e acha o e-mail de contato | Todo dia |
| 6 | `disparar` | Monta o primeiro e-mail em cópia oculta, em lotes de 10, como rascunho | Todo dia |
| 7 | `cobrar` | Monta o follow-up individual para quem não respondeu | Todo dia |
| 8 | `vigiar-respostas` | Lê o Gmail, classifica as respostas, atualiza o controle e manda push | A cada 2 horas |
| 9 | `relatorio` | Manda por push o resumo do dia | Fim do dia |

**Caminho de um site:**
```
sites que o aluno mandou raspar
   └→ buscar-ubersuggest ─┐
 buscar-google (opcional)─┴→ filtrar → achar-email → disparar → (espera) → cobrar
                                                       ↘
                                             vigiar-respostas → push
```

**Ordem das fontes (fixa, sem perguntar ao aluno):** `buscar-ubersuggest` sobre os sites do aluno é a fonte principal e sempre roda. `buscar-google` só entra se houver `buscas` no config e a Jina tiver saldo. Depois seguem `filtrar` e `achar-email`.

**Modo teste:** o `config.json` pode ter `modo_teste: {"buscas": N, "sites": N}`. Com ele, o guardião de `buscar-google` e `buscar-ubersuggest` cobra esses números no lugar dos mínimos normais (10 buscas e 30 sites; 100 domínios). Serve para demonstração e primeiros testes; remova a chave para voltar ao normal.

**Modo demonstração (skill `demonstracao`):** só quando o pedido disser que é demonstração ("faz uma demonstração", "é para o vídeo"). O agente preenche o cadastro sozinho, sem as perguntas, usa o modo teste, roda até o rascunho e **nunca envia**. O `config.json` fica com a chave `demonstracao`, e o `maestro` pula esse site. Sem a palavra demonstração, o cadastro segue normal, com as perguntas. Passo a passo na própria skill, que não conta entre as 11.

**Rendimento esperado por dia** (por site do aluno): ~2 sites raspados no Ubersuggest (lidos até o fim) alimentam os 50 envios com folga.

## 7. Guardiões

### Regra das 3 rodadas
```
skill entrega → guardião confere o checklist
   passou → próxima etapa
   falhou → volta para a skill dizendo o que corrigir (máximo 3 rodadas)
   3ª falha → segue como "aprovado com ressalva" + push avisando qual item falhou
```

**Exceção nas etapas de envio (`disparar` e `cobrar`):** o que falhou **não sai**. O site com problema é retirado do lote, o resto segue, e o aluno recebe o aviso. Nunca vai e-mail para site bloqueado nem acima da cota.

Todo resultado de guardião fica registrado em `log/guardiao.log`. O passo a passo do ciclo está em `docs/ciclo-guardiao.md`.

Nas etapas de envio, o guardião roda **antes** de o rascunho nascer no Gmail: o lote é registrado no `controle.csv`, o guardião confere, os sites reprovados saem (`controle.py desfazer`) e só então o rascunho é criado.

### Checklist de cada guardião

| Skill | O guardião só deixa passar se… |
|---|---|
| `conectar` | Ubersuggest, Jina, Gmail e push responderam a um teste real · a cota e o teto do Ubersuggest foram medidos e informados ao aluno |
| `cadastrar` | As perguntas ★ estão preenchidas · o site abre · 1 ou mais sites para raspar (o aluno escolhe e avalia; portal grande só gera aviso) · as páginas de destino existem · o DA de cada site oferecido foi registrado · o aluno aprovou os modelos e o resumo |
| `buscar-ubersuggest` | Leu cada site até o fim dos dados (nunca parou em `done: true`; "esgotado" só após 3 chamadas vazias seguidas) · trouxe 100 ou mais domínios (ou o site esgotou) · nenhum repetido · tirou quem já linka para o site do aluno · ficou dentro da parte da cota liberada |
| `buscar-google` (só se rodou) | Fez 10 ou mais buscas · trouxe 30 ou mais sites únicos · todos no país e idioma do cadastro |
| `filtrar` | Nenhum site com nota de spam 31 ou mais passou · nenhum governo, universidade, rede social ou bloqueado passou · cada descarte tem motivo anotado · a taxa de aprovação ficou entre 5% e 60% |
| `achar-email` | O e-mail tem formato válido · é do domínio do site (ou Gmail que está na página de contato do próprio site) · a página de origem foi anotada · é o **melhor contato** achado (parceria, comercial, editorial, contato); **caixa de suporte ou ajuda só se não houver nenhum outro e-mail público do site**, e então entra com prioridade baixa; nunca financeiro, notificação, RH, privacidade ou no-reply · a leitura abriu o HTML direto (a Jina é só plano B; chave sem saldo nunca derruba a leitura) · todo aprovado foi tentado, nenhum ficou sem processar · sites sem e-mail foram para `contato-manual.csv` |
| `disparar` | No máximo 10 por lote · no "Para" vai o e-mail do aluno · o texto não tem nome de site do destinatário e **nenhum endereço de site nem link** (o Gmail os reescreve como redirecionamento do Google) · depois de criado, o rascunho é **lido de volta** e não tem `google.com/url` · tem a linha "se não tiver interesse, responda não" · o total cabe na cota da caixa (aquecimento incluído) · ninguém já contatado ou bloqueado |
| `cobrar` | Segue as 10 regras de follow-up (seção 9) · cita um post do site que existe de verdade · sai da mesma caixa do disparo · no máximo 2 por site |
| `vigiar-respostas` | Toda resposta classificada (positiva, negativa, ausência, devolvido, descadastro) · status atualizado no `controle.csv` · push enviado para cada resposta positiva |
| `relatorio` | Os números do dia batem com o `controle.csv` (encontrados, enviados, respondidos) · o resumo saiu por push |

## 8. Filtro em 4 camadas (skill `filtrar`)

O MCP do Ubersuggest **não filtra spam na consulta**, mas cada linha chega com `spam_score` (0 a 100). O filtro roda **no instante em que os dados chegam, antes de salvar**.

| Camada | O que elimina | Como |
|---|---|---|
| **1. Na consulta** | Repetidos | Pede um link por domínio (`one_per_domain: true`), ordenado por autoridade |
| **2. Na chegada** | `spam_score` 31 ou mais (só a coluna de spam do Ubersuggest) · link que não existe mais (`date_lost` preenchido) · país diferente do cadastro (TLD de outro país) · título em outro idioma · `.gov`, `.edu`, `.jus`, `.mil`, `.leg` · redes sociais, lojas de app, encurtadores · site do próprio aluno, já linka, lista de bloqueio · temas proibidos do cadastro (se houver) | Regras fixas, automáticas. **Não existe mais filtro de PBN por título/endereço nem corte por "última visita"** (decisão do Jorge, 03/12/2026): o agente não consegue julgar PBN de fora e o corte derrubava 70% dos domínios. O resto entra. |
| **3. Análise do Claude** | Só o que for claramente empresa grande ou institucional, lendo a home. **Não descarta por "parece PBN" nem por diretório de links**; na dúvida, aprova. Se a lista for grande, aprova tudo o que passou na camada 2 e deixa a camada 4 decidir | O Claude lê título e endereço do que sobrou, em lote, e classifica: blog ou portal independente, ou descarte |
| **4. Visita** (na `achar-email`) | Site fora do ar · sem publicação nos últimos 6 meses · idioma diferente do cadastro | A Jina abre a página |

- **Limpeza na fonte (busca por tema):** antes de gravar o bruto, o `buscar_google.py` tira lixo (redes sociais, CDN, páginas de privacidade), site de outro país e site que não é português. Todo site fora do `.br` tem a home conferida pela Jina (português, sem sinal de Portugal). O que sai vai para `descartados.csv` com camada 1.
- **Tema pela home:** na camada 3, o site só é aprovado depois de ler a home e conferir o tema contra o site do aluno e os sites que ele mandou raspar (mesmo nicho dos dois); o motivo grava o tema, o número de domínios e o DA. Decisão errada se corrige com `filtro.py revisar`.
- **Blog independente não é empresa:** o corte de 1.000 domínios vale para empresa com blog corporativo; blog de pessoa ou comunidade não é cortado por ele. Marca pessoal que vende palestra, curso ou mentoria conta como empresa.
- **Nofollow não elimina**, só baixa a prioridade.
- **PBN não é critério de descarte** (Jorge, 03/12/2026): o agente não lê PBN de fora. Vale só a coluna de spam.
- **Concorrente certo é o que mais rende:** portal grande (Exame, Globo, Sebrae) recebe link de governo, universidade e spam. Na simulação com administradores.com.br, só 12 de 100 domínios eram abordáveis.

## 9. Envio

### Primeiro disparo (cópia oculta)
- Lotes de **até 10** destinatários.
- No "Para" vai o e-mail do próprio aluno; os sites vão só em cópia oculta.
- Texto genérico, sem nome de site, em texto simples, no máximo 1 link.
- Cada destinatário conta na cota diária da caixa.
- Vira rascunho; o aluno revisa e envia.

### Follow-up: as 10 regras
1. Só recebe quem estava no disparo e não respondeu.
2. O 1º follow-up sai X dias úteis depois do disparo (o aluno define; padrão 6).
3. No máximo 2 follow-ups. O 2º sai 8 dias úteis depois do 1º.
4. Depois do 2º sem resposta: `encerrado-sem-resposta`, nunca mais contatar.
5. Um e-mail por site, com o nome do site e 1 linha sobre um post dele.
6. Sai sempre da mesma caixa do disparo.
7. Para na hora se o site respondeu (mesmo "não"), se o e-mail voltou ou se pediu para não receber (vai para `bloqueio.txt`).
8. Resposta automática de ausência: adia para depois da data de volta.
9. Na cota do dia, follow-ups saem primeiro e novos lotes depois.
10. Todo follow-up vira rascunho para o aluno revisar.

### Volume e aquecimento
| | Mês 1 | Mês 2 em diante |
|---|---|---|
| Por caixa | 10 por dia, subindo | 25 por dia |
| 2 caixas | ~20 por dia | **50 por dia** |

Divisão típica dos 50: ~15 a 20 follow-ups + ~30 a 35 do primeiro disparo.

### Modelos de e-mail (padrão aprovado)

A estrutura é fixa: **elogio → sites do aluno com DA → proposta de troca de artigos**. O texto é objetivo e direto. O aluno pode refinar no cadastro; a versão dele vira o padrão do site. Colchetes são preenchidos pelo agente.

**O texto não leva endereço de site** (nem `exemplo.com.br`, nem link): o Gmail reescreve qualquer endereço como link de redirecionamento do Google (`google.com/url?q=...`) ao salvar o rascunho, mesmo com HTML e link direto, e não há como evitar por esse conector (medido em 18/11/2026 nos 5 primeiros rascunhos). Os sites do aluno entram pelo **nome** (ex.: "Revista de Marketing"), com o DA. O nome vem do `<title>` da home do site, e o `config.json` guarda o endereço e o nome (`sites_troca[].nome`).

**1. Primeiro disparo (cópia oculta)**
```
Assunto: Proposta de troca de artigos

Olá, tudo bem?

Gostei muito do conteúdo do seu site e acho que temos público em comum.

Tenho estes sites e posso abrir espaço para um artigo seu, com link para o seu site:

- [nome do site 1]: DA [xx]
- [nome do site 2]: DA [xx]
- [nome do site 3]: DA [xx]

Em troca, publico um artigo no seu site, com link para um dos meus.

Topa? Se sim, me responda e alinhamos os temas.

Abraço,
[nome]

Se não tiver interesse, é só responder "não".
```

**2. Follow-up 1 (individual)**
```
Assunto: Re: Proposta de troca de artigos, [nome do site]

Olá, pessoal do [nome do site]!

Vi o artigo "[título de um post do site]". Muito bom.

Retomando: abro espaço para um artigo seu no [nome do site 1] (DA [xx]) ou nos outros sites, e você publica um nosso no [nome do site].

Fechamos?

[nome]
```

**3. Follow-up 2 (individual, último contato)**
```
Assunto: Re: Proposta de troca de artigos, [nome do site]

Olá! Último contato.

A proposta segue de pé: um artigo seu num site nosso (até DA [maior DA]) e um nosso no [nome do site].

Se fizer sentido agora ou mais para frente, é só responder.

[nome]
```

**Atenção:** o Google considera troca de links **em excesso** um esquema de links. Trocar só com sites do mesmo tema e em volume moderado.

## 10. Alerta de resposta (skill `vigiar-respostas`)

```
a cada 2h → busca no Gmail pelo assunto ("Proposta de troca de artigos") e pelo remetente; não depende de etiqueta
  → identifica quem respondeu pelo remetente (funciona também na cópia oculta)
  → ignora resposta automática e e-mail devolvido (só atualiza o status)
  → se o Gmail permitir etiquetar: troca a etiqueta para Backlinks/<site>/Respondeu (opcional)
  → atualiza o controle.csv
  → push: "Respondeu: <site> — <resumo da resposta>"
```

O agente nunca responde sozinho. No máximo, deixa um rascunho de resposta para o aluno revisar.

## 11. Onde roda: PC ou VPS

| | Computador do aluno | VPS |
|---|---|---|
| Quando roda | Só com o computador ligado | 24 horas |
| Agendamento | Tarefa agendada do Claude | cron rodando o Claude Code pela linha de comando |
| Gmail | Conector do Claude | Acesso próprio ao Gmail (autorização do Google), a confirmar |
| Push | Notificação do Claude | ntfy ou Telegram |

Regra: o estado fica nos arquivos de `sites/<site>/`. Para trocar de PC para VPS, basta copiar a pasta.

## 12. Pendências

- [ ] Testar numa conta básica do Ubersuggest: o MCP funciona? Qual o teto de sites por concorrente? Quanto gasta da cota?
- [ ] Confirmar o acesso ao Gmail e o push quando o agente roda na VPS.
- [ ] Busca da Jina (opcional): precisa de chave grátis em jina.ai.
- [ ] 2 caixas de envio: cada caixa precisa da sua conta Gmail conectada (o rascunho nasce na conta conectada). Confirmar como conectar as duas.
- [ ] Rodar o fluxo completo de ponta a ponta com o primeiro site real do aluno.

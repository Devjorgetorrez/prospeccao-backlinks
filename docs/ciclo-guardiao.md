# Ciclo do guardião (vale para toda skill)

Regra do CLAUDE.md, seção 7. Toda skill termina assim:

```
1. A skill entrega.
2. Chama o agente `guardiao` (Agent, subagent_type "guardiao", run_in_background: false)
   com: site, skill, rodada, lote (se houver) e um resumo do que fez.
3. VEREDITO: PASSOU → registra e devolve "PASSOU" para quem chamou.
4. VEREDITO: FALHOU →
     rodada 1 ou 2: corrige exatamente o que está em CORRIGIR e volta ao passo 2 com rodada+1.
     rodada 3: segue como "APROVADO COM RESSALVA" e manda push:
        python scripts/notificar.py --site <site> --mensagem "<skill>: aprovado com ressalva — <falha principal>"
```

**Exceção de envio (`disparar` e `cobrar`):** o que o guardião mandou tirar do lote **sai do lote** em qualquer rodada, inclusive na 3ª. Nunca vai e-mail para bloqueado, já contatado ou acima da cota.

**Push no PC:** se `notificar.py` devolver `ENVIAR_PUSH_CLAUDE`, use a ferramenta `PushNotification` com aquela mensagem (status `proactive`).

**Nunca** chame o guardião em segundo plano: em rotina agendada a execução para sem voltar.

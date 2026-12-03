"""Envia o push para o aluno (CLAUDE.md, seção 3).

Uso:
  python scripts/notificar.py --site meusite.com.br --mensagem "Respondeu: blog.com.br — topou a troca"

Canal definido no config.json do site, em push.canal:
  "claude" → imprime ENVIAR_PUSH_CLAUDE; quem chamou usa a ferramenta PushNotification (PC).
  "ntfy"   → publica em https://ntfy.sh/<push.ntfy_topico> (VPS).
Toda notificação fica registrada em log/notificacoes.log.
"""
import argparse
import urllib.request

from comum import carregar_config, registrar_log, saida


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--site", required=True)
    p.add_argument("--mensagem", required=True)
    a = p.parse_args()
    cfg = carregar_config(a.site)
    push = cfg.get("push", {})
    msg = f"[{cfg['site']}] {a.mensagem}"[:200]
    registrar_log(a.site, "notificacoes.log", msg)

    if push.get("canal") == "ntfy" and push.get("ntfy_topico"):
        req = urllib.request.Request(f"https://ntfy.sh/{push['ntfy_topico']}",
                                     data=msg.encode("utf-8"), method="POST",
                                     headers={"Title": "Prospeccao de backlinks"})
        try:
            urllib.request.urlopen(req, timeout=20).read()
            saida({"canal": "ntfy", "enviado": True})
        except Exception as e:
            saida({"canal": "ntfy", "enviado": False, "erro": str(e)})
        return
    saida({"canal": "claude", "ENVIAR_PUSH_CLAUDE": msg})


if __name__ == "__main__":
    main()

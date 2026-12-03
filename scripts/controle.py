"""Controle da fila, da cota das caixas e do status de cada site contatado.

Uso:
  python scripts/controle.py cota          --site meusite.com.br
  python scripts/controle.py proximo-lote  --site meusite.com.br --caixa a@x.com [--n 10]
  python scripts/controle.py registrar-lote --site meusite.com.br --caixa a@x.com --lote L1 --dominios a.com,b.com
  python scripts/controle.py follow-ups    --site meusite.com.br
  python scripts/controle.py marcar        --site meusite.com.br --dominio a.com --status follow1 [--obs ...] [--adiar-ate 2026-11-10]
  python scripts/controle.py desfazer      --site meusite.com.br --dominio a.com [--obs ...] [--bloquear]
  python scripts/controle.py por-email    --site meusite.com.br --email contato@a.com
  python scripts/controle.py resumo        --site meusite.com.br [--data 2026-10-28]
"""
import argparse

from comum import (STATUS_FINAIS, anexar_lista, carregar_config, dias_uteis_entre, erro,
                   escrever_csv, hoje, iso, ler_csv, ler_data, ler_lista, normalizar_dominio,
                   registrar_log, saida)

LIMITE_CAIXA = 25            # CLAUDE.md, regra 2
LOTE_MAX = 10                # CLAUDE.md, seção 9
RAMPA = [10, 15, 20, 25]     # aquecimento: limite por semana desde o início

STATUS_VALIDOS = {"na-fila", "rascunho-disparo", "enviado", "rascunho-follow1", "follow1",
                  "rascunho-follow2", "follow2", "respondeu-positivo", "respondeu-negativo",
                  "ausente", "devolvido", "descadastro", "encerrado-sem-resposta"}

CAMPO_DATA = {"rascunho-disparo": "data_rascunho", "enviado": "data_disparo",
              "rascunho-follow1": "data_rascunho", "follow1": "data_follow1",
              "rascunho-follow2": "data_rascunho", "follow2": "data_follow2",
              "respondeu-positivo": "data_resposta", "respondeu-negativo": "data_resposta",
              "ausente": "data_resposta", "devolvido": "data_resposta", "descadastro": "data_resposta"}


def limite_caixa(caixa):
    if caixa.get("ja_aquecida"):
        return LIMITE_CAIXA
    inicio = ler_data(caixa.get("inicio_aquecimento")) or hoje()
    semana = max(0, (hoje() - inicio).days // 7)
    return min(RAMPA[min(semana, len(RAMPA) - 1)], LIMITE_CAIXA)


def usados_hoje(controle, email_caixa):
    """Cada destinatário de rascunho criado hoje conta na cota (disparo e follow-up)."""
    return sum(1 for l in controle if l["caixa"] == email_caixa and l["data_rascunho"] == iso(hoje()))


def cotas(site):
    cfg = carregar_config(site)
    controle = ler_csv(site, "controle.csv")
    res = []
    for c in cfg.get("caixas", []):
        lim, uso = limite_caixa(c), usados_hoje(controle, c["email"])
        res.append({"caixa": c["email"], "limite_hoje": lim, "usados_hoje": uso,
                    "livre": max(0, lim - uso)})
    return res


def cmd_cota(a):
    saida({"data": iso(hoje()), "caixas": cotas(a.site)})


def cmd_proximo_lote(a):
    livre = next((c["livre"] for c in cotas(a.site) if c["caixa"] == a.caixa), None)
    if livre is None:
        erro(f"Caixa {a.caixa} não está no config.json deste site.")
    n = min(a.n, LOTE_MAX, livre)
    contatados = {l["dominio"] for l in ler_csv(a.site, "controle.csv")}
    bloqueio = ler_lista(a.site, "bloqueio.txt")
    emails_usados = {l["email"] for l in ler_csv(a.site, "controle.csv")}
    fila = [f for f in ler_csv(a.site, "fila.csv")
            if f["dominio"] not in contatados and f["dominio"] not in bloqueio
            and f["email"] not in emails_usados]
    fila.sort(key=lambda f: f.get("prioridade") == "baixa")
    lote = fila[:n]
    saida({"caixa": a.caixa, "livre_na_caixa": livre, "tamanho_lote": len(lote),
           "restam_na_fila": len(fila) - len(lote),
           "sites": [{"dominio": f["dominio"], "email": f["email"], "origem": f["origem"]} for f in lote]})


def cmd_registrar_lote(a):
    fila = {f["dominio"]: f for f in ler_csv(a.site, "fila.csv")}
    controle = ler_csv(a.site, "controle.csv")
    ja = {l["dominio"] for l in controle}
    novos = []
    for d in [normalizar_dominio(x) for x in a.dominios.split(",") if x.strip()]:
        if d in ja or d not in fila:
            continue
        novos.append({"dominio": d, "origem": fila[d]["origem"], "email": fila[d]["email"],
                      "caixa": a.caixa, "status": "rascunho-disparo", "lote": a.lote,
                      "data_rascunho": iso(hoje())})
    escrever_csv(a.site, "controle.csv", controle + novos)
    registrar_log(a.site, "envio.log", f"lote {a.lote} ({a.caixa}): {len(novos)} sites")
    saida({"registrados": len(novos), "lote": a.lote})


def cmd_follow_ups(a):
    cfg = carregar_config(a.site)
    fu = cfg.get("follow_up", {})
    d1, d2 = int(fu.get("dias_1", 6)), int(fu.get("dias_2", 8))
    nomes = {f["dominio"]: f.get("nome_site", "") for f in ler_csv(a.site, "fila.csv")}
    devidos, encerrar = [], []
    for l in ler_csv(a.site, "controle.csv"):
        adiar = ler_data(l.get("adiar_ate"))
        if l["status"] in STATUS_FINAIS or (adiar and adiar > hoje()):
            continue
        base = {"dominio": l["dominio"], "email": l["email"], "caixa": l["caixa"],
                "nome_site": nomes.get(l["dominio"], "")}
        if l["status"] in ("enviado", "ausente") and dias_uteis_entre(ler_data(l["data_disparo"]), hoje()) >= d1:
            devidos.append({**base, "qual": "follow1"})
        elif l["status"] == "follow1" and dias_uteis_entre(ler_data(l["data_follow1"]), hoje()) >= d2:
            devidos.append({**base, "qual": "follow2"})
        elif l["status"] == "follow2" and dias_uteis_entre(ler_data(l["data_follow2"]), hoje()) >= d2:
            encerrar.append(l["dominio"])
    saida({"follow_ups_devidos": devidos, "encerrar_sem_resposta": encerrar})


def cmd_marcar(a):
    if a.status not in STATUS_VALIDOS:
        erro(f"Status inválido: {a.status}. Válidos: {sorted(STATUS_VALIDOS)}")
    d = normalizar_dominio(a.dominio)
    controle = ler_csv(a.site, "controle.csv")
    alvo = next((l for l in controle if l["dominio"] == d), None)
    if not alvo:
        erro(f"{d} não está no controle.csv.")
    mudou = alvo["status"] != a.status
    alvo["status"] = a.status
    campo = CAMPO_DATA.get(a.status)
    if campo and (mudou or a.data):        # mesmo status (ex.: só adiar): não mexe na data
        alvo[campo] = a.data or iso(hoje())
    if a.adiar_ate:
        alvo["adiar_ate"] = a.adiar_ate
    if a.obs:
        alvo["observacao"] = (alvo.get("observacao", "") + " | " + a.obs).strip(" |")
    escrever_csv(a.site, "controle.csv", controle)
    if a.status == "descadastro":
        anexar_lista(a.site, "bloqueio.txt", [d])
    registrar_log(a.site, "status.log", f"{d} -> {a.status} {a.obs or ''}")
    saida({"dominio": d, "status": a.status})


def cmd_desfazer(a):
    """Tira um site de um rascunho que ainda não foi criado no Gmail (guardião mandou tirar)."""
    d = normalizar_dominio(a.dominio)
    controle = ler_csv(a.site, "controle.csv")
    alvo = next((l for l in controle if l["dominio"] == d), None)
    anterior = {"rascunho-follow1": "enviado", "rascunho-follow2": "follow1"}
    if not alvo or not alvo["status"].startswith("rascunho-"):
        erro(f"{d} não está em rascunho.")
    if alvo["status"] == "rascunho-disparo":
        controle.remove(alvo)                 # volta a ser só um item da fila
    else:
        alvo["status"] = anterior[alvo["status"]]
        alvo["data_rascunho"] = ""
    if a.obs:
        alvo["observacao"] = (alvo.get("observacao", "") + " | " + a.obs).strip(" |")
    escrever_csv(a.site, "controle.csv", controle)
    if a.bloquear:
        anexar_lista(a.site, "bloqueio.txt", [d])
    registrar_log(a.site, "status.log", f"{d} desfeito: {a.obs or ''}")
    saida({"dominio": d, "desfeito": True, "bloqueado": bool(a.bloquear)})


def cmd_por_email(a):
    e = a.email.lower().strip()
    dom = normalizar_dominio(e.split("@")[-1])
    for l in ler_csv(a.site, "controle.csv"):
        if l["email"].lower() == e or l["dominio"] == dom:
            saida(l)
            return
    saida({})


def cmd_resumo(a):
    dia = a.data or iso(hoje())
    controle = ler_csv(a.site, "controle.csv")
    contagem = {}
    for l in controle:
        contagem[l["status"]] = contagem.get(l["status"], 0) + 1
    saida({
        "data": dia,
        "encontrados_hoje": sum(1 for l in ler_csv(a.site, "fila.csv") if l["data"] == dia),
        "rascunhos_hoje": sum(1 for l in controle if l["data_rascunho"] == dia),
        "enviados_hoje": sum(1 for l in controle if dia in (l["data_disparo"], l["data_follow1"], l["data_follow2"])),
        "respostas_hoje": sum(1 for l in controle if l["data_resposta"] == dia),
        "positivas_hoje": sum(1 for l in controle if l["data_resposta"] == dia and l["status"] == "respondeu-positivo"),
        "na_fila": len({f["dominio"] for f in ler_csv(a.site, "fila.csv")} - {l["dominio"] for l in controle}),
        "contato_manual_total": len(ler_csv(a.site, "contato-manual.csv")),
        "status_total": contagem,
        "cota": cotas(a.site),
    })


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for nome in ("cota", "follow-ups", "resumo", "proximo-lote", "registrar-lote", "marcar",
                 "desfazer", "por-email"):
        s = sub.add_parser(nome)
        s.add_argument("--site", required=True)
        if nome == "resumo":
            s.add_argument("--data")
        if nome in ("proximo-lote", "registrar-lote"):
            s.add_argument("--caixa", required=True)
        if nome == "proximo-lote":
            s.add_argument("--n", type=int, default=LOTE_MAX)
        if nome == "registrar-lote":
            s.add_argument("--lote", required=True)
            s.add_argument("--dominios", required=True)
        if nome == "marcar":
            s.add_argument("--dominio", required=True)
            s.add_argument("--status", required=True)
            s.add_argument("--data")
            s.add_argument("--obs")
            s.add_argument("--adiar-ate", dest="adiar_ate")
        if nome == "desfazer":
            s.add_argument("--dominio", required=True)
            s.add_argument("--obs")
            s.add_argument("--bloquear", action="store_true")
        if nome == "por-email":
            s.add_argument("--email", required=True)
    a = p.parse_args()
    {"cota": cmd_cota, "proximo-lote": cmd_proximo_lote, "registrar-lote": cmd_registrar_lote,
     "follow-ups": cmd_follow_ups, "marcar": cmd_marcar, "desfazer": cmd_desfazer,
     "por-email": cmd_por_email,
     "resumo": cmd_resumo}[a.cmd](a)

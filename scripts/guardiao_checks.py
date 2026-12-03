"""Itens do checklist que dá para medir por script (CLAUDE.md, seção 7).

O agente guardião roda isto e completa com os itens que pedem julgamento.

Uso:
  python scripts/guardiao_checks.py --site meusite.com.br --skill filtrar
  python scripts/guardiao_checks.py --site meusite.com.br --skill disparar --lote L20261028-1

Skills com checagem por script: cadastrar, buscar-ubersuggest, buscar-google, filtrar,
achar-email, disparar, cobrar, vigiar-respostas, relatorio.
"""
import argparse
import os
import re

from comum import (EMAIL_RE, carregar_config, hoje, iso, ler_csv, ler_lista, normalizar_dominio,
                   pasta_site, saida)
from filtro import GENERICOS, PADROES_PBN, PLATAFORMAS, SPAM_LIMITE, TLD_INSTITUCIONAL

OBRIGATORIOS = ["nome", "site", "sobre", "pais", "idioma",
                "concorrentes", "sites_troca", "paginas_destino", "caixas"]
PORTAIS_GRANDES = {"globo.com", "uol.com.br", "exame.com", "infomoney.com.br", "terra.com.br",
                   "estadao.com.br", "folha.uol.com.br", "sebrae.com.br", "abril.com.br",
                   "r7.com", "ig.com.br", "cnnbrasil.com.br", "g1.globo.com", "tecmundo.com.br"}


def item(nome, ok, detalhe=""):
    return {"item": nome, "ok": bool(ok), "detalhe": detalhe}


def hoje_iso():
    return iso(hoje())


def check_cadastrar(site, _):
    cfg = carregar_config(site)
    faltando = [c for c in OBRIGATORIOS if not cfg.get(c)]
    conc = [normalizar_dominio(c) for c in cfg.get("concorrentes", [])]
    grandes = [c for c in conc if c in PORTAIS_GRANDES or any(c.endswith("." + p) for p in PORTAIS_GRANDES)]
    sem_da = [s["dominio"] for s in cfg.get("sites_troca", []) if not s.get("da")]
    modelos = all(k in cfg.get("modelos", {}) for k in ("disparo", "follow1", "follow2"))
    return [
        item("perguntas obrigatórias preenchidas", not faltando, f"faltando: {faltando}" if faltando else ""),
        item("1 ou mais sites para raspar (o aluno escolheu e é quem avalia)", len(conc) >= 1, f"{len(conc)} sites"),
        item("aviso (não reprova): portal grande rende pouco", True, f"portais na lista: {grandes}" if grandes else ""),
        item("DA registrado para cada site da troca", not sem_da, f"sem DA: {sem_da}" if sem_da else ""),
        item("3 modelos de e-mail salvos", modelos),
        item("aluno aprovou modelos e resumo", cfg.get("aprovado_pelo_aluno") is True),
        item("cadastro.md existe", os.path.exists(os.path.join(pasta_site(site), "cadastro.md"))),
    ]


def novos_de_hoje(site, origem):
    return [c for c in ler_csv(site, "candidatos.csv") if c["data_entrada"] == hoje_iso() and c["origem"] == origem]


def check_buscar(site, origem, minimo):
    novos = novos_de_hoje(site, origem)
    doms = [c["dominio"] for c in novos]
    ja_linkam = ler_lista(site, "ja-linkam.txt")
    return [
        item(f"trouxe {minimo} ou mais domínios novos hoje", len(doms) >= minimo, f"{len(doms)} domínios"),
        item("nenhum domínio repetido", len(doms) == len(set(doms))),
        item("lista de quem já linka existe", os.path.exists(os.path.join(pasta_site(site), "ja-linkam.txt")),
             f"{len(ja_linkam)} domínios na lista"),
    ]


def check_buscar_ubersuggest(site, _):
    cfg = carregar_config(site)
    uso = cfg.get("ubersuggest", {})
    log = os.path.join(pasta_site(site), "log", "ubersuggest.log")
    consultas = 0
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            consultas = sum(1 for l in f if l.startswith(f"[{hoje_iso()}") and "consulta" in l)
    limite = int(uso.get("uso_max_dia", 20))
    minimo = int((cfg.get("modo_teste") or {}).get("sites", 100))
    return check_buscar(site, "ubersuggest", minimo) + [
        item("ficou dentro da cota liberada", consultas <= limite, f"{consultas} de {limite} consultas"),
    ]


def check_buscar_google(site, _):
    cfg = carregar_config(site)
    novos = novos_de_hoje(site, "busca")
    pais = cfg.get("pais", "BR").lower()
    # site de outro país que o filtro já descartou por país é o filtro funcionando; só conta o que ficou no fluxo
    desc_pais = {d["dominio"] for d in ler_csv(site, "descartados.csv") if d["motivo"].startswith("site de outro pa")}
    fora = [c["dominio"] for c in novos
            if len(c["host"].rsplit(".", 1)[-1]) == 2 and c["host"].rsplit(".", 1)[-1] != pais
            and c["host"].rsplit(".", 1)[-1] not in GENERICOS and c["dominio"] not in desc_pais]
    log = os.path.join(pasta_site(site), "log", "busca.log")
    buscas = 0
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            buscas = sum(1 for l in f if l.startswith(f"[{hoje_iso()}") and "busca:" in l)
    teste = cfg.get("modo_teste") or {}
    min_buscas = int(teste.get("buscas", 10))
    min_sites = int(teste.get("sites", 30))
    return [
        item(f"{min_buscas} ou mais buscas feitas", buscas >= min_buscas, f"{buscas} buscas"),
        item(f"{min_sites} ou mais sites únicos", len({c['dominio'] for c in novos}) >= min_sites, f"{len(novos)} sites"),
        item("nenhum site de outro país", not fora, f"fora: {fora[:10]}" if fora else ""),
    ]


def check_filtrar(site, _):
    aprov = ler_csv(site, "aprovados.csv")
    cand = {c["dominio"]: c for c in ler_csv(site, "candidatos.csv")}
    bloqueio = ler_lista(site, "bloqueio.txt")
    spam, inst, plat, pbn, bloq = [], [], [], [], []
    for a in aprov:
        c = cand.get(a["dominio"], {})
        if c.get("spam_score") not in (None, "") and int(c["spam_score"]) >= SPAM_LIMITE:
            spam.append(a["dominio"])
        if TLD_INSTITUCIONAL.search(a["host"]):
            inst.append(a["dominio"])
        if a["dominio"] in PLATAFORMAS:
            plat.append(a["dominio"])
        if PADROES_PBN.search(c.get("titulo", "")) or PADROES_PBN.search(c.get("url_origem", "")):
            pbn.append(a["dominio"])
        if a["dominio"] in bloqueio:
            bloq.append(a["dominio"])
    desc = ler_csv(site, "descartados.csv")
    sem_motivo = [d["dominio"] for d in desc if not d["motivo"].strip()]
    analisados = len(aprov) + sum(1 for d in desc if d["camada"] in ("2", "3"))
    taxa = round(100 * len(aprov) / analisados, 1) if analisados else 0
    return [
        item("nenhum aprovado com spam 31 ou mais", not spam, str(spam)),
        item("nenhum governo, universidade ou justiça aprovado", not inst, str(inst)),
        item("nenhuma plataforma ou rede social aprovada", not plat, str(plat)),
        item("nenhum bloqueado aprovado", not bloq, str(bloq)),
        item("todo descarte tem motivo", not sem_motivo, str(sem_motivo[:10])),
        item("taxa de aprovação de 5% ou mais (o filtro não pode ser agressivo: só spam, link morto e país)", taxa >= 5 if analisados >= 20 else True,
             f"{taxa}% de {analisados}" + ("" if analisados >= 20 else " (amostra pequena, não avaliado)")),
        item("nada pendente na camada 3", not ler_csv(site, "para-analise.csv")),
    ]


def check_achar_email(site, _):
    from achar_email import CAIXA_PROIBIDA, PROVEDORES_GRATIS, SUPORTE_OK
    fila = ler_csv(site, "fila.csv")
    invalidos, outro_dom, proibidos, sem_origem = [], [], [], []
    for f in fila:
        e = f["email"].lower()
        if not EMAIL_RE.fullmatch(e):
            invalidos.append(e)
            continue
        local, _, dom = e.partition("@")
        if normalizar_dominio(dom) != f["dominio"] and dom not in PROVEDORES_GRATIS:
            outro_dom.append(e)
        # suporte/ajuda só vale como último recurso, e então a linha da fila tem prioridade "baixa"
        if CAIXA_PROIBIDA.match(local) and not (SUPORTE_OK.match(local) and f.get("prioridade") == "baixa"):
            proibidos.append(e)
        if not f["pagina_origem"]:
            sem_origem.append(f["dominio"])
    aprov = {a["dominio"] for a in ler_csv(site, "aprovados.csv")}
    destinos = {x["dominio"] for n in ("fila.csv", "contato-manual.csv") for x in ler_csv(site, n)}
    destinos |= {d["dominio"] for d in ler_csv(site, "descartados.csv") if d["camada"] == "4"}
    return [
        item("todos os e-mails têm formato válido", not invalidos, str(invalidos)),
        item("e-mail é do domínio do site ou Gmail da página de contato", not outro_dom, str(outro_dom)),
        item("nenhuma caixa proibida (suporte só como último recurso, com prioridade baixa)", not proibidos, str(proibidos)),
        item("página de origem anotada", not sem_origem, str(sem_origem)),
        item("todo aprovado tem destino (fila, manual ou descarte): nenhum fica sem tentativa",
             not (aprov - destinos), f"{len(aprov - destinos)} aprovados nunca processados: {sorted(aprov - destinos)[:10]}"),
    ]


def check_disparar(site, lote):
    cfg = carregar_config(site)
    controle = ler_csv(site, "controle.csv")
    do_lote = [l for l in controle if l["lote"] == lote]
    bloqueio = ler_lista(site, "bloqueio.txt")
    caixas = {c["email"] for c in cfg.get("caixas", [])}
    repetidos = [d for d in {l["dominio"] for l in do_lote} if sum(1 for l in controle if l["dominio"] == d) > 1]
    from controle import cotas
    estouro = [c for c in cotas(site) if c["usados_hoje"] > c["limite_hoje"]]
    m = cfg.get("modelos", {}).get("disparo", {})
    modelo = m.get("corpo", "") if isinstance(m, dict) else str(m)
    todos = " ".join((cfg.get("modelos", {}).get(k) or {}).get("corpo", "") for k in ("disparo", "follow1", "follow2"))
    links = len(re.findall(r"https?://", todos))
    enderecos = sorted(set(re.findall(r"(?i)\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|app|io|co|br)\b", todos)))
    return [
        item("lote encontrado no controle", bool(do_lote), f"lote {lote}: {len(do_lote)} sites"),
        item("no máximo 10 por lote", len(do_lote) <= 10, str(len(do_lote))),
        item("caixa do lote está no cadastro", all(l["caixa"] in caixas for l in do_lote)),
        item("ninguém bloqueado no lote", not [l for l in do_lote if l["dominio"] in bloqueio]),
        item("ninguém contatado antes", not repetidos, str(repetidos)),
        item("cota da caixa respeitada (aquecimento incluído)", not estouro, str(estouro)),
        item("modelos sem endereço de site nem link (o Gmail os reescreve como google.com/url)",
             links == 0 and not enderecos, f"{links} links; endereços no texto: {enderecos}"),
        item("modelo tem a linha de 'não tenho interesse'", '"não"' in modelo or "responder não" in modelo.lower()),
    ]


def check_cobrar(site, _):
    controle = ler_csv(site, "controle.csv")
    finais = {"respondeu-positivo", "respondeu-negativo", "devolvido", "descadastro", "encerrado-sem-resposta"}
    errados = [l["dominio"] for l in controle
               if l["data_rascunho"] == hoje_iso() and l["status"].startswith("rascunho-follow")
               and (l["data_resposta"] or l["status"] in finais)]
    from controle import cotas
    estouro = [c for c in cotas(site) if c["usados_hoje"] > c["limite_hoje"]]
    return [
        item("nenhum follow-up para quem já respondeu", not errados, str(errados)),
        item("cota da caixa respeitada", not estouro, str(estouro)),
    ]


def check_vigiar(site, _):
    controle = ler_csv(site, "controle.csv")
    sem_status = [l["dominio"] for l in controle if l["data_resposta"] and l["status"] not in
                  {"respondeu-positivo", "respondeu-negativo", "ausente", "devolvido", "descadastro",
                   "enviado", "follow1", "follow2"}]
    bloqueio = ler_lista(site, "bloqueio.txt")
    descad = [l["dominio"] for l in controle if l["status"] == "descadastro" and l["dominio"] not in bloqueio]
    positivas = [l["dominio"] for l in controle if l["status"] == "respondeu-positivo" and l["data_resposta"] == hoje_iso()]
    log = os.path.join(pasta_site(site), "log", "notificacoes.log")
    avisados = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
    sem_push = [d for d in positivas if d not in avisados]
    return [
        item("toda resposta tem status", not sem_status, str(sem_status)),
        item("todo descadastro está no bloqueio", not descad, str(descad)),
        item("push enviado para cada resposta positiva de hoje", not sem_push, str(sem_push)),
    ]


def check_relatorio(site, _):
    log = os.path.join(pasta_site(site), "log", "notificacoes.log")
    texto = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
    return [item("resumo do dia saiu por push",
                 any(l.startswith(f"[{hoje_iso()}") and "Resumo" in l for l in texto.splitlines()))]


CHECKS = {"cadastrar": check_cadastrar, "buscar-ubersuggest": check_buscar_ubersuggest,
          "buscar-google": check_buscar_google, "filtrar": check_filtrar,
          "achar-email": check_achar_email, "disparar": check_disparar, "cobrar": check_cobrar,
          "vigiar-respostas": check_vigiar, "relatorio": check_relatorio}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--site", required=True)
    p.add_argument("--skill", required=True, choices=sorted(CHECKS))
    p.add_argument("--lote", default="")
    a = p.parse_args()
    itens = CHECKS[a.skill](a.site, a.lote)
    saida({"skill": a.skill, "passou": all(i["ok"] for i in itens),
           "falhas": [i for i in itens if not i["ok"]], "itens": itens})

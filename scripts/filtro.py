"""Filtro em camadas (CLAUDE.md, seção 8).

Uso:
  python scripts/filtro.py entrada --site meusite.com.br --origem ubersuggest --arquivo bruto.json
  python scripts/filtro.py camada3 --site meusite.com.br --arquivo classificacao.json
  python scripts/filtro.py resumo  --site meusite.com.br

`entrada` aplica as camadas 1 e 2 assim que os dados chegam e grava:
  candidatos.csv (tudo o que é novo), descartados.csv (com motivo), para-analise.csv (o que sobrou).
`camada3` recebe a decisão do Claude sobre o para-analise.csv e grava aprovados.csv.
"""
import argparse
import csv
import json
import re

from comum import (anexar_csv, carregar_config, escrever_csv, host_de, hoje, iso,
                   ja_vistos, ler_csv, ler_data, ler_lista, normalizar_dominio, registrar_log,
                   saida)

SPAM_LIMITE = 31          # amarelo para cima
DIAS_SEM_VISITA = 365

TLD_INSTITUCIONAL = re.compile(r"(^|\.)(gov|edu|jus|mil|leg|mp|ac)(\.[a-z]{2})?$")

PLATAFORMAS = {
    "wikipedia.org", "wikinews.org", "wikimedia.org", "facebook.com", "instagram.com",
    "twitter.com", "x.com", "linkedin.com", "youtube.com", "tiktok.com", "pinterest.com",
    "reddit.com", "github.com", "apple.com", "google.com", "goo.gl", "bit.ly", "buff.ly",
    "ht.ly", "t.co", "tinyurl.com", "ow.ly", "appbrain.com", "amazon.com", "amazon.com.br",
    "mercadolivre.com.br", "archive.org", "scielo.br", "scielo.cl", "elsevier.es",
    "crunchbase.com", "craft.co", "theorg.com", "leadiq.com", "comparably.com",
    "startupranking.com", "technofizi.net", "list.show", "rentry.co", "itsmyurls.com",
    "linktr.ee", "transistor.fm", "connpass.com", "mindomo.com", "catarse.me",
    "ggpht.com", "ytimg.com", "imagedelivery.net", "onetrust.com", "semfraude.online",
    "spotify.com", "openai.com", "claude.ai", "perplexity.ai", "trustpilot.com", "scribd.com",
}

PADROES_PBN = re.compile(
    r"\bpbn\b|guest ?post|website ?list|web ?site ?list|sites? like|similar sites|"
    r"boost your google|link ?building|buy backlinks|domain ?list|free website list|"
    r"top ?web ?director|directory of link|/all/\d+/\d+\.html|-k\.html$",
    re.I,
)
PAGINA_INSTITUCIONAL = re.compile(
    r"privacy|privacidade|prefer[eê]ncias do titular|ouvidoria|denuncie|portal do titular", re.I)
# Subdomínio gerado em massa: letras seguidas de 4+ dígitos (ex.: holdensjxlx123.dbblog.net)
SUBDOMINIO_GERADO = re.compile(r"^[a-z-]+\d{4,}\.")
ESCRITA_ESTRANGEIRA = re.compile(r"[Ѐ-ӿ؀-ۿ฀-๿぀-ヿ一-鿿가-힯]")

GENERICOS = {"com", "net", "org", "info", "blog", "io", "co", "me", "site", "online", "app",
             "news", "tv", "digital", "club", "pro", "biz", "xyz", "top", "dev", "page", "vc"}


def ler_entrada(caminho):
    if caminho.lower().endswith(".csv"):
        with open(caminho, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    if isinstance(dados, dict):
        dados = dados.get("backlinks") or dados.get("results") or dados.get("data") or []
    return dados


def campo(linha, *nomes):
    """Aceita o formato do MCP, do CSV exportado do Ubersuggest e da busca da Jina."""
    chaves = {k.lower().strip(): v for k, v in linha.items()}
    for n in nomes:
        v = chaves.get(n.lower())
        if v not in (None, ""):
            return v
    return ""


def normalizar_linha(linha, origem):
    url = campo(linha, "url_from", "source url", "source_url", "url de origem", "url", "link")
    spam = campo(linha, "spam_score", "spam score", "spam")
    try:
        spam = int(float(str(spam).replace("%", ""))) if spam != "" else None
    except ValueError:
        spam = None
    nofollow = str(campo(linha, "nofollow", "no follow")).lower() in ("true", "1", "sim", "yes")
    tipo = str(campo(linha, "link type", "tipo")).lower()
    if "nofollow" in tipo:
        nofollow = True
    host = host_de(url)
    return {
        "dominio": normalizar_dominio(url),
        "host": host,
        "origem": origem,
        "url_origem": url,
        "titulo": str(campo(linha, "title", "page title", "título", "titulo"))[:200],
        "spam_score": "" if spam is None else spam,
        "nofollow": "sim" if nofollow else "nao",
        "autoridade": campo(linha, "domain_inlink_rank", "domain authority", "da", "domain score"),
        "ultima_visita": campo(linha, "last_visited", "last seen", "última visita"),
        "link_perdido": str(campo(linha, "date_lost", "lost date", "data perdida") or ""),
        "data_entrada": iso(hoje()),
    }


def motivo_camada2(c, cfg, bloqueio, ja_linkam):
    dom, host, titulo, url = c["dominio"], c["host"], c["titulo"], c["url_origem"].lower()
    if not dom or "." not in dom:
        return "endereço inválido"
    if dom == normalizar_dominio(cfg["site"]) or dom in {normalizar_dominio(s["dominio"]) for s in cfg.get("sites_troca", [])}:
        return "é um site do próprio aluno"
    if dom in bloqueio:
        return "lista de bloqueio"
    if dom in ja_linkam:
        return "já linka para o site do aluno"
    if c.get("link_perdido"):
        return f"o link não existe mais (perdido em {c['link_perdido']})"
    if c["spam_score"] != "" and int(c["spam_score"]) >= SPAM_LIMITE:
        return f"spam_score {c['spam_score']} (amarelo ou vermelho)"
    if TLD_INSTITUCIONAL.search(host):
        return "governo, universidade ou justiça"
    if dom in PLATAFORMAS or any(host.endswith("." + p) for p in PLATAFORMAS):
        return "plataforma, rede social, encurtador ou diretório"
    if ESCRITA_ESTRANGEIRA.search(titulo):
        return "título em outro idioma"
    tld = host.rsplit(".", 1)[-1]
    pais = cfg.get("pais", "BR").lower()
    if len(tld) == 2 and tld != pais and tld not in GENERICOS:
        return f"site de outro país (.{tld})"
    texto = f"{titulo} {url}".lower()
    for tema in cfg.get("temas_proibidos", []):
        if tema.strip() and re.search(r"\b" + re.escape(tema.strip().lower()) + r"\b", texto):
            return f"tema proibido: {tema}"
    return ""


def cmd_entrada(a):
    cfg = carregar_config(a.site)
    bruto = ler_entrada(a.arquivo)
    bloqueio = ler_lista(a.site, "bloqueio.txt")
    ja_linkam = ler_lista(a.site, "ja-linkam.txt")
    vistos = ja_vistos(a.site)

    novos, descartes, analise, repetidos = [], [], [], 0
    for linha in bruto:
        c = normalizar_linha(linha, a.origem)
        if not c["dominio"] or c["dominio"] in vistos:   # camada 1: um por domínio, sem repetir histórico
            repetidos += 1
            continue
        vistos.add(c["dominio"])
        novos.append(c)
        motivo = motivo_camada2(c, cfg, bloqueio, ja_linkam)
        if motivo:
            descartes.append({"dominio": c["dominio"], "origem": a.origem, "camada": 2,
                              "motivo": motivo, "data": iso(hoje())})
        else:
            analise.append(c)

    anexar_csv(a.site, "candidatos.csv", novos)
    anexar_csv(a.site, "descartados.csv", descartes)
    anexar_csv(a.site, "para-analise.csv", analise)
    resumo = {"recebidos": len(bruto), "repetidos_ou_ja_vistos": repetidos, "novos": len(novos),
              "descartados_camada2": len(descartes), "para_analise_camada3": len(analise)}
    registrar_log(a.site, "filtro.log", f"entrada {a.origem}: {json.dumps(resumo, ensure_ascii=False)}")
    saida(resumo)


def cmd_camada3(a):
    with open(a.arquivo, encoding="utf-8") as f:
        decisoes = {normalizar_dominio(k): v for k, v in json.load(f).items()}
    pendentes = ler_csv(a.site, "para-analise.csv")
    aprovados, descartes, restantes = [], [], []
    for c in pendentes:
        d = decisoes.get(c["dominio"])
        if not d:
            restantes.append(c)
            continue
        if d.get("decisao") == "aprovar":
            prioridade = "baixa" if c.get("nofollow") == "sim" else "normal"
            aprovados.append({"dominio": c["dominio"], "host": c["host"], "origem": c["origem"],
                              "titulo": c["titulo"], "prioridade": prioridade, "data": iso(hoje())})
        else:
            descartes.append({"dominio": c["dominio"], "origem": c["origem"], "camada": 3,
                              "motivo": d.get("motivo") or "descartado na análise", "data": iso(hoje())})
    sem_motivo = [x["dominio"] for x in descartes if x["motivo"] == "descartado na análise"]
    anexar_csv(a.site, "aprovados.csv", aprovados)
    anexar_csv(a.site, "descartados.csv", descartes)
    escrever_csv(a.site, "para-analise.csv", restantes)
    resumo = {"aprovados": len(aprovados), "descartados_camada3": len(descartes),
              "sem_decisao": len(restantes), "descartes_sem_motivo": sem_motivo}
    registrar_log(a.site, "filtro.log", f"camada3: {json.dumps(resumo, ensure_ascii=False)}")
    saida(resumo)


def cmd_revisar(a):
    """Reclassifica sites já decididos na camada 3 (nova decisão do Claude, depois de conferir o site)."""
    with open(a.arquivo, encoding="utf-8") as f:
        decisoes = {normalizar_dominio(k): v for k, v in json.load(f).items()}
    em_uso = {l["dominio"] for n in ("fila.csv", "controle.csv") for l in ler_csv(a.site, n)}
    recusados = [d for d in decisoes if d in em_uso]          # já têm e-mail na fila ou foram contatados
    decisoes = {d: v for d, v in decisoes.items() if d not in em_uso}
    cand = {c["dominio"]: c for c in ler_csv(a.site, "candidatos.csv")}
    aprov = [r for r in ler_csv(a.site, "aprovados.csv") if r["dominio"] not in decisoes]
    desc = [r for r in ler_csv(a.site, "descartados.csv") if not (r["dominio"] in decisoes and r["camada"] == "3")]
    a_mais, d_mais = [], []
    for d, v in decisoes.items():
        c = cand.get(d, {})
        if v.get("decisao") == "aprovar":
            a_mais.append({"dominio": d, "host": c.get("host", d), "origem": c.get("origem", ""),
                           "titulo": c.get("titulo", ""), "data": iso(hoje()),
                           "prioridade": "baixa" if c.get("nofollow") == "sim" else "normal"})
        else:
            d_mais.append({"dominio": d, "origem": c.get("origem", ""), "camada": 3,
                           "motivo": v.get("motivo") or "descartado na revisão", "data": iso(hoje())})
    escrever_csv(a.site, "aprovados.csv", aprov + a_mais)
    escrever_csv(a.site, "descartados.csv", desc + d_mais)
    resumo = {"aprovados_na_revisao": len(a_mais), "descartados_na_revisao": len(d_mais), "recusados_ja_em_uso": recusados}
    registrar_log(a.site, "filtro.log", f"revisar: {json.dumps(resumo, ensure_ascii=False)}")
    saida(resumo)


def cmd_resumo(a):
    cand = ler_csv(a.site, "candidatos.csv")
    desc = ler_csv(a.site, "descartados.csv")
    aprov = ler_csv(a.site, "aprovados.csv")
    motivos = {}
    for d in desc:
        chave = d["motivo"].split(" (")[0].split(":")[0]
        motivos[chave] = motivos.get(chave, 0) + 1
    taxa = round(100 * len(aprov) / len(cand), 1) if cand else 0
    saida({"candidatos": len(cand), "descartados": len(desc), "aprovados": len(aprov),
           "pendentes_camada3": len(ler_csv(a.site, "para-analise.csv")),
           "taxa_aprovacao_pct": taxa, "motivos": dict(sorted(motivos.items(), key=lambda x: -x[1]))})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("entrada")
    e.add_argument("--site", required=True)
    e.add_argument("--origem", required=True, choices=["ubersuggest", "busca"])
    e.add_argument("--arquivo", required=True)
    c3 = sub.add_parser("camada3")
    c3.add_argument("--site", required=True)
    c3.add_argument("--arquivo", required=True)
    rv = sub.add_parser("revisar")
    rv.add_argument("--site", required=True)
    rv.add_argument("--arquivo", required=True)
    r = sub.add_parser("resumo")
    r.add_argument("--site", required=True)
    a = p.parse_args()
    {"entrada": cmd_entrada, "camada3": cmd_camada3, "revisar": cmd_revisar, "resumo": cmd_resumo}[a.cmd](a)

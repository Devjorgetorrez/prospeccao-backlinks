"""Busca por tema na Jina (skill buscar-google).

Uso:
  python scripts/buscar_google.py --site meusite.com.br [--n 10] [--listas 2]

1. Escolhe as N buscas menos usadas do config.json (conta em log/busca.log).
2. Roda cada busca no s.jina.ai (cerca de 10 resultados por busca, em português).
3. Nas buscas do tipo "melhores blogs...", lê as páginas de lista e pega os blogs citados nelas.
4. Salva o bruto em entrada/busca-<data>-<hora>.json e passa pelas camadas 1 e 2 (filtro.py entrada).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from comum import (anexar_csv, carregar_config, chave_jina, hoje, host_de, iso, normalizar_dominio,
                   pasta_site, registrar_log, saida)
from filtro import GENERICOS

CHAVE = chave_jina()
AQUI = os.path.dirname(os.path.abspath(__file__))
TIPO_LISTA = re.compile(r"melhores blogs|lista de blogs|blogs sobre|blogs de|top \d+ blogs", re.I)
TITULO_LISTA = re.compile(r"melhores|\d+ blogs|lista|top|principais|blogs", re.I)
IGNORAR = {"google.com", "gstatic.com", "facebook.com", "instagram.com", "twitter.com", "x.com",
           "youtube.com", "linkedin.com", "pinterest.com", "whatsapp.com", "wa.me", "t.me",
           "apple.com", "play.google.com", "tiktok.com", "wikipedia.org", "bit.ly", "goo.gl",
           "amazon.com", "amazon.com.br", "jina.ai", "reddit.com", "ggpht.com", "ytimg.com",
           "imagedelivery.net", "onetrust.com", "semfraude.online", "spotify.com", "openai.com",
           "claude.ai", "perplexity.ai", "trustpilot.com", "scribd.com"}
PAGINA_NAO_BLOG = re.compile(r"privacy|privacidade|prefer[eê]ncias do titular|ouvidoria|denuncie", re.I)
EN_PALAVRAS = set("the and of to your you our we with for how is are from this that best free get why "
                  "what will can about more their they have has was were been into out all".split())
PT_PALAVRAS = set("de do da dos das para como que em um uma os as com no na nos nas não nao seu sua "
                  "seus suas mais melhor melhores sobre você voce e é pelo pela ou ao aos já".split())
ES_PALAVRAS = set("el los las una unos unas del con pero también más está nuestros nuestras su sus muy cómo".split())
PAIS_ESTRANGEIRO = re.compile(r"\bportugal\b|/pt-pt\b|\bpt-pt\b|\bangola\b|\bmoçambique\b|\bmocambique\b", re.I)


def get(url, extra=None, timeout=90):
    h = {"User-Agent": "prospeccao-backlinks/1.0"}
    if CHAVE:
        h["Authorization"] = f"Bearer {CHAVE}"
    h.update(extra or {})
    req = urllib.request.Request(url, headers=h)
    for tentativa in range(2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            if e.code == 429 and tentativa == 0:
                time.sleep(20)
                continue
            return ""
        except Exception:
            return ""
    return ""


def buscas_do_dia(site, cfg, n):
    uso = {}
    log = os.path.join(pasta_site(site), "log", "busca.log")
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            for l in f:
                m = re.search(r"busca: (.+?) \(\d+ resultados\)", l)
                if m:
                    uso[m.group(1)] = uso.get(m.group(1), 0) + 1
    ordem = sorted(enumerate(cfg["buscas"]), key=lambda x: (uso.get(x[1], 0), x[0]))
    return [q for _, q in ordem[:n]]


def pesquisar(q):
    txt = get("https://s.jina.ai/?q=" + urllib.parse.quote(q),
              {"Accept": "application/json", "X-Locale": "pt-BR", "X-Respond-With": "no-content"})
    try:
        return [{"url": x.get("url", ""), "title": x.get("title", "")} for x in json.loads(txt).get("data", [])]
    except Exception:
        return []


def blogs_da_lista(url):
    """Lê uma página de lista e devolve os sites externos citados nela."""
    txt = get("https://r.jina.ai/" + url, {"X-With-Links-Summary": "all"}, timeout=120)
    origem = normalizar_dominio(url)
    achados, vistos = [], set()
    for ancora, link in re.findall(r"\[([^\]]{2,80})\]\((https?://[^)\s\"]+)", txt):
        dom = normalizar_dominio(link)
        if (not dom or dom == origem or dom in vistos or dom in IGNORAR
                or any(host_de(link).endswith(i) for i in IGNORAR) or link.lower().endswith(".pdf")):
            continue
        vistos.add(dom)
        achados.append({"url": f"https://{host_de(link)}/", "title": ancora.strip()})
    return achados[:80]


def host_ignorado(url):
    h = host_de(url)
    return any(h == i or h.endswith("." + i) for i in IGNORAR)


def idioma(texto):
    """'en' ou 'outro' = não serve; 'pt' = português; '?' = não dá para saber só pelo texto."""
    if re.search(r"[Ѐ-ӿ؀-ۿ฀-๿぀-ヿ一-鿿가-힯]", texto):
        return "outro"
    texto = re.sub(r"[\w-]+(?:\.[\w-]+)+", " ", texto)       # nomes de site (allbusiness.com) não são palavras
    toks = re.findall(r"[a-zà-ÿ']+", texto.lower())
    en = sum(t in EN_PALAVRAS for t in toks)
    es = sum(t in ES_PALAVRAS for t in toks)
    pt = sum(t in PT_PALAVRAS for t in toks)
    if en >= 2 and en > pt:
        return "en"
    if es >= 2 and es > pt:
        return "es"
    return "pt" if pt >= 1 else "?"


def veredito_home(r, meta):
    """Site fora do .br: só segue se a home confirma português e nenhum sinal de outro país."""
    if not meta:
        return "não confirmado: a home não abriu para checar idioma e país"
    if PAIS_ESTRANGEIRO.search(f"{meta} {r['url']}"):
        return "site de outro país (Portugal ou outro, pela home)"
    if idioma(meta) != "pt":
        return "idioma diferente do cadastro (não é português, pela home)"
    return ""


def metadados(host):
    """Título e descrição da home, só o necessário para saber o idioma (leitor da Jina em JSON, com seletor)."""
    txt = get(f"https://r.jina.ai/https://{host}/",
              {"Accept": "application/json", "X-Target-Selector": "title,meta[name=description]"}, timeout=60)
    try:
        d = json.loads(txt)["data"]
        return f"{d.get('title', '')} {d.get('description', '')} {str(d.get('content', ''))[:300]}".strip()
    except Exception:
        return ""


def limpar(itens, pais):
    """Tira do bruto, antes de gravar: lixo, outro país e site em outro idioma."""
    mantidos, removidos, pendentes = [], [], []
    for r in itens:
        host, dom = host_de(r["url"]), normalizar_dominio(r["url"])
        tld = host.rsplit(".", 1)[-1]
        if host_ignorado(r["url"]) or PAGINA_NAO_BLOG.search(f"{r['title']} {r['url']}"):
            removidos.append((dom, "lixo: rede social, CDN, privacidade ou ouvidoria"))
        elif len(tld) == 2 and tld != pais and tld not in GENERICOS:
            removidos.append((dom, f"site de outro país (.{tld})"))
        else:
            lang = idioma(r["title"])
            if lang in ("en", "es", "outro"):
                removidos.append((dom, "idioma diferente do cadastro (inglês, espanhol ou outro)"))
            elif tld != pais:
                pendentes.append(r)               # fora do .br: a home confirma idioma e país
            else:
                mantidos.append(r)
    if pendentes:
        with ThreadPoolExecutor(max_workers=6) as ex:
            metas = list(ex.map(lambda r: metadados(host_de(r["url"])), pendentes))
        for r, m in zip(pendentes, metas):
            motivo = veredito_home(r, m)
            if motivo:
                removidos.append((normalizar_dominio(r["url"]), motivo))
            else:
                mantidos.append(r)
    return mantidos, removidos


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--site", required=True)
    p.add_argument("--n", type=int, default=0)
    p.add_argument("--listas", type=int, default=2, help="páginas de lista lidas por busca do tipo lista")
    a = p.parse_args()
    cfg = carregar_config(a.site)
    if not CHAVE:
        print(json.dumps({"erro": "JINA_API_KEY não encontrada. Rode a skill conectar."}, ensure_ascii=False))
        sys.exit(1)

    n = a.n or (cfg.get("modo_teste") or {}).get("buscas") or 10
    queries = buscas_do_dia(a.site, cfg, n)
    bruto, por_busca, listas_lidas = [], {}, []
    for q in queries:
        res = pesquisar(q)
        registrar_log(a.site, "busca.log", f"busca: {q} ({len(res)} resultados)")
        por_busca[q] = len(res)
        bruto += res
        if TIPO_LISTA.search(q):
            lidas = 0
            for r in res:
                if lidas >= a.listas:
                    break
                if (TITULO_LISTA.search(r["title"]) and r["url"].startswith("http")
                        and not host_ignorado(r["url"])):
                    blogs = blogs_da_lista(r["url"])
                    registrar_log(a.site, "busca.log", f"lista: {r['url']} ({len(blogs)} blogs citados)")
                    listas_lidas.append({"url": r["url"], "blogs": len(blogs)})
                    bruto += blogs
                    lidas += 1

    # um por domínio no bruto
    unico, vistos = [], set()
    for r in bruto:
        d = normalizar_dominio(r["url"])
        if d and d not in vistos:
            vistos.add(d)
            unico.append(r)

    unico, removidos = limpar(unico, cfg.get("pais", "BR").lower())
    anexar_csv(a.site, "descartados.csv",
               [{"dominio": d, "origem": "busca", "camada": 1, "motivo": m, "data": iso(hoje())}
                for d, m in removidos])
    registrar_log(a.site, "busca.log", f"fonte: {len(removidos)} removidos antes do filtro, {len(unico)} seguem")

    arquivo = os.path.join(pasta_site(a.site), "entrada", f"busca-{datetime.now():%Y-%m-%d-%H%M}.json")
    os.makedirs(os.path.dirname(arquivo), exist_ok=True)
    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(unico, f, ensure_ascii=False)

    saida_filtro = subprocess.run([sys.executable, os.path.join(AQUI, "filtro.py"), "entrada", "--site", a.site,
                                   "--origem", "busca", "--arquivo", arquivo],
                                  capture_output=True, text=True, encoding="utf-8")
    try:
        filtro = json.loads(saida_filtro.stdout)
    except Exception:
        filtro = {"erro": (saida_filtro.stdout + saida_filtro.stderr)[-400:]}
    saida({"buscas_feitas": len(queries), "resultados_por_busca": por_busca, "listas_lidas": listas_lidas,
           "removidos_na_fonte": len(removidos), "sites_unicos_no_bruto": len(unico), "arquivo": arquivo, "filtro_entrada": filtro})


if __name__ == "__main__":
    main()

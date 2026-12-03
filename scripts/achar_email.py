"""Acha o e-mail de contato dos sites aprovados. Lê o HTML direto (grátis, sem chave); a Jina é só o plano B.

Também faz a camada 4 do filtro: site fora do ar, sem publicação recente.

Uso:
  python scripts/achar_email.py --site meusite.com.br [--limite 60]

Sem a variável JINA_API_KEY, usa o leitor grátis (20 páginas por minuto).
Com a chave, vai mais rápido.

Grava: fila.csv (com e-mail), contato-manual.csv (só formulário), descartados.csv (camada 4).
"""
import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request

from concurrent.futures import ThreadPoolExecutor

from comum import (EMAIL_RE, anexar_csv, carregar_config, chave_jina, escrever_csv, hoje, iso, ler_csv,
                   normalizar_dominio, registrar_log, saida)

CHAVE = chave_jina()
PAUSA = 0.3 if CHAVE else 3.2          # respeita 20 páginas/min sem chave

PAGINAS_CONTATO = ["contato", "fale-conosco", "faleconosco", "contact", "anuncie", "publicidade",
                   "parcerias", "seja-colaborador", "colabore", "expediente", "quem-somos",
                   "sobre", "about"]

PROVEDORES_GRATIS = {"gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "yahoo.com.br",
                     "live.com", "icloud.com", "uol.com.br", "bol.com.br", "terra.com.br"}

# Caixas que não servem para parceria (CLAUDE.md, seção 7, achar-email)
CAIXA_PROIBIDA = re.compile(
    r"^(encarregado\w*|protecao\w*|dados|suporte|support|ajuda|help|helpdesk|noreply|no-reply|nao-?responda|naoresponda|"
    r"notifica\w*|notification\w*|alerta\w*|cursos?|financeiro|finance|cobranca|billing|"
    r"pagamentos?|nf|nfe|fiscal|privacidade|privacy|dpo|lgpd|juridico|legal|rh|vagas|"
    r"curriculos?|jobs|careers|sac|ouvidoria|abuse|postmaster|webmaster|wordpress|admin)\b"
)
SUPORTE_OK = re.compile(r"^(suporte|support|ajuda|help|helpdesk|sac|atendimento)\b")   # último recurso (CLAUDE.md, seção 7)
PREFERIDAS = ["parceria", "parcerias", "comercial", "anuncie", "publicidade", "marketing",
              "contato", "redacao", "editor", "editorial", "pauta", "conteudo", "blog", "ola", "oi"]

MESES = {"janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5,
         "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11,
         "dezembro": 12}


def ler(url, html=False):
    """Lê a página pela Jina (plano B: só quando a leitura direta falha). html=True devolve o HTML.
    Chave sem saldo (402/401) é abandonada na hora: o leitor grátis funciona sem ela."""
    global CHAVE, PAUSA
    modo = {"X-Return-Format": "html"} if html else {"X-With-Links-Summary": "all"}
    for tentativa in range(3):
        req = urllib.request.Request("https://r.jina.ai/" + url, headers={
            **modo, "User-Agent": "prospeccao-backlinks/1.0",
            **({"Authorization": f"Bearer {CHAVE}"} if CHAVE else {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                texto = r.read().decode("utf-8", "ignore")
                return texto + (" " + decodifica_cf(texto) if html else "")
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403) and CHAVE:
                CHAVE, PAUSA = None, 3.2          # chave sem saldo: segue sem ela
                continue
            if e.code == 429 and tentativa < 2:
                time.sleep(30)
                continue
            return ""
        except Exception:
            return ""
        finally:
            time.sleep(PAUSA)
    return ""


def desofuscar(texto):
    texto = re.sub(r"<!--.*?-->", " ", texto, flags=re.S)   # e-mail em comentário HTML é resto de template, não contato
    texto = re.sub(r"\s*[\[\(\{]\s*(arroba|at)\s*[\]\)\}]\s*", "@", texto, flags=re.I)
    return re.sub(r"\s*[\[\(\{]\s*(ponto|dot)\s*[\]\)\}]\s*", ".", texto, flags=re.I)


def emails_validos(texto, dominio):
    achados = []
    for e in EMAIL_RE.findall(desofuscar(texto)):
        e = e.lower().strip(".")
        local, _, dom_email = e.partition("@")
        if re.search(r"\.(png|jpe?g|webp|gif|svg|css|js)$", e) or "@2x" in e or "@3x" in e:
            continue
        if dom_email.endswith(("sentry.io", "wixpress.com", "example.com", "dominio.com")):
            continue
        if CAIXA_PROIBIDA.match(local):
            continue
        if normalizar_dominio(dom_email) != dominio and dom_email not in PROVEDORES_GRATIS:
            continue                     # outro domínio (agência, advogado, quem fez o site)
        if e not in achados:
            achados.append(e)
    return achados


CAMINHOS = ["/contato", "/contato/", "/fale-conosco", "/fale-conosco/", "/contact", "/contact-us", "/sobre",
            "/sobre-nos", "/quem-somos", "/anuncie", "/publicidade", "/parcerias", "/imprensa", "/expediente",
            "/equipe", "/politica-de-privacidade", "/privacidade", "/termos-de-uso"]
PALAVRAS_SITEMAP = re.compile(r"contato|contact|fale|sobre|about|quem-somos|anuncie|publicidade|parceri|imprensa|"
                              r"expediente|equipe|autor|colabor|privacidade|politica", re.I)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def decodifica_cf(html):
    """O Cloudflare 'protege' e-mails em hexadecimal (data-cfemail); o navegador decodifica, o scraper não."""
    achados = []
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    for a, b in re.findall(r'data-cfemail="([0-9a-f]+)"|email-protection#([0-9a-f]+)', html):
        h = a or b
        try:
            k = int(h[:2], 16)
            achados.append("".join(chr(int(h[i:i + 2], 16) ^ k) for i in range(2, len(h), 2)))
        except ValueError:
            pass
    return " ".join(achados)


def ler_direto(url):
    """Baixa a página sem passar pela Jina: grátis, rápido e traz o HTML inteiro (rodapé incluso)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xml"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.read(2_000_000).decode("utf-8", "ignore") if r.status == 200 else ""
    except Exception:
        return ""


def profundo_emails(host, dominio):
    """Varredura funda: caminhos comuns (contato, sobre, privacidade...) e páginas do sitemap."""
    base = f"https://{host}"
    if not ler_direto(base + "/"):
        base = f"https://www.{host}"
    urls = [base + c for c in CAMINHOS]
    for sm in ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml", "/page-sitemap.xml", "/wp-sitemap-posts-page-1.xml"):
        xml = ler_direto(base + sm)
        for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml):
            if loc.endswith(".xml"):
                if re.search(r"page|pagina", loc, re.I):
                    urls += [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", ler_direto(loc)) if PALAVRAS_SITEMAP.search(u)]
            elif PALAVRAS_SITEMAP.search(loc):
                urls.append(loc)
    vistos, bons, sup = set(), [], []
    for u in urls:
        if u in vistos or len(vistos) >= 26:
            continue
        vistos.add(u)
        html = ler_direto(u)
        if len(html) < 400:
            continue
        texto = html + " " + decodifica_cf(html)
        bons += [(e, u + "#email-no-html") for e in emails_validos(texto, dominio)]
        sup += [(e, u + "#email-no-html") for e in emails_suporte(texto, dominio)]
    return bons, sup


def emails_suporte(texto, dominio):
    """Caixas de suporte ou ajuda do próprio domínio do site: só entram se não houver nenhum e-mail melhor."""
    achados = []
    for e in EMAIL_RE.findall(desofuscar(texto)):
        e = e.lower().strip(".")
        local, _, dom_email = e.partition("@")
        if re.search(r"\.(png|jpe?g|webp|gif|svg|css|js)$", e) or "@2x" in e or "@3x" in e:
            continue
        if dom_email.endswith(("sentry.io", "wixpress.com", "example.com", "dominio.com")):
            continue
        if SUPORTE_OK.match(local) and normalizar_dominio(dom_email) == dominio and e not in achados:
            achados.append(e)
    return achados


def melhor_email(emails, dominio):
    def nota(e):
        local, _, dom = e.partition("@")
        base = 0 if normalizar_dominio(dom) == dominio else 1        # prefere o domínio do site
        pos = next((i for i, p in enumerate(PREFERIDAS) if local.startswith(p)), len(PREFERIDAS))
        return (base, pos)
    return sorted(emails, key=nota)[0]


def links_contato(texto, host):
    links = re.findall(r"\((https?://[^)\s\"]+)\)", texto)
    escolhidos = []
    for chave in PAGINAS_CONTATO:
        for l in links:
            caminho = l.lower().split("#")[0]
            if host in caminho and re.search(r"/" + chave + r"[/.?-]?", caminho) and caminho not in escolhidos:
                escolhidos.append(caminho)
                break
    return escolhidos[:3]


def data_mais_recente(texto):
    datas = []
    for d, m, a in re.findall(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b", texto):
        datas.append((int(a), int(m)))
    for a, m in re.findall(r"\b(20\d{2})-(\d{2})-\d{2}\b", texto):
        datas.append((int(a), int(m)))
    for m, a in re.findall(r"\b\d{1,2} de (\w+) de (20\d{2})\b", texto.lower()):
        if m in MESES:
            datas.append((int(a), MESES[m]))
    ingles = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
    for m, a in re.findall(r"\b\d{1,2} ([A-Za-z]{3}) (20\d{2})\b", texto):      # pubDate do feed RSS
        if m.lower() in ingles:
            datas.append((int(a), ingles[m.lower()]))
    validas = [x for x in datas if 1 <= x[1] <= 12 and x <= (hoje().year, hoje().month)]
    return max(validas) if validas else None


def abrir_home(host):
    """Leitura direta (grátis, HTML inteiro). Se não abrir, tenta a Jina. Devolve (html, veio_da_jina)."""
    for base in (f"https://{host}/", f"https://www.{host}/", f"http://{host}/"):
        h = ler_direto(base)
        if len(h) >= 300:
            return h, False
    return ler(f"https://{host}/", html=True), True


def nome_do_site(html, dominio):
    t = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    nome = re.sub(r"\s+", " ", t.group(1)).split("|")[0].split(" - ")[0].split(" – ")[0].strip()[:80] if t else ""
    if nome.lower() in ("", "home", "início", "inicio", "página inicial", "pagina inicial", "blog") or len(nome) > 40 or "?" in nome:
        return dominio
    return nome


def processar(site_aprovado, profundo=True):
    dominio, host = site_aprovado["dominio"], site_aprovado["host"] or site_aprovado["dominio"]
    home, _ = abrir_home(host)
    if len(home) < 300:
        return {"tipo": "descartar", "motivo": "site fora do ar ou bloqueou a leitura (direto e pela Jina)"}
    if re.search(r"chrome-error|Privacy error|Your connection is not private|NET::ERR|ERR_CERT|ERR_NAME", home[:2000]):
        return {"tipo": "descartar", "motivo": "site inacessível: erro de certificado ou de rede ao abrir a home"}
    recente = data_mais_recente(home)
    if recente and (hoje().year - recente[0]) * 12 + hoje().month - recente[1] > 6:
        # a home pode listar só posts velhos: confere blog e feed antes de descartar
        for caminho in ("blog/", "feed/", "feed", "rss"):
            outra = data_mais_recente(ler_direto(f"https://{host}/{caminho}"))
            if outra and outra > recente:
                recente = outra
        meses = (hoje().year - recente[0]) * 12 + hoje().month - recente[1]
        if meses > 6:
            return {"tipo": "descartar", "motivo": f"sem publicação desde {recente[1]:02d}/{recente[0]} (home, /blog/ e /feed/ conferidos)"}
    nome = nome_do_site(home, dominio)

    texto = home + " " + decodifica_cf(home)
    emails, origem = emails_validos(texto, dominio), f"https://{host}/#email-no-html"
    suporte = [(e, origem) for e in emails_suporte(texto, dominio)]      # guardado: só vale se não houver nada melhor
    if not emails and profundo:      # contato, sobre, anuncie, privacidade, termos e sitemap
        bons, sup = profundo_emails(host, dominio)
        if bons:
            emails, origem = [e for e, _ in bons], dict(bons)
            melhor = melhor_email(emails, dominio)
            return {"tipo": "email", "email": melhor, "pagina": origem[melhor], "nome": nome, "sem_data": recente is None}
        suporte += sup
    if emails:
        return {"tipo": "email", "email": melhor_email(emails, dominio), "pagina": origem,
                "nome": nome, "sem_data": recente is None}
    if not suporte:       # plano B: o HTML pode vir só por JavaScript; a Jina renderiza
        for link in [f"https://{host}/", f"https://{host}/contato", f"https://{host}/sobre"]:
            html = ler(link, html=True)
            emails = emails_validos(html, dominio)
            suporte += [(e, link + "#jina") for e in emails_suporte(html, dominio)]
            if emails:
                return {"tipo": "email", "email": melhor_email(emails, dominio), "pagina": link + "#jina",
                        "nome": nome, "sem_data": recente is None}
    if suporte:           # último recurso: nenhuma página tem outro e-mail, fica a caixa de suporte ou ajuda
        return {"tipo": "email", "email": suporte[0][0], "pagina": suporte[0][1], "nome": nome,
                "sem_data": recente is None, "suporte": True}
    return {"tipo": "manual", "pagina": f"https://{host}/contato"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--site", required=True)
    p.add_argument("--limite", type=int, default=100000, help="padrão: todos os aprovados")
    p.add_argument("--paralelo", type=int, default=0, help="leituras ao mesmo tempo (padrão 8: a leitura direta não tem limite por minuto)")
    p.add_argument("--manual", action="store_true", help="reprocessa os sites de contato-manual.csv")
    p.add_argument("--rapido", action="store_true", help="sem varredura funda (só a home)")
    p.add_argument("--refazer-fora-do-ar", action="store_true",
                   help="reavalia os descartes da camada 4 por 'fora do ar' ou 'certificado' (podem ter sido falha de leitura)")
    a = p.parse_args()
    carregar_config(a.site)
    if a.refazer_fora_do_ar:
        todos = ler_csv(a.site, "descartados.csv")
        falsos = lambda r: r["camada"] == "4" and re.search(r"fora do ar|bloqueou|certificado|inacess", r["motivo"])
        escrever_csv(a.site, "descartados.csv", [r for r in todos if not falsos(r)])
        print(f"{sum(1 for r in todos if falsos(r))} descartes por leitura devolvidos para reavaliação")

    if a.manual:
        manual_antes = ler_csv(a.site, "contato-manual.csv")
        aprovados = [{"dominio": r["dominio"], "host": r["dominio"], "origem": r["origem"], "prioridade": "normal"}
                     for r in manual_antes]
    else:
        feitos = {l["dominio"] for n in ("fila.csv", "contato-manual.csv", "controle.csv")
                  for l in ler_csv(a.site, n)}
        feitos |= {l["dominio"] for l in ler_csv(a.site, "descartados.csv") if l["camada"] == "4"}
        aprovados = [s for s in ler_csv(a.site, "aprovados.csv") if s["dominio"] not in feitos]
        aprovados.sort(key=lambda s: s.get("prioridade") == "baixa")
    lote = aprovados[: a.limite]

    def seguro(s):
        try:
            return processar(s, profundo=not a.rapido)
        except Exception:
            return None                    # erro de leitura: fica para a próxima rodada

    workers = a.paralelo or 8       # sem chave, 20 páginas/min: um de cada vez
    with ThreadPoolExecutor(max_workers=workers) as ex:
        resultados = [(s, r) for s, r in zip(lote, ex.map(seguro, lote)) if r is not None]

    fila, manual, descartes = [], [], []
    for s, r in resultados:
        if r["tipo"] == "email":
            fila.append({"dominio": s["dominio"], "email": r["email"], "pagina_origem": r["pagina"],
                         "origem": s["origem"],
                         "prioridade": "baixa" if r.get("suporte") else s.get("prioridade", "normal"),
                         "nome_site": r["nome"], "data": iso(hoje())})
        elif r["tipo"] == "manual":
            manual.append({"dominio": s["dominio"], "pagina_contato": r["pagina"],
                           "origem": s["origem"], "data": iso(hoje())})
        else:
            descartes.append({"dominio": s["dominio"], "origem": s["origem"], "camada": 4,
                              "motivo": r["motivo"], "data": iso(hoje())})

    anexar_csv(a.site, "fila.csv", fila)
    if a.manual:      # reescreve: quem achou e-mail ou foi descartado sai da lista manual
        feitos_agora = {s["dominio"] for s, _ in resultados}
        escrever_csv(a.site, "contato-manual.csv",
                     [r for r in manual_antes if r["dominio"] not in feitos_agora] + manual)
    else:
        anexar_csv(a.site, "contato-manual.csv", manual)
    anexar_csv(a.site, "descartados.csv", descartes)
    resumo = {"processados": len(resultados), "com_email": len(fila), "contato_manual": len(manual),
              "descartados_camada4": len(descartes),
              "restam_aprovados_sem_processar": len(aprovados) - len(resultados),
              "taxa_email_pct": round(100 * len(fila) / len(resultados), 1) if resultados else 0}
    registrar_log(a.site, "achar-email.log", json.dumps(resumo, ensure_ascii=False))
    saida(resumo)


if __name__ == "__main__":
    main()

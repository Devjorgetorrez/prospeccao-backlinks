"""Funções compartilhadas pelos scripts do agente de prospecção.

Só usa a biblioteca padrão do Python, para rodar igual no PC e na VPS.
"""
import csv
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")     # acentos corretos no console do Windows

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_SITES = os.path.join(RAIZ, "sites")

# Colunas oficiais de cada arquivo (CLAUDE.md, seção 4)
COLUNAS = {
    "candidatos.csv": ["dominio", "host", "origem", "url_origem", "titulo", "spam_score",
                       "nofollow", "autoridade", "ultima_visita", "data_entrada"],
    "descartados.csv": ["dominio", "origem", "camada", "motivo", "data"],
    "para-analise.csv": ["dominio", "host", "origem", "url_origem", "titulo", "spam_score",
                         "nofollow", "autoridade"],
    "aprovados.csv": ["dominio", "host", "origem", "titulo", "prioridade", "data"],
    "fila.csv": ["dominio", "email", "pagina_origem", "origem", "prioridade", "nome_site", "data"],
    "contato-manual.csv": ["dominio", "pagina_contato", "origem", "data"],
    "controle.csv": ["dominio", "origem", "email", "caixa", "status", "lote", "data_rascunho",
                     "data_disparo", "data_follow1", "data_follow2", "data_resposta",
                     "adiar_ate", "observacao"],
}

STATUS_FINAIS = {"respondeu-positivo", "respondeu-negativo", "devolvido", "descadastro",
                 "encerrado-sem-resposta"}

# Plataformas onde cada subdomínio é um site diferente
HOSPEDAGEM = {"blogspot.com", "blogspot.com.br", "wordpress.com", "medium.com", "substack.com", "wixsite.com",
              "webnode.com.br", "webnode.com", "tumblr.com", "weebly.com", "github.io"}

# Segundo nível que faz parte do sufixo (ex.: .com.br, .co.uk)
SEGUNDO_NIVEL = {"com", "net", "org", "gov", "edu", "jus", "mil", "leg", "mp", "blog", "art",
                 "eco", "co", "ac", "adv", "eng", "med", "nom", "tv", "inf", "ind", "srv", "tur"}


def erro(msg):
    print(json.dumps({"erro": msg}, ensure_ascii=False))
    sys.exit(1)


def pasta_site(site):
    caminho = os.path.join(PASTA_SITES, normalizar_dominio(site))
    if not os.path.isdir(caminho):
        erro(f"Site não cadastrado: {site}. Rode a skill cadastrar primeiro.")
    return caminho


def carregar_config(site):
    caminho = os.path.join(pasta_site(site), "config.json")
    if not os.path.exists(caminho):
        erro(f"config.json não encontrado em {caminho}. Rode a skill cadastrar.")
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def host_de(url):
    url = (url or "").strip().lower()
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    host = urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host


def dominio_registravel(host):
    partes = host.split(".")
    if len(partes) <= 2:
        return host
    if partes[-2] in SEGUNDO_NIVEL and len(partes[-1]) == 2:
        return ".".join(partes[-3:])
    return ".".join(partes[-2:])


def normalizar_dominio(valor):
    """Devolve a chave do site: domínio registrável, ou o host inteiro em plataformas de blog."""
    host = host_de(valor)
    raiz = dominio_registravel(host)
    return host if raiz in HOSPEDAGEM else raiz


def ler_csv(site, nome):
    caminho = os.path.join(pasta_site(site), nome)
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escrever_csv(site, nome, linhas):
    caminho = os.path.join(pasta_site(site), nome)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS[nome], extrasaction="ignore")
        w.writeheader()
        for linha in linhas:
            w.writerow({c: linha.get(c, "") for c in COLUNAS[nome]})


def anexar_csv(site, nome, linhas):
    if not linhas:
        return
    caminho = os.path.join(pasta_site(site), nome)
    novo = not os.path.exists(caminho)
    with open(caminho, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS[nome], extrasaction="ignore")
        if novo:
            w.writeheader()
        for linha in linhas:
            w.writerow({c: linha.get(c, "") for c in COLUNAS[nome]})


def ler_lista(site, nome):
    """Lê um .txt com um domínio por linha (bloqueio.txt, ja-linkam.txt)."""
    caminho = os.path.join(pasta_site(site), nome)
    if not os.path.exists(caminho):
        return set()
    with open(caminho, encoding="utf-8") as f:
        return {normalizar_dominio(l) for l in f if l.strip() and not l.startswith("#")}


def anexar_lista(site, nome, dominios):
    caminho = os.path.join(pasta_site(site), nome)
    existentes = ler_lista(site, nome)
    with open(caminho, "a", encoding="utf-8") as f:
        for d in dominios:
            d = normalizar_dominio(d)
            if d and d not in existentes:
                f.write(d + "\n")
                existentes.add(d)


def ja_vistos(site):
    """Todo domínio que já passou pelo fluxo deste site, em qualquer etapa."""
    vistos = set()
    for nome in ("candidatos.csv", "controle.csv", "descartados.csv"):
        vistos |= {l["dominio"] for l in ler_csv(site, nome)}
    return vistos


def hoje():
    return date.today()


def iso(d):
    return d.isoformat() if d else ""


def ler_data(texto):
    if not texto:
        return None
    try:
        return datetime.fromisoformat(texto[:10]).date()
    except ValueError:
        return None


def dias_uteis_entre(inicio, fim):
    """Dias úteis (seg a sex) depois de `inicio` até `fim`, inclusive."""
    if not inicio or fim <= inicio:
        return 0
    n, d = 0, inicio
    while d < fim:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def registrar_log(site, nome, conteudo):
    pasta = os.path.join(pasta_site(site), "log")
    os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, nome)
    with open(caminho, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {conteudo}\n")
    return caminho


def saida(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def chave_jina():
    """Chave da Jina: variável de ambiente; no Windows, cai para a variável do usuário no registro."""
    k = os.environ.get("JINA_API_KEY", "")
    if k:
        return k
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
            return winreg.QueryValueEx(h, "JINA_API_KEY")[0]
    except Exception:
        return ""


EMAIL_RE = re.compile(r"[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}", re.I)

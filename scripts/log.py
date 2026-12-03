"""Registra uma linha no log do site.

Uso:
  python scripts/log.py --site meusite.com.br --arquivo ubersuggest.log --texto "consulta: concorrente.com.br"
  python scripts/log.py --site meusite.com.br --arquivo guardiao.log --texto "filtrar rodada 1: FALHOU (...)"
"""
import argparse

from comum import registrar_log, saida

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--site", required=True)
    p.add_argument("--arquivo", required=True)
    p.add_argument("--texto", required=True)
    a = p.parse_args()
    saida({"log": registrar_log(a.site, a.arquivo, a.texto)})

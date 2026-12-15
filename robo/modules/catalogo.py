import csv
import logging
from pathlib import Path
import time
from urllib.error import URLError
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
import requests

from modules.lote import normalizar_valor

logger = logging.getLogger("rpa.catalogo")


def extrair_produtos_html(html: str) -> list[dict]:
    sopa = BeautifulSoup(html, "html.parser")
    produtos = []

    for cartao in sopa.select("article.produto-card"):
        elem_sku = cartao.select_one(".sku")
        elem_nome = cartao.select_one(".produto-nome")
        elem_fornecedor = cartao.select_one(".fornecedor")
        elem_preco_regular = cartao.select_one(".preco--regular")
        elem_preco_promocao = cartao.select_one(".preco--promocional")

        sku = elem_sku.get_text(strip=True) if elem_sku else ""
        nome = elem_nome.get_text(strip=True) if elem_nome else ""
        fornecedor = elem_fornecedor.get_text(strip=True) if elem_fornecedor else ""

        if elem_preco_promocao and elem_preco_promocao.get_text(strip=True):
            em_promocao = "sim"
            texto_preco = elem_preco_promocao.get_text(strip=True)
        else:
            em_promocao = "nao"
            texto_preco = elem_preco_regular.get_text(strip=True) if elem_preco_regular else ""

        valor = normalizar_valor(texto_preco)
        preco_formatado = f"{valor:.2f}" if valor is not None else ""

        produtos.append(
            {
                "sku": sku,
                "nome": nome,
                "fornecedor": fornecedor,
                "preco": preco_formatado,
                "em_promocao": em_promocao,
            }
        )

    return produtos


def coletar_catalogo(config: dict) -> list[dict]:
    base_url = str(config["BASE_URL"]).rstrip("/")
    user_agent = f"ContaFacilBot/1.0 (RA {config['RA']})"
    timeout = config["TIMEOUT_SEGUNDOS"]

    parser = RobotFileParser()
    robots_url = f"{base_url}/robots.txt"
    parser.set_url(robots_url)
    try:
        parser.read()
    except URLError:
        logger.error("Não foi possível ler o robots.txt em %s", robots_url)
        return []

    atraso = parser.crawl_delay(user_agent)
    if atraso is None:
        atraso = 1

    url_atual = f"{base_url}/catalogo/"
    produtos_totais = []

    while url_atual:
        if not parser.can_fetch(user_agent, url_atual):
            logger.info("Acesso bloqueado pelo robots.txt para %s", url_atual)
            break

        headers = {"User-Agent": user_agent}
        try:
            resposta = requests.get(url_atual, headers=headers, timeout=timeout)
        except requests.RequestException:
            logger.error("Erro ao baixar a página do catálogo: %s", url_atual)
            break

        if resposta.status_code != 200:
            logger.error("Falha ao baixar %s: status HTTP %s", url_atual, resposta.status_code)
            break

        produtos_pagina = extrair_produtos_html(resposta.text)
        produtos_totais.extend(produtos_pagina)

        sopa = BeautifulSoup(resposta.text, "html.parser")
        link_proxima = sopa.select_one("a.proxima")
        if link_proxima and link_proxima.get("href"):
            url_atual = urljoin(url_atual, str(link_proxima["href"]))
        else:
            url_atual = None

        time.sleep(atraso)

    return sorted(produtos_totais, key=lambda item: item.get("sku", ""))


def executar_catalogo(config: dict) -> None:
    produtos = coletar_catalogo(config)

    pasta_saida = Path("saida")
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho_csv = pasta_saida / "catalogo.csv"

    colunas = ["sku", "nome", "fornecedor", "preco", "em_promocao"]
    with caminho_csv.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(produtos)

    print(f"Catálogo gravado em {caminho_csv}: {len(produtos)} produtos.")
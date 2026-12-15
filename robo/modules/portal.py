import logging
import csv

from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium import webdriver

from modules.lote import normalizar_valor

logger = logging.getLogger("robo.portal")


def fazer_login(driver, config: dict) -> None:
    url = str(config["BASE_URL"]).rstrip("/") + "/portal/login.html"
    timeout = config["TIMEOUT_SEGUNDOS"]

    driver.get(url)
    espera = WebDriverWait(driver, timeout)

    campo_usuario = espera.until(EC.presence_of_element_located((By.ID, "usuario")))
    campo_usuario.send_keys(config["PORTAL_USUARIO"])

    driver.find_element(By.ID, "senha").send_keys(config["PORTAL_SENHA"])
    driver.find_element(By.ID, "entrar").click()

    espera.until(EC.url_contains("faturas.html"))
    logger.info("Login no portal realizado")


def extrair_pagina(driver, timeout: float) -> list[dict]:
    espera = WebDriverWait(driver, timeout)
    espera.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#tabela-faturas tbody tr")))

    linhas = driver.find_elements(By.CSS_SELECTOR, "#tabela-faturas tbody tr")
    faturas = []

    for linha in linhas:
        numero = linha.find_element(By.CSS_SELECTOR, "td.numero").text.strip()
        fornecedor = linha.find_element(By.CSS_SELECTOR, "td.fornecedor").text.strip()
        cnpj = linha.find_element(By.CSS_SELECTOR, "td.cnpj").text.strip()
        categoria = linha.find_element(By.CSS_SELECTOR, "td.categoria").text.strip()
        texto_valor = linha.find_element(By.CSS_SELECTOR, "td.valor").text.strip()
        vencimento = linha.find_element(By.CSS_SELECTOR, "td.vencimento").text.strip()

        valor_num = normalizar_valor(texto_valor)
        valor_formatado = f"{valor_num:.2f}" if valor_num is not None else ""

        faturas.append(
            {
                "numero": numero,
                "fornecedor": fornecedor,
                "cnpj": cnpj,
                "categoria": categoria,
                "valor": valor_formatado,
                "vencimento": vencimento,
            }
        )

    return faturas


def extrair_pendencias(driver, timeout: float) -> list[dict]:
    pendencias = []
    pagina = 1
    espera = WebDriverWait(driver, timeout)

    while True:
        pendencias.extend(extrair_pagina(driver, timeout))

        botao = driver.find_element(By.XPATH, "//button[@id='proxima']")
        if not botao.is_enabled():
            break

        pagina += 1
        botao.click()
        espera.until(
            EC.text_to_be_present_in_element((By.ID, "info-pagina"), f"Pagina {pagina} ")
        )

    logger.info("Total de faturas pendentes extraídas: %s", len(pendencias))
    return pendencias


def gravar_pendencias(pendencias: list[dict]) -> None:
    pasta = Path("saida")
    pasta.mkdir(parents=True, exist_ok=True)
    colunas = ["numero", "fornecedor", "cnpj", "categoria", "valor", "vencimento"]

    with (pasta / "portal_pendencias.csv").open("w", newline="", encoding="utf-8") as arq:
        escritor = csv.DictWriter(arq, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(pendencias)


def executar_portal(config: dict) -> None:
    driver = webdriver.Chrome()
    try:
        fazer_login(driver, config)
        pendencias = extrair_pendencias(driver, config["TIMEOUT_SEGUNDOS"])
        gravar_pendencias(pendencias)
        print(f"Pendências extraídas: {len(pendencias)}")
    finally:
        driver.quit()
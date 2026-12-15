import csv
import logging
import re
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from modules.lote import normalizar_valor

logger = logging.getLogger("robo.portal")

CENTROS_CUSTO = {
    "Tecnologia": "CC-100",
    "Limpeza": "CC-200",
    "Logistica": "CC-300",
    "Escritorio": "CC-400",
    "Marketing": "CC-500",
}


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


def aprovar_fatura(driver, fatura: dict, config: dict) -> dict:
    espera = WebDriverWait(driver, config["TIMEOUT_SEGUNDOS"])

    numero = fatura["numero"]
    centro = CENTROS_CUSTO[fatura["categoria"]]

    base_url = str(config["BASE_URL"]).rstrip("/")
    driver.get(f"{base_url}/portal/aprovar.html?numero={numero}")

    campo_centro = espera.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "select#centro-custo"))
    )
    espera.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, f"select#centro-custo option[value='{centro}']")
        )
    )
    Select(campo_centro).select_by_value(centro)

    iframe = espera.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "iframe#frame-observacao"))
    )
    driver.switch_to.frame(iframe)

    campo_obs = espera.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "textarea#observacao"))
    )
    campo_obs.clear()
    campo_obs.send_keys(f"Aprovado pelo robo - RA {config['RA']}")

    driver.switch_to.default_content()

    aba_original = driver.current_window_handle
    driver.find_element(By.CSS_SELECTOR, "#aprovar").click()
    espera.until(EC.alert_is_present()).accept()

    link_comprovante = espera.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "#resultado a"))
    )
    link_comprovante.click()

    espera.until(EC.number_of_windows_to_be(2))
    for janela in driver.window_handles:
        if janela != aba_original:
            driver.switch_to.window(janela)
            break

    espera.until(EC.text_to_be_present_in_element((By.ID, "comprovante"), "PRT-"))
    texto_comprovante = driver.find_element(By.ID, "comprovante").text
    resultado_regex = re.search(r"PRT-[A-Z0-9]+", texto_comprovante)
    protocolo = resultado_regex.group(0) if resultado_regex else ""

    driver.close()
    driver.switch_to.window(aba_original)

    return {
        "numero": numero,
        "centro_custo": centro,
        "status": "APROVADA",
        "protocolo": protocolo,
    }


def processar_aprovacoes(driver, pendencias: list[dict], config: dict) -> list[dict]:
    aprovacoes = []
    limite = float(config["LIMITE_ALCADA"])

    for fatura in pendencias:
        numero = fatura["numero"]
        valor = float(fatura["valor"])

        if valor > limite:
            logger.info(
                "Fatura %s com valor %.2f acima do limite %.2f: AGUARDANDO_HUMANO",
                numero,
                valor,
                limite,
            )
            aprovacoes.append(
                {
                    "numero": numero,
                    "centro_custo": "",
                    "status": "AGUARDANDO_HUMANO",
                    "protocolo": "",
                }
            )
            continue

        try:
            resultado = aprovar_fatura(driver, fatura, config)
            aprovacoes.append(resultado)
        except Exception:
            logger.error("Erro ao aprovar fatura %s", numero)

    return aprovacoes


def gravar_aprovacoes(aprovacoes: list[dict]) -> None:
    pasta = Path("saida")
    pasta.mkdir(parents=True, exist_ok=True)
    colunas = ["numero", "centro_custo", "status", "protocolo"]

    with (pasta / "portal_aprovacoes.csv").open("w", newline="", encoding="utf-8") as arq:
        escritor = csv.DictWriter(arq, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(aprovacoes)


def executar_portal(config: dict) -> None:
    driver = webdriver.Chrome()
    try:
        fazer_login(driver, config)
        pendencias = extrair_pendencias(driver, config["TIMEOUT_SEGUNDOS"])
        gravar_pendencias(pendencias)
        aprovacoes = processar_aprovacoes(driver, pendencias, config)
        gravar_aprovacoes(aprovacoes)
        total_aprovadas = sum(1 for item in aprovacoes if item["status"] == "APROVADA")
        total_aguardando = sum(1 for item in aprovacoes if item["status"] == "AGUARDANDO_HUMANO")
        print(
            f"Pendências extraídas: {len(pendencias)} | "
            f"Aprovadas: {total_aprovadas} | "
            f"Aguardando humano: {total_aguardando}"
        )
    finally:
        driver.quit()
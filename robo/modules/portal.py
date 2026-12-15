import logging

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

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
import csv
import logging
from pathlib import Path

import pyautogui

logger = logging.getLogger("robo.desktop")
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3


def ler_aprovados_lote() -> list[dict]:
    caminho = Path("saida/lote_resultado.csv")
    aprovados = []

    with caminho.open("r", newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            if linha.get("status") == "APROVADO":
                aprovados.append(linha)

    return aprovados


def ativar_janela_erp() -> bool:
    janelas = pyautogui.getWindowsWithTitle("ERP Legado - Contas a Pagar")
    if not janelas:
        logger.error("Janela do ERP não encontrada.")
        return False

    janelas[0].activate()
    return True


def lancar_registro_erp(registro: dict) -> None:
    valor = registro["valor"].replace(".", ",")

    pyautogui.write(registro["id_pagamento"])
    pyautogui.press("tab")
    pyautogui.write(registro["cnpj"])
    pyautogui.press("tab")
    pyautogui.write(valor)
    pyautogui.press("tab")
    pyautogui.write(registro["vencimento"])
    pyautogui.press("enter")

    logger.info("Lançado ID %s", registro["id_pagamento"])
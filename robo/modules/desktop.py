import csv
import logging
from pathlib import Path

import pyautogui

logger = logging.getLogger("robo.desktop")


def ler_aprovados_lote() -> list[dict]:
    caminho_csv = Path("saida/lote_resultado.csv")
    aprovados = []

    with caminho_csv.open("r", newline="", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            if linha.get("status") == "APROVADO":
                aprovados.append(linha)

    return aprovados


def ativar_janela_erp() -> bool:
    janelas = pyautogui.getWindowsWithTitle("ERP Legado - Contas a Pagar")
    if not janelas:
        logger.error("Janela 'ERP Legado - Contas a Pagar' não encontrada.")
        return False

    janelas[0].activate()
    return True
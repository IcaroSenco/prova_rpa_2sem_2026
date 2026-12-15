import csv
import logging
from pathlib import Path
import time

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

    try:
        janelas[0].activate()
    except Exception:
        pass
    time.sleep(1)

    ativa = pyautogui.getActiveWindow()
    if ativa is None or ativa.title != "ERP Legado - Contas a Pagar":
        logger.error("Janela do ERP não obteve foco")
        return False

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


def ids_ja_lancados() -> set:
    caminho = Path("../sistema/registros/erp_desktop.csv")
    if not caminho.exists():
        return set()

    lancados = set()
    with caminho.open("r", newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            lancados.add(linha["id_pagamento"])

    return lancados


def executar_desktop(config: dict) -> None:
    ja_lancados = ids_ja_lancados()

    if not ativar_janela_erp():
        return

    pasta_evidencias = Path("saida/evidencias")
    pasta_evidencias.mkdir(parents=True, exist_ok=True)
    pyautogui.screenshot(str(pasta_evidencias / "antes.png"))

    lancados = 0
    pulados = 0

    for item in ler_aprovados_lote():
        if item["id_pagamento"] in ja_lancados:
            logger.info("ID %s já lançado, pulando.", item["id_pagamento"])
            pulados += 1
            continue

        if not ativar_janela_erp():
            logger.error("Lancamento interrompido: ERP sem foco")
            break

        lancar_registro_erp(item)
        time.sleep(1)
        lancados += 1

    pyautogui.screenshot(str(pasta_evidencias / "depois.png"))
    print(f"Lançados: {lancados} | Pulados: {pulados}")
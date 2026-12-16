import csv
import json
import logging
import queue
import threading
import time
from pathlib import Path

import pandas as pd
import requests

logger = logging.getLogger("robo.erp")

CAMINHO_ESTADO = Path("estado/estado.json")


def carregar_estado() -> dict:
    if CAMINHO_ESTADO.exists():
        with CAMINHO_ESTADO.open("r", encoding="utf-8") as arquivo:
            estado = json.load(arquivo)
    else:
        estado = {"erp": {}}
    estado.setdefault("erp", {})
    return estado


def salvar_estado(estado: dict) -> None:
    CAMINHO_ESTADO.parent.mkdir(parents=True, exist_ok=True)
    with CAMINHO_ESTADO.open("w", encoding="utf-8") as arquivo:
        json.dump(estado, arquivo, indent=2, ensure_ascii=False)


def ler_faturas_relatorio() -> list[dict]:
    df = pd.read_excel("saida/relatorio_faturas.xlsx", sheet_name="faturas")
    return df.to_dict("records")


def lancar_fatura(fatura: dict, config: dict) -> dict:
    numero = fatura["numero"]
    payload = {
        "numero": numero,
        "documento": fatura["documento"],
        "vencimento": fatura["vencimento"],
        "valor_brl": round(float(fatura["valor_brl"]), 2),
    }
    headers = {"Authorization": f"Bearer {config['ERP_TOKEN']}"}
    base_url = config["BASE_URL"].rstrip("/")
    url = f"{base_url}/api/erp/lancamentos"
    max_retries = int(config["MAX_RETRIES"])

    for tentativa in range(1, max_retries + 1):
        try:
            resposta = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=config["TIMEOUT_SEGUNDOS"],
            )
        except requests.RequestException:
            logger.warning(
                "Erro de rede ao lancar fatura %s na tentativa %d/%d",
                numero,
                tentativa,
                max_retries,
            )
            time.sleep(2 ** tentativa)
            continue

        if resposta.status_code == 201:
            dados = resposta.json()
            return {
                "numero": numero,
                "status": "LANCADO",
                "id_erp": dados["id_erp"],
                "tentativas": tentativa,
            }

        if resposta.status_code == 409:
            return {
                "numero": numero,
                "status": "JA_LANCADO",
                "id_erp": "",
                "tentativas": tentativa,
            }

        if resposta.status_code in (400, 401):
            logger.error(
                "Falha permanente ao lancar fatura %s (HTTP %d)",
                numero,
                resposta.status_code,
            )
            return {
                "numero": numero,
                "status": "FALHA",
                "id_erp": "",
                "tentativas": tentativa,
            }

        logger.warning(
            "Resposta inesperada ao lancar fatura %s (HTTP %d) na tentativa %d/%d",
            numero,
            resposta.status_code,
            tentativa,
            max_retries,
        )
        time.sleep(2 ** tentativa)

    return {
        "numero": numero,
        "status": "FALHA",
        "id_erp": "",
        "tentativas": max_retries,
    }


def gravar_lancamentos(resultados: list[dict]) -> None:
    caminho_saida = Path("saida/lancamentos_erp.csv")
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    colunas = ["numero", "status", "id_erp", "tentativas"]

    with caminho_saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(resultados)


def executar_erp(config: dict) -> None:
    estado = carregar_estado()
    faturas = ler_faturas_relatorio()
    fila: queue.Queue = queue.Queue()
    resultados: list[dict] = []
    lock_resultados = threading.Lock()
    num_workers = 2

    def worker() -> None:
        while True:
            item = fila.get()
            try:
                if item is None:
                    break
                resultado = lancar_fatura(item, config)
                with lock_resultados:
                    resultados.append(resultado)
                    if resultado["status"] in ("LANCADO", "JA_LANCADO"):
                        estado["erp"][item["numero"]] = resultado["id_erp"]
                        salvar_estado(estado)
            finally:
                fila.task_done()

    threads = [
        threading.Thread(target=worker, name=f"worker-{i}")
        for i in range(1, num_workers + 1)
    ]
    for t in threads:
        t.start()

    for fatura in faturas:
        numero = fatura["numero"]
        if numero in estado["erp"]:
            with lock_resultados:
                resultados.append(
                    {
                        "numero": numero,
                        "status": "JA_LANCADO",
                        "id_erp": estado["erp"][numero],
                        "tentativas": 0,
                    }
                )
            logger.info("Fatura %s pulada por ja constar em estado.json", numero)
            continue
        fila.put(fatura)

    for _ in range(num_workers):
        fila.put(None)

    fila.join()
    for t in threads:
        t.join()

    resultados.sort(key=lambda r: r["numero"])
    gravar_lancamentos(resultados)

    lancados = sum(1 for r in resultados if r["status"] == "LANCADO")
    ja_lancados = sum(1 for r in resultados if r["status"] == "JA_LANCADO")
    falhas = sum(1 for r in resultados if r["status"] == "FALHA")

    print(
        f"LANCADO: {lancados} | JA_LANCADO: {ja_lancados} | FALHA: {falhas}"
    )
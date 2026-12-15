import csv
import logging
import smtplib
from collections import Counter
from email.message import EmailMessage
from pathlib import Path

import pandas as pd

logger = logging.getLogger("robo.email")


def montar_resumo() -> str:
    caminho_lote = Path("saida/lote_resultado.csv")
    with caminho_lote.open("r", newline="", encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        contagem_lote = Counter(linha["status"] for linha in leitor)

    caminho_erp = Path("saida/lancamentos_erp.csv")
    with caminho_erp.open("r", newline="", encoding="utf-8") as f:
        leitor_erp = csv.DictReader(f)
        faturas_lancadas = sum(
            1 for linha in leitor_erp if linha["status"] in ("LANCADO", "JA_LANCADO")
        )

    faturas_pendentes = len(
        pd.read_excel("saida/relatorio_faturas.xlsx", sheet_name="pendencias")
    )
    faturas_anomalias = len(
        pd.read_excel("saida/relatorio_faturas.xlsx", sheet_name="anomalias")
    )

    caminho_portal = Path("saida/portal_aprovacoes.csv")
    with caminho_portal.open("r", newline="", encoding="utf-8") as f:
        leitor_portal = csv.DictReader(f)
        aprovacoes_portal = sum(
            1 for linha in leitor_portal if linha["status"] == "APROVADA"
        )

    caminho_catalogo = Path("saida/catalogo.csv")
    with caminho_catalogo.open("r", newline="", encoding="utf-8") as f:
        leitor_catalogo = csv.reader(f)
        next(leitor_catalogo, None)
        produtos_catalogo = sum(1 for _ in leitor_catalogo)

    linhas = [
        "Resumo da execucao do robo ContaFacil",
        "",
        "Pagamentos do lote:",
    ]
    for status, qtd in contagem_lote.items():
        linhas.append(f"  {status}: {qtd}")

    linhas.extend(
        [
            f"Faturas lancadas no ERP: {faturas_lancadas}",
            f"Faturas pendentes: {faturas_pendentes}",
            f"Faturas com anomalias: {faturas_anomalias}",
            f"Aprovacoes no portal: {aprovacoes_portal}",
            f"Produtos no catalogo: {produtos_catalogo}",
        ]
    )

    return "\n".join(linhas)


def enviar_email(config: dict, corpo: str) -> None:
    msg = EmailMessage()
    msg["From"] = config["EMAIL_REMETENTE"]
    msg["To"] = config["EMAIL_DESTINATARIO"]
    msg["Subject"] = "[RPA ContaFacil] Resumo da execucao"
    msg.set_content(corpo)

    dados = Path("saida/relatorio_faturas.xlsx").read_bytes()
    msg.add_attachment(
        dados,
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="relatorio_faturas.xlsx",
    )

    with smtplib.SMTP(
        config["SMTP_HOST"],
        config["SMTP_PORTA"],
        timeout=config["TIMEOUT_SEGUNDOS"],
    ) as smtp:
        if config["SMTP_USA_TLS"]:
            smtp.starttls()
        smtp.send_message(msg)

    logger.info("E-mail de resumo enviado")


def executar_email(config: dict) -> None:
    corpo = montar_resumo()
    enviar_email(config, corpo)
    print("E-mail de resumo enviado.")
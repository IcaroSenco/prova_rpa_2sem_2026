import logging
import re
import asyncio
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
import pdfplumber
import requests

from modules.lote import formatar_cnpj, normalizar_data, normalizar_valor

logger = logging.getLogger("robo.faturas")


def ler_texto_pdf(caminho: str | Path) -> str | None:
    p = Path(caminho)
    try:
        with pdfplumber.open(p) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:
        logger.warning("Falha ao ler PDF: %s", p.name)
        return None


def extrair_campos(texto: str) -> dict:
    m_num = re.search(r"(?:Numero:|Doc No\.|Invoice number:)\s*(NF-\d{4}-\d{4})", texto)
    m_doc = re.search(r"(?:CNPJ:|Supplier ID|Tax ID:)\s*([\d./-]+)", texto)
    m_emi = re.search(
        r"(?:Emissao:|Issue date|Date:)\s*(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", texto
    )
    m_ven = re.search(
        r"(?:Vencimento:|Due date:|Due)\s*(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", texto
    )
    m_val = re.search(r"(?:VALOR TOTAL:|Total:)\s*(R\$|USD|EUR)?\s*([\d.,]+)", texto)
    m_mail = re.search(r"[\w.+-]+@[\w.-]+", texto)

    return {
        "numero": m_num.group(1).strip() if m_num else None,
        "documento": m_doc.group(1).strip() if m_doc else None,
        "emissao": m_emi.group(1).strip() if m_emi else None,
        "vencimento": m_ven.group(1).strip() if m_ven else None,
        "valor_original": m_val.group(2).strip() if m_val and m_val.group(2) else None,
        "moeda_texto": m_val.group(1).strip() if m_val and m_val.group(1) else None,
        "email_contato": m_mail.group(0).strip() if m_mail else None,
    }


def normalizar_campos(campos: dict) -> dict:
    resultado = campos.copy()

    if resultado.get("emissao") is not None:
        resultado["emissao"] = normalizar_data(resultado["emissao"])

    if resultado.get("vencimento") is not None:
        resultado["vencimento"] = normalizar_data(resultado["vencimento"])

    documento = resultado.get("documento")
    if documento is not None:
        digitos = re.sub(r"\D", "", documento)
        resultado["documento"] = (
            formatar_cnpj(digitos) if len(digitos) == 14 else digitos
        )

    valor = resultado.get("valor_original")
    if valor is not None:
        moeda = resultado.get("moeda_texto")
        if moeda == "R$":
            resultado["valor_original"] = normalizar_valor(valor)
        else:
            resultado["valor_original"] = float(str(valor).replace(",", ""))

    return resultado


def campo_ausente(campos: dict) -> str | None:
    obrigatorios = [
        "numero",
        "documento",
        "emissao",
        "vencimento",
        "valor_original",
        "email_contato",
    ]
    for nome in obrigatorios:
        if campos.get(nome) is None:
            return f"CAMPO_AUSENTE:{nome}"
    return None


def carregar_fornecedores() -> dict:
    df = pd.read_excel("../dados/fornecedores.xlsx")
    fornecedores: dict[str, dict] = {}
    for _, linha in df.iterrows():
        doc = str(linha["documento"]).strip()
        fornecedores[doc] = {
            "razao_social": linha["razao_social"],
            "categoria": linha["categoria"],
            "moeda": linha["moeda"],
        }
    return fornecedores


def buscar_cotacao(moeda: str, config: dict) -> float:
    moeda_limpa = moeda.strip().upper()
    if moeda_limpa == "BRL":
        return 1.0

    par = f"{moeda_limpa}-BRL"
    chave = f"{moeda_limpa}BRL"
    base_url = config["BASE_URL"].rstrip("/")
    url = f"{base_url}/api/cotacao/{par}"

    resposta = requests.get(url, timeout=config["TIMEOUT_SEGUNDOS"])
    if resposta.status_code != 200:
        msg = f"Falha ao buscar cotacao para {par}: HTTP {resposta.status_code}"
        logger.error(msg)
        raise RuntimeError(msg)

    dados = resposta.json()
    return float(dados[chave]["bid"])


async def buscar_cotacoes_async(config: dict) -> dict:
    inicio = time.perf_counter()
    usd, eur = await asyncio.gather(
        asyncio.to_thread(buscar_cotacao, "USD", config),
        asyncio.to_thread(buscar_cotacao, "EUR", config),
    )
    logger.info(
        "Cotacoes USD e EUR obtidas em %.2f s", time.perf_counter() - inicio
    )
    return {"BRL": 1.0, "USD": usd, "EUR": eur}

def processar_faturas(config: dict) -> tuple[list, list]:
    fornecedores = carregar_fornecedores()
    cotacoes = asyncio.run(buscar_cotacoes_async(config))

    faturas: list[dict] = []
    pendencias: list[dict] = []

    for arquivo in sorted(Path("../dados/faturas").glob("*.pdf")):
        texto = ler_texto_pdf(arquivo)
        if texto is None:
            pendencias.append({"arquivo": arquivo.name, "motivo": "ARQUIVO_ILEGIVEL"})
            continue

        campos = extrair_campos(texto)
        motivo = campo_ausente(campos)
        if motivo:
            pendencias.append({"arquivo": arquivo.name, "motivo": motivo})
            continue

        campos = normalizar_campos(campos)

        cadastro = fornecedores.get(campos["documento"])
        if cadastro is None:
            pendencias.append(
                {"arquivo": arquivo.name, "motivo": "FORNECEDOR_NAO_CADASTRADO"}
            )
            continue

        moeda = str(cadastro["moeda"]).strip().upper()
        cotacao = cotacoes[moeda]

        valor_brl = round(campos["valor_original"] * cotacao, 2)

        faturas.append(
            {
                "arquivo": arquivo.name,
                "numero": campos["numero"],
                "documento": campos["documento"],
                "razao_social": cadastro["razao_social"],
                "categoria": cadastro["categoria"],
                "emissao": campos["emissao"],
                "vencimento": campos["vencimento"],
                "moeda": moeda,
                "valor_original": campos["valor_original"],
                "cotacao": cotacao,
                "valor_brl": valor_brl,
                "email_contato": campos["email_contato"],
            }
        )

        logger.info("Fatura processada: arquivo=%s numero=%s", arquivo.name, campos["numero"])

    return faturas, pendencias
    

def detectar_anomalias(faturas: list[dict], limite: float) -> list[dict]:
    anomalias: list[dict] = []
    contagem = Counter(f["numero"] for f in faturas)

    for f in faturas:
        if contagem[f["numero"]] > 1:
            anomalias.append(
                {
                    "arquivo": f["arquivo"],
                    "tipo": "NUMERO_DUPLICADO",
                    "detalhe": f"Numero {f['numero']} aparece {contagem[f['numero']]} vezes",
                }
            )

        dt_emissao = datetime.strptime(f["emissao"], "%d/%m/%Y")
        dt_vencimento = datetime.strptime(f["vencimento"], "%d/%m/%Y")
        if dt_vencimento < dt_emissao:
            anomalias.append(
                {
                    "arquivo": f["arquivo"],
                    "tipo": "VENCIMENTO_ANTES_EMISSAO",
                    "detalhe": f"Vencimento ({f['vencimento']}) anterior a emissao ({f['emissao']})",
                }
            )

        if f["valor_brl"] > limite:
            anomalias.append(
                {
                    "arquivo": f["arquivo"],
                    "tipo": "VALOR_ACIMA_ALCADA",
                    "detalhe": f"Valor em BRL ({f['valor_brl']:.2f}) acima do limite ({limite:.2f})",
                }
            )

    return anomalias


def gravar_relatorio(faturas: list[dict], pendencias: list[dict], anomalias: list[dict]) -> None:
    Path("saida").mkdir(exist_ok=True)

    colunas_faturas = [
        "arquivo",
        "numero",
        "documento",
        "razao_social",
        "categoria",
        "emissao",
        "vencimento",
        "moeda",
        "valor_original",
        "cotacao",
        "valor_brl",
        "email_contato",
    ]
    df_faturas = pd.DataFrame(faturas, columns=colunas_faturas).sort_values("numero")

    df_pendencias = pd.DataFrame(
        pendencias, columns=["arquivo", "motivo"]
    ).sort_values("arquivo")

    df_anomalias = pd.DataFrame(
        anomalias, columns=["arquivo", "tipo", "detalhe"]
    ).sort_values(["arquivo", "tipo"])

    df_resumo = (
        df_faturas.groupby("razao_social", as_index=False)
        .agg(qtd_faturas=("valor_brl", "count"), total_brl=("valor_brl", "sum"))
    )
    df_resumo["total_brl"] = df_resumo["total_brl"].round(2)
    df_resumo = df_resumo.sort_values("total_brl", ascending=False)

    caminho_saida = Path("saida/relatorio_faturas.xlsx")
    with pd.ExcelWriter(caminho_saida) as writer:
        df_faturas.to_excel(writer, sheet_name="faturas", index=False)
        df_pendencias.to_excel(writer, sheet_name="pendencias", index=False)
        df_resumo.to_excel(writer, sheet_name="resumo_fornecedor", index=False)
        df_anomalias.to_excel(writer, sheet_name="anomalias", index=False)


def executar_faturas(config: dict) -> None:
    faturas, pendencias = processar_faturas(config)
    anomalias = detectar_anomalias(faturas, config["LIMITE_ALCADA"])
    gravar_relatorio(faturas, pendencias, anomalias)
    print(
        f"Faturas: {len(faturas)} | Pendencias: {len(pendencias)} | Anomalias: {len(anomalias)}"
    )
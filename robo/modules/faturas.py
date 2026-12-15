import logging
import re
from pathlib import Path

import pdfplumber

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
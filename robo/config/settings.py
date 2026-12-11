import os
from dotenv import load_dotenv


def carregar_config() -> dict: 
    load_dotenv()
    limite_alcada = float(os.getenv("LIMITE_ALCADA","10000.00"))
    bot_name = os.getenv("BOT_NAME", "ContaFacilBot")
    max_retries = int(os.getenv("MAX_RETRIES", "5"))
    modo_producao = os.getenv("MODO_PRODUCAO", "false").lower() == "true"
    limite_marketing = float(os.getenv("LIMITE_MARKETING","5000.00"))
    timeout_segundos = float(os.getenv("TIMEOUT_SEGUNDOS","8.0"))
    ra = os.getenv("RA","1926102")
    email_remetente = os.getenv("EMAIL_REMETENTE","provaRPA@unifaat.com.br")
    email_destinatario = os.getenv("EMAIL_DESTINATARIO","provaRPA2sem@unifaat.com.br")
    portal_usuario = os.getenv("PORTAL_USUARIO","robo.contas")
    portal_senha = os.getenv("PORTAL_SENHA","")
    base_url = os.getenv("BASE_URL","http://localhost:8000")
    erp_token = os.getenv("ERP_TOKEN","")
    smtp_host = os.getenv("SMTP_HOST","localhost")
    smtp_porta = int(os.getenv("SMTP_PORTA","1025"))
    smtp_usa_tls = os.getenv("SMTP_USA_TLS","false").lower() == "true"

    return {
        "BOT_NAME":bot_name,
        "LIMITE_ALCADA":limite_alcada,
        "LIMITE_MARKETING":limite_marketing,
        "MAX_RETRIES":max_retries,
        "TIMEOUT_SEGUNDOS":timeout_segundos,
        "MODO_PRODUCAO":modo_producao,
        "RA":ra,
        "EMAIL_REMETENTE":email_remetente,
        "EMAIL_DESTINATARIO":email_destinatario,
        "PORTAL_USUARIO":portal_usuario,
        "PORTAL_SENHA":portal_senha,
        "BASE_URL":base_url,
        "ERP_TOKEN":erp_token,
        "SMTP_HOST":smtp_host,
        "SMTP_PORTA":smtp_porta,
        "SMTP_USA_TLS":smtp_usa_tls,
    }
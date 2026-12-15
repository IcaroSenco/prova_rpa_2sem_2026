import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys
from config.settings import carregar_config
from modules.lote import executar_lote
from modules.catalogo import executar_catalogo
from modules.desktop import executar_desktop
from modules.portal import executar_portal
from modules.faturas import executar_faturas
from modules.erp import executar_erp
from modules.email_resumo import executar_email


COMANDOS = ["config", "lote", "desktop", "catalogo", "faturas",
            "erp", "portal", "email", "tudo"]

Path("saida/logs").mkdir(parents=True, exist_ok=True)
formato_log = "%(asctime)s | %(levelname)s | %(threadName)s | %(message)s"
formatador = logging.Formatter(formato_log)

file_handler = RotatingFileHandler(
    Path("saida/logs/robo.log"),
    maxBytes=1_000_000,
    backupCount=3,
    encoding="utf-8",
)
file_handler.setFormatter(formatador)

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatador)

logging.basicConfig(
    level=logging.INFO,
    handlers=[file_handler, console_handler],
)
logger = logging.getLogger("robo.main")


def mostrar_config() -> None:
    config = carregar_config()
    for chave, valor in config.items():
        tipo = type(valor)
        if "SENHA" in chave or "TOKEN" in chave:
            valor = "****"
        print(chave, valor, tipo)


def limpar_estado() -> None:
    caminho_estado = Path("estado/estado.json")
    if caminho_estado.exists():
        caminho_estado.unlink()
        logger.info("Arquivo de estado removido: %s", caminho_estado)
    else:
        logger.info("Nenhum arquivo de estado encontrado em: %s", caminho_estado)


def executar_tudo(limpar: bool = False) -> None:
    if limpar:
        limpar_estado()
    config = carregar_config()
    executar_lote(config)
    executar_catalogo(config)
    executar_faturas(config)
    executar_erp(config)
    executar_portal(config)
    executar_email(config)


def menu() -> None:
    while True:
        print("1 - Mostrar configuração")
        print("2 - Processar lotes")
        print("3 - Coletar catálogo")
        print("4 - Lançar aprovados no ERP desktop")
        print("5 - Executar tudo")
        print("6 - Portal de fornecedores")
        print("7 - Faturas")
        print("8 - Lançar faturas na API do ERP")
        print("9 - Enviar e-mail de resumo")
        print("0 - Sair")
        opcao = input("Escolha: ")
        if opcao == "1":
            mostrar_config()
        elif opcao == "2":
            executar_lote(carregar_config())
        elif opcao == "3":
            executar_catalogo(carregar_config())
        elif opcao == "4":
            executar_desktop(carregar_config())
        elif opcao == "5":
            executar_tudo()
        elif opcao == "6":
            executar_portal(carregar_config())
        elif opcao == "7":
            executar_faturas(carregar_config())
        elif opcao == "8":
            executar_erp(carregar_config())
        elif opcao == "9":
            executar_email(carregar_config())
        elif opcao == "0":
            break
        else:
            print("Opção inválida")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        menu()
    elif sys.argv[1] == "config":
        mostrar_config()
        sys.exit(0)
    elif sys.argv[1] == "lote":
        executar_lote(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "catalogo":
        executar_catalogo(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "desktop":
        executar_desktop(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "portal":
        executar_portal(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "faturas":
        executar_faturas(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "erp":
        executar_erp(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "email":
        executar_email(carregar_config())
        sys.exit(0)
    elif sys.argv[1] == "tudo":
        limpar = len(sys.argv) > 2 and sys.argv[2] == "--limpar-estado"
        executar_tudo(limpar=limpar)
        sys.exit(0)
    elif sys.argv[1] in COMANDOS:
        print("Etapa ainda não implementada:", sys.argv[1])
        sys.exit(1)
    else:
        print("Comando desconhecido:", sys.argv[1])
        sys.exit(1)
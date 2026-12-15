import logging
import sys
from config.settings import carregar_config
from modules.lote import executar_lote
from modules.catalogo import executar_catalogo
from modules.desktop import executar_desktop


COMANDOS = ["config", "lote", "desktop", "catalogo", "faturas",
            "erp", "portal", "email", "tudo"]

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s | %(levelname)s | %(message)s")


def mostrar_config() -> None:
    config = carregar_config()
    for chave, valor in config.items():
        tipo = type(valor)
        if "SENHA" in chave or "TOKEN" in chave:
            valor = "****"
        print(chave, valor, tipo)


def menu() -> None:
    while True:
        print("1 - Mostrar configuração")
        print("2 - Processar lotes")
        print("3 - Coletar catálogo")
        print("4 - Lançar aprovados no ERP desktop")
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
    elif sys.argv[1] in COMANDOS:
        print("Etapa ainda não implementada:", sys.argv[1])
        sys.exit(1)
    else:
        print("Comando desconhecido:", sys.argv[1])
        sys.exit(1)
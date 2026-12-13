import sys
from config.settings import carregar_config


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
        print("0 - Sair")
        opcao = input("Escolha: ")
        if opcao == "1":
            mostrar_config()
        elif opcao == "0":
            break
        else:
            print("Opção inválida")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "config":
        mostrar_config()
    else:
        menu()
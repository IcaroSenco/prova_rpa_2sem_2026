import pandas as pd


def normalizar_valor(texto: str) -> float | None:
    texto = texto.replace("R$", "").strip()
    if "," in texto:
        texto = texto.replace(".", "")
        texto = texto.replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def normalizar_data(texto: str) -> str:
    texto = texto.strip()
    if "-" in texto:
        partes = texto.split("-")
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return texto


def calcular_digito(digitos: str, pesos: list[int]) -> int:
    soma = 0
    for d, p in zip(digitos, pesos):
        soma += int(d) * p
    resto = soma % 11
    if resto < 2:
        return 0
    return 11 - resto


def validar_cnpj(texto: str) -> bool:
    numeros = "".join(c for c in texto if c.isdigit())
    if len(numeros) != 14:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1
    dv1 = calcular_digito(numeros[:12], pesos1)
    dv2 = calcular_digito(numeros[:13], pesos2)
    return numeros[12] == str(dv1) and numeros[13] == str(dv2)


def formatar_cnpj(texto: str) -> str:
    n = "".join(c for c in texto if c.isdigit())
    return f"{n[0:2]}.{n[2:5]}.{n[5:8]}/{n[8:12]}-{n[12:14]}"


def carregar_categorias(caminho: str) -> dict:
    df = pd.read_excel(caminho)
    return dict(zip(df["documento"].astype(str), df["categoria"]))
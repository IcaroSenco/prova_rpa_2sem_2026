import logging
import pandas as pd
import csv
from pathlib import Path

logger = logging.getLogger("robo.lote")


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


def decidir_status(valor: float | None, cnpj_valido: bool, categoria: str | None,
                   limite_alcada: float, limite_marketing: float) -> str:
    if valor is None or valor <= 0:
        return "ERRO_CRITICO"
    if not cnpj_valido:
        return "REJEITADO_CADASTRO"
    if valor > limite_alcada:
        return "AUDITORIA"
    if categoria == "Marketing" and valor > limite_marketing:
        return "AUDITORIA"
    return "APROVADO"


def processar_arquivo(caminho: str, nome_lote: str, categorias: dict,
                      limite_alcada: float, limite_marketing: float) -> list[dict]:
    resultado = []
    with open(caminho, encoding="utf-8-sig") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    for i, linha in enumerate(linhas):
        id_pag = linha["id_pagamento"].strip()
        cnpj_texto = linha["cnpj_fornecedor"].strip()
        valor = normalizar_valor(linha["valor"])
        cnpj_ok = validar_cnpj(cnpj_texto)
        cnpj_fmt = formatar_cnpj(cnpj_texto) if cnpj_ok else ""
        categoria = categorias.get(cnpj_fmt)
        status = decidir_status(valor, cnpj_ok, categoria,
                                limite_alcada, limite_marketing)
        if status in ("AUDITORIA", "REJEITADO_CADASTRO"):
            logger.warning("%s %s: %s", nome_lote, id_pag, status)
        else:
            logger.info("%s %s: %s", nome_lote, id_pag, status)
        if status == "ERRO_CRITICO":
            resultado.append({"lote": nome_lote, "id_pagamento": id_pag,
                              "cnpj": "", "valor": "", "vencimento": "",
                              "status": status})
            for resto in linhas[i + 1:]:
                resultado.append({"lote": nome_lote,
                                  "id_pagamento": resto["id_pagamento"].strip(),
                                  "cnpj": "", "valor": "", "vencimento": "",
                                  "status": "NAO_PROCESSADO"})
            break
        resultado.append({"lote": nome_lote, "id_pagamento": id_pag,
                          "cnpj": cnpj_fmt if cnpj_ok else cnpj_texto,
                          "valor": f"{valor:.2f}",
                          "vencimento": normalizar_data(linha["vencimento"]),
                          "status": status})
    return resultado


def gravar_resultado(linhas: list[dict], caminho: str) -> None:
    colunas = ["lote", "id_pagamento", "cnpj", "valor", "vencimento", "status"]
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(linhas)


def executar_lote(config: dict) -> None:
    categorias = carregar_categorias("../dados/fornecedores.xlsx")
    todos = []
    for arquivo in sorted(Path("../dados/lotes").glob("*.csv")):
        try:
            todos += processar_arquivo(str(arquivo), arquivo.stem, categorias,
                                       config["LIMITE_ALCADA"], config["LIMITE_MARKETING"])
        except (FileNotFoundError, OSError) as erro:
            logger.error("Falha ao ler %s: %s", arquivo.name, erro)
        finally:
            logger.info("Fim da tentativa de leitura de %s", arquivo.name)
    Path("saida").mkdir(exist_ok=True)
    gravar_resultado(todos, "saida/lote_resultado.csv")
    print("Lote processado:", len(todos), "registros")
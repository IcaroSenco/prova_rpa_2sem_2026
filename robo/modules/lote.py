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
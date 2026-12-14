from bs4 import BeautifulSoup

from modules.lote import normalizar_valor


def extrair_produtos_html(html: str) -> list[dict]:
    sopa = BeautifulSoup(html, "html.parser")
    produtos = []

    for cartao in sopa.select("article.produto-card"):
        elem_sku = cartao.select_one(".sku")
        elem_nome = cartao.select_one(".produto-nome")
        elem_fornecedor = cartao.select_one(".fornecedor")
        elem_preco_regular = cartao.select_one(".preco--regular")
        elem_preco_promocao = cartao.select_one(".preco--promocional")

        sku = elem_sku.get_text(strip=True) if elem_sku else ""
        nome = elem_nome.get_text(strip=True) if elem_nome else ""
        fornecedor = elem_fornecedor.get_text(strip=True) if elem_fornecedor else ""

        if elem_preco_promocao and elem_preco_promocao.get_text(strip=True):
            em_promocao = "sim"
            texto_preco = elem_preco_promocao.get_text(strip=True)
        else:
            em_promocao = "nao"
            texto_preco = elem_preco_regular.get_text(strip=True) if elem_preco_regular else ""

        valor = normalizar_valor(texto_preco)
        preco_formatado = f"{valor:.2f}" if valor is not None else ""

        produtos.append(
            {
                "sku": sku,
                "nome": nome,
                "fornecedor": fornecedor,
                "preco": preco_formatado,
                "em_promocao": em_promocao,
            }
        )

    return produtos
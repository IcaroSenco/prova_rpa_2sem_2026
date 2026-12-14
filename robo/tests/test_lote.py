from modules.lote import (normalizar_valor, normalizar_data,
                          validar_cnpj, decidir_status)


def test_normalizar_valor():
    assert normalizar_valor("1.250,00") == 1250.0
    assert normalizar_valor("R$ 12.500,00") == 12500.0
    assert normalizar_valor(" 830.40 ") == 830.4
    assert normalizar_valor("abc") is None
    assert normalizar_valor("") is None


def test_normalizar_data():
    assert normalizar_data("2026-12-06") == "06/12/2026"
    assert normalizar_data("05/12/2026") == "05/12/2026"


def test_validar_cnpj():
    assert validar_cnpj("11.222.333/0001-81") is True
    assert validar_cnpj("11.222.333/0001-00") is False
    assert validar_cnpj("123") is False


def test_decidir_status():
    assert decidir_status(None, True, None, 10000, 5000) == "ERRO_CRITICO"
    assert decidir_status(-50, True, None, 10000, 5000) == "ERRO_CRITICO"
    assert decidir_status(300, False, None, 10000, 5000) == "REJEITADO_CADASTRO"
    assert decidir_status(12500, True, None, 10000, 5000) == "AUDITORIA"
    assert decidir_status(10000, True, "Marketing", 10000, 5000) == "AUDITORIA"
    assert decidir_status(640, True, "Marketing", 10000, 5000) == "APROVADO"
    assert decidir_status(1250, True, "Tecnologia", 10000, 5000) == "APROVADO"
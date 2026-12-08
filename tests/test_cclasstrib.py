from datetime import date

from brfiscal import cclasstrib


def test_get_returns_full_classification_record():
    item = cclasstrib.get("200003")

    assert item is not None
    assert item.cst == "200"
    assert item.nome.startswith("Vendas de produtos destinados")
    assert item.descricao
    assert item.tipo_aliquota == "Padrão"
    assert item.p_red_ibs == 100
    assert item.p_red_cbs == 100
    assert "ind_gTribRegular" in item.indicadores
    assert item.inicio_vigencia == date(2026, 1, 1)
    assert item.fim_vigencia is None
    assert "NFCe" in item.documentos


def test_full_taxation_code_is_valid_for_nfce():
    item = cclasstrib.get("000001")

    assert item is not None
    assert item.cst == "000"
    assert cclasstrib.is_valid("000", "000001", on=date(2026, 9, 1)) == (True, None)


def test_search_matches_codes_and_names_with_document_and_validity_filters():
    assert [item.codigo for item in cclasstrib.search("200003")] == ["200003"]
    assert cclasstrib.search("000002", document="NFCe") == []
    assert [item.codigo for item in cclasstrib.search("000002", document="NFSe Via")] == ["000002"]
    assert cclasstrib.search("200003", on=date(2025, 12, 31)) == []


def test_cst_returns_sheet_record():
    item = cclasstrib.cst("200")

    assert item is not None
    assert item.codigo == "200"
    assert item.descricao


def test_is_valid_reports_each_rejection_reason():
    assert cclasstrib.is_valid("200", "200003", on=date(2026, 1, 1)) == (True, None)
    assert cclasstrib.is_valid("000", "200003", on=date(2026, 1, 1)) == (
        False,
        "cst_mismatch",
    )
    assert cclasstrib.is_valid("200", "999999", on=date(2026, 1, 1)) == (
        False,
        "code_not_found",
    )
    assert cclasstrib.is_valid("220", "220001", on=date(2026, 1, 2)) == (
        False,
        "out_of_validity",
    )
    assert cclasstrib.is_valid("000", "000002", on=date(2026, 1, 1)) == (
        False,
        "document_not_allowed",
    )

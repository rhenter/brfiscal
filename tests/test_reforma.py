from brfiscal import reforma


def test_suggests_real_ncms_from_each_requested_annex():
    cases = {
        "1006.30": ("200003", "I"),
        "0403.20.00": ("200034", "VII"),
        "3401.11.90": ("200035", "VIII"),
        "0407.21.00": ("200014", "XV"),
    }

    for ncm, expected in cases.items():
        suggestions = reforma.suggest_by_ncm(ncm)
        assert any((item["cclasstrib"], item["anexo"]) == expected for item in suggestions)


def test_suggests_classifications_for_partial_ncm_prefixes():
    assert any(item["anexo"] == "XV" for item in reforma.suggest_by_ncm("0407"))
    assert any(item["anexo"] == "VIII" for item in reforma.suggest_by_ncm("3401.11"))
    assert {item["anexo"] for item in reforma.suggest_by_ncm("10")} >= {"I", "VII"}


def test_returns_all_matching_annexes_for_real_overlapping_ncm():
    assert {(item["cclasstrib"], item["anexo"]) for item in reforma.suggest_by_ncm("15132120")} == {
        ("200003", "I"),
        ("200034", "VII"),
    }


def test_excludes_codes_explicitly_carved_out_by_the_annex():
    suggestions = reforma.suggest_by_ncm("0306.11.10")

    assert "200034" not in {item["cclasstrib"] for item in suggestions}


def test_anexo_vii_does_not_override_anexo_i_products():
    suggestions = reforma.suggest_by_ncm("1006.30.11")

    assert [(item["cclasstrib"], item["anexo"]) for item in suggestions] == [("200003", "I")]


def test_outside_reduction_annexes_suggests_full_taxation():
    assert reforma.suggest_by_ncm("99999999") == [
        {
            "cclasstrib": "000001",
            "cst": "000",
            "anexo": None,
            "motivo": "NCM fora dos anexos de redução",
        }
    ]

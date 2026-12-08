import pytest

pytest.importorskip("django")

from django.core.exceptions import ValidationError  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.utils.translation import override  # noqa: E402

from brfiscal.contrib.django.models import (  # noqa: E402
    CClassTrib,
    Cest,
    CestNcm,
    Cst,
    Ncm,
    VersaoTabela,
)
from brfiscal.contrib.django.validators import (  # noqa: E402
    ValidadorNcmCest,
    validar_cest,
    validar_ncm,
)


@pytest.mark.django_db
def test_loader_is_idempotent_for_ncm():
    call_command("brfiscal_carregar")
    total = Ncm.objects.count()
    assert total > 10_000
    assert Cest.objects.count() == 3
    assert CestNcm.objects.filter(cest_id="9999901").count() == 2
    assert VersaoTabela.objects.get(tabela="ncm").total == total

    Ncm.objects.create(codigo="99999999", descricao="saiu", descricao_completa="saiu")
    call_command("brfiscal_carregar", "ncm")
    assert Ncm.objects.count() == total + 1
    assert not Ncm.objects.get(codigo="99999999").ativo


@pytest.mark.django_db
def test_loader_imports_cclasstrib_and_cst_idempotently():
    call_command("brfiscal_carregar", "cclasstrib", "cst")

    item = CClassTrib.objects.get(codigo="200003")
    assert item.cst_id == "200"
    assert Cst.objects.get(codigo="200").descricao
    assert VersaoTabela.objects.get(tabela="cclasstrib").total == 173

    CClassTrib.objects.create(
        codigo="999999",
        cst=Cst.objects.get(codigo="200"),
        nome="Stale classification",
        descricao="Stale classification",
    )
    call_command("brfiscal_carregar", "cclasstrib")

    assert not CClassTrib.objects.get(codigo="999999").ativo
    assert VersaoTabela.objects.get(tabela="cst").total == 18


def test_validators():
    validar_ncm("1905.31.00")
    validar_cest("99.999.01")
    with pytest.raises(ValidationError):
        validar_ncm("1905")
    with pytest.raises(ValidationError):
        validar_ncm("00000000")
    with pytest.raises(ValidationError):
        validar_cest("1234567")


def test_pair_validator_suggests_cest():
    with pytest.raises(ValidationError) as exc:
        ValidadorNcmCest()("19053100", "9999903")
    assert "99.999.01" in str(exc.value)


def test_model_metadata_is_translated_when_portuguese_is_active():
    with override("pt-br"):
        assert str(CClassTrib._meta.verbose_name) == "item cClassTrib"
        assert str(Cst._meta.verbose_name) == "CST-IBS/CBS"
        assert str(Ncm._meta.get_field("ativo").help_text) == (
            "Falso quando o item não estiver mais na tabela vigente."
        )

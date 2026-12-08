"""Load package mirrors into the database and deactivate removed records."""

from __future__ import annotations

from datetime import date

from django.db import transaction

from brfiscal import cclasstrib as cclasstrib_mod
from brfiscal import cest as cest_mod
from brfiscal import ncm as ncm_mod
from brfiscal._tabela import Metadados

from .models import CClassTrib, Cest, CestNcm, Cst, Ncm, VersaoTabela

LOTE = 2000


def _versao(nome: str, meta: Metadados) -> None:
    VersaoTabela.objects.update_or_create(
        tabela=nome,
        defaults={
            "vigencia": date.fromisoformat(meta.vigencia),
            "ato": meta.ato,
            "fonte": meta.fonte,
            "total": meta.total,
        },
    )


@transaction.atomic
def carregar_ncm() -> int:
    itens = ncm_mod.todos()
    # Records absent from the current mirror are deactivated; upserts reactivate current records.
    Ncm.objects.update(ativo=False)
    objs = [
        Ncm(
            codigo=n.codigo,
            descricao=n.descricao,
            descricao_completa=n.descricao_completa,
            inicio=n.inicio,
            fim=n.fim,
            ato=n.ato,
            ativo=True,
        )
        for n in itens
    ]
    Ncm.objects.bulk_create(
        objs,
        batch_size=LOTE,
        update_conflicts=True,
        unique_fields=["codigo"],
        update_fields=["descricao", "descricao_completa", "inicio", "fim", "ato", "ativo"],
    )
    _versao("ncm", ncm_mod.metadados())
    return len(objs)


@transaction.atomic
def carregar_cest() -> int:
    itens = list(cest_mod.tabela())
    Cest.objects.bulk_create(
        [
            Cest(codigo=c.codigo, descricao=c.descricao, segmento=c.segmento, item=c.item)
            for c in itens
        ],
        batch_size=LOTE,
        update_conflicts=True,
        unique_fields=["codigo"],
        update_fields=["descricao", "segmento", "item", "ativo"],
    )
    # CestNcm is a pure mirror of the table and is rebuilt on every load.
    CestNcm.objects.all().delete()
    CestNcm.objects.bulk_create(
        [CestNcm(cest_id=c.codigo, ncm_prefixo=n) for c in itens for n in c.ncms],
        batch_size=LOTE,
    )
    _versao("cest", cest_mod.metadados())
    return len(itens)


def _carregar_cst() -> int:
    itens = cclasstrib_mod.todos_cst()
    Cst.objects.update(ativo=False)
    Cst.objects.bulk_create(
        [
            Cst(codigo=item.codigo, descricao=item.descricao, extra=item.extra, ativo=True)
            for item in itens
        ],
        batch_size=LOTE,
        update_conflicts=True,
        unique_fields=["codigo"],
        update_fields=["descricao", "extra", "ativo"],
    )
    _versao("cst", cclasstrib_mod.metadados_cst())
    return len(itens)


@transaction.atomic
def carregar_cst() -> int:
    return _carregar_cst()


@transaction.atomic
def carregar_cclasstrib() -> int:
    _carregar_cst()
    itens = cclasstrib_mod.todos()
    CClassTrib.objects.update(ativo=False)
    CClassTrib.objects.bulk_create(
        [
            CClassTrib(
                codigo=item.codigo,
                cst_id=item.cst,
                nome=item.nome,
                descricao=item.descricao,
                tipo_aliquota=item.tipo_aliquota,
                p_red_ibs=item.p_red_ibs,
                p_red_cbs=item.p_red_cbs,
                indicadores=item.indicadores,
                documentos=sorted(item.documentos),
                inicio_vigencia=item.inicio_vigencia,
                fim_vigencia=item.fim_vigencia,
                anexo=item.anexo or "",
                link=item.link,
                extra=item.extra,
                ativo=True,
            )
            for item in itens
        ],
        batch_size=LOTE,
        update_conflicts=True,
        unique_fields=["codigo"],
        update_fields=[
            "cst",
            "nome",
            "descricao",
            "tipo_aliquota",
            "p_red_ibs",
            "p_red_cbs",
            "indicadores",
            "documentos",
            "inicio_vigencia",
            "fim_vigencia",
            "anexo",
            "link",
            "extra",
            "ativo",
        ],
    )
    _versao("cclasstrib", cclasstrib_mod.metadados())
    return len(itens)


CARREGADORES = {
    "ncm": carregar_ncm,
    "cest": carregar_cest,
    "cst": carregar_cst,
    "cclasstrib": carregar_cclasstrib,
}

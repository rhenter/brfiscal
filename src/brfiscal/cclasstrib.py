"""CST and cClassTrib tables for the IBS/CBS tax reform."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from ._tabela import Metadados, Tabela
from ._texto import normalizar

__all__ = [
    "CClassTrib",
    "Cst",
    "cst",
    "get",
    "is_valid",
    "metadados",
    "metadados_cst",
    "search",
    "todos",
    "todos_cst",
]

_DIGITS = re.compile(r"\D")


def _code(value: str | int, width: int) -> str:
    digits = _DIGITS.sub("", str(value))
    return digits.zfill(width) if digits else ""


@dataclass(frozen=True)
class CClassTrib:
    codigo: str
    cst: str
    cst_nome: str
    nome: str
    descricao: str
    tipo_aliquota: str
    p_red_ibs: float
    p_red_cbs: float
    indicadores: dict[str, bool]
    documentos: frozenset[str]
    inicio_vigencia: date | None
    fim_vigencia: date | None
    anexo: str | None
    link: str
    extra: dict[str, Any]

    def vigente_em(self, dia: date) -> bool:
        return (self.inicio_vigencia is None or self.inicio_vigencia <= dia) and (
            self.fim_vigencia is None or dia <= self.fim_vigencia
        )

    def permite_documento(self, documento: str) -> bool:
        desejado = normalizar(documento)
        return any(normalizar(item) == desejado for item in self.documentos)

    @classmethod
    def de_dict(cls, data: dict[str, Any]) -> CClassTrib:
        return cls(
            codigo=data["c"],
            cst=data["cst"],
            cst_nome=data.get("cst_nome", ""),
            nome=data.get("n", ""),
            descricao=data.get("d", ""),
            tipo_aliquota=data.get("ta", ""),
            p_red_ibs=float(data.get("pi", 0)),
            p_red_cbs=float(data.get("pc", 0)),
            indicadores=dict(data.get("g", {})),
            documentos=frozenset(k for k, permitido in data.get("doc", {}).items() if permitido),
            inicio_vigencia=date.fromisoformat(data["i"]) if data.get("i") else None,
            fim_vigencia=date.fromisoformat(data["f"]) if data.get("f") else None,
            anexo=data.get("anexo") or None,
            link=data.get("link", ""),
            extra=dict(data.get("extra", {})),
        )


@dataclass(frozen=True)
class Cst:
    codigo: str
    descricao: str
    extra: dict[str, Any]

    @classmethod
    def de_dict(cls, data: dict[str, Any]) -> Cst:
        return cls(codigo=data["c"], descricao=data.get("d", ""), extra=dict(data.get("extra", {})))


_tabela: Tabela[CClassTrib] = Tabela(
    "cclasstrib",
    fabrica=CClassTrib.de_dict,
    chave=lambda item: item.codigo,
    texto_busca=lambda item: [(item.codigo, 1.0), (item.nome, 1.0), (item.descricao, 0.6)],
)
_tabela_cst: Tabela[Cst] = Tabela(
    "cst",
    fabrica=Cst.de_dict,
    chave=lambda item: item.codigo,
    texto_busca=lambda item: [(item.codigo, 1.0), (item.descricao, 1.0)],
)


def get(codigo: str | int) -> CClassTrib | None:
    """Return a cClassTrib record by its six-digit code."""
    return _tabela.obter(_code(codigo, 6))


def cst(codigo: str | int) -> Cst | None:
    """Return a CST-IBS/CBS record by its three-digit code."""
    return _tabela_cst.obter(_code(codigo, 3))


def search(
    texto: str,
    document: str | None = "NFCe",
    on: date | None = None,
    limit: int = 10,
) -> list[CClassTrib]:
    """Search codes and descriptions, filtering by document and validity date."""
    query = normalizar(texto).strip()
    if not query or limit <= 0:
        return []
    dia = on or date.today()
    query_is_code = bool(re.fullmatch(r"[\d.\s-]+", texto))
    query_code = _DIGITS.sub("", texto) if query_is_code else ""
    return [
        item
        for item in _tabela
        if item.vigente_em(dia)
        and (document is None or item.permite_documento(document))
        and (
            (bool(query_code) and query_code in item.codigo)
            or query in normalizar(f"{item.nome} {item.descricao}")
        )
    ][:limit]


def is_valid(
    cst: str | int,
    cclasstrib: str | int,
    on: date | None = None,
    document: str = "NFCe",
) -> tuple[bool, str | None]:
    """Validate the CST/classification pair, date and document indicator."""
    item = get(cclasstrib)
    if item is None:
        return False, "code_not_found"
    if not item.vigente_em(on or date.today()):
        return False, "out_of_validity"
    if item.cst != _code(cst, 3):
        return False, "cst_mismatch"
    if not item.permite_documento(document):
        return False, "document_not_allowed"
    return True, None


def todos() -> list[CClassTrib]:
    return list(_tabela)


def todos_cst() -> list[Cst]:
    return list(_tabela_cst)


def metadados() -> Metadados:
    return _tabela.metadados


def metadados_cst() -> Metadados:
    return _tabela_cst.metadados

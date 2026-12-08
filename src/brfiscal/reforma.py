"""NCM-based suggestions from selected IBS/CBS reduction annexes."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from ._tabela import Tabela
from .cclasstrib import get

__all__ = ["AnexoItem", "suggest_by_ncm"]

_DIGITS = re.compile(r"\D")
_ANEXOS = ("I", "VII", "VIII", "XV")


@dataclass(frozen=True)
class AnexoItem:
    anexo: str
    cclasstrib: str
    cst: str
    item: str
    descricao: str
    ncm: tuple[str, ...]
    excecoes_ncm: tuple[str, ...]
    exclui_anexos: tuple[str, ...]
    exclusivo_anexo_xv: bool

    @classmethod
    def de_dict(cls, data: dict[str, Any]) -> AnexoItem:
        return cls(
            anexo=data["anexo"],
            cclasstrib=data["cclasstrib"],
            cst=data["cst"],
            item=data["item"],
            descricao=data["descricao"],
            ncm=tuple(data.get("ncm", ())),
            excecoes_ncm=tuple(data.get("excecoes_ncm", ())),
            exclui_anexos=tuple(data.get("exclui_anexos", ())),
            exclusivo_anexo_xv=bool(data.get("exclusivo_anexo_xv", False)),
        )


_tabela: Tabela[AnexoItem] = Tabela(
    "reforma",
    fabrica=AnexoItem.de_dict,
    chave=lambda item: f"{item.anexo}:{item.item}",
    texto_busca=lambda item: [(item.descricao, 1.0)],
)


def _contains_ncm(item: AnexoItem, ncm: str, excluded: set[str]) -> bool:
    for prefix in item.ncm:
        if ncm.startswith(prefix):
            candidate = ncm
        elif prefix.startswith(ncm):
            candidate = prefix
        else:
            continue
        if any(candidate.startswith(exception) for exception in item.excecoes_ncm):
            continue
        if any(_matches_anexo(code, candidate, excluded) for code in item.exclui_anexos):
            continue
        if item.exclusivo_anexo_xv and _matches_anexo("XV", candidate, excluded):
            continue
        return True
    return False


def _matches_anexo(anexo: str, ncm: str, excluded: set[str]) -> bool:
    if anexo in excluded:
        return False
    excluded = excluded | {anexo}
    return any(
        item.anexo == anexo
        and any(ncm.startswith(prefix) for prefix in item.ncm)
        and _contains_ncm(item, ncm, excluded)
        for item in _tabela
    )


def _format_ncm(ncm: str) -> str:
    if len(ncm) == 8:
        return f"{ncm[:4]}.{ncm[4:6]}.{ncm[6:]}"
    if len(ncm) > 4:
        return f"{ncm[:4]}.{ncm[4:]}"
    if len(ncm) > 2:
        return f"{ncm[:2]}.{ncm[2:]}"
    return ncm


def suggest_by_ncm(ncm: str | int) -> list[dict[str, str | None]]:
    """Suggest every matching annex classification; use full taxation when none match."""
    codigo = _DIGITS.sub("", str(ncm))
    if not 2 <= len(codigo) <= 8:
        raise ValueError("NCM must contain between 2 and 8 digits.")

    suggestions: dict[tuple[str, str, str], list[str]] = {}
    for item in _tabela:
        if _contains_ncm(item, codigo, set()):
            key = (item.cclasstrib, item.cst, item.anexo)
            suggestions.setdefault(key, []).append(
                f"Anexo {item.anexo}, item {item.item}: {item.descricao}"
            )

    if not suggestions:
        full = get("000001")
        if full is None:
            return []
        return [
            {
                "cclasstrib": full.codigo,
                "cst": full.cst,
                "anexo": None,
                "motivo": "NCM fora dos anexos de redução",
            }
        ]

    ranked = sorted(
        suggestions.items(),
        key=lambda pair: (
            _ANEXOS.index(pair[0][2]) if pair[0][2] in _ANEXOS else len(_ANEXOS),
            pair[0][0],
        ),
    )
    return [
        {
            "cclasstrib": cclasstrib,
            "cst": cst,
            "anexo": anexo,
            "motivo": f"NCM {_format_ncm(codigo)} corresponde ao "
            + "; ".join(dict.fromkeys(reasons)),
        }
        for (cclasstrib, cst, anexo), reasons in ranked
    ]

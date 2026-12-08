"""Import the official CST and cClassTrib workbook published by SVRS."""

from __future__ import annotations

import posixpath
import re
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from .._tabela import gravar_espelho

URL = (
    "https://dfe-portal.svrs.rs.gov.br/DFE/DownloadArquivoEstatico/"
    "?sistema=DFE&tipoArquivo=12&"
    "nomeArquivo=Tabela%20IT%202025.002%20v.1.71%20-%20cClassTrib.xlsx"
)
VERSAO = "IT 2025.002 v1.71"
ATO = "Ato Técnico Conjunto RFB/CGIBS nº 10/2026"
DATA_FONTE = "2026-10-28"
VIGENCIA_TABELA = "2026-09-01"

_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS_PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_EXCEL_EPOCH = date(1899, 12, 30)
_DATA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _shared_strings(arquivo: zipfile.ZipFile) -> list[str]:
    try:
        raiz = ET.fromstring(arquivo.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    return [
        "".join(texto.text or "" for texto in item.iter(f"{{{_NS}}}t"))
        for item in raiz.findall(f"{{{_NS}}}si")
    ]


def _sheet_paths(arquivo: zipfile.ZipFile) -> dict[str, str]:
    rels_root = ET.fromstring(arquivo.read("xl/_rels/workbook.xml.rels"))
    rels = {
        rel.get("Id", ""): rel.get("Target", "")
        for rel in rels_root.findall(f"{{{_NS_PACKAGE_REL}}}Relationship")
    }
    workbook = ET.fromstring(arquivo.read("xl/workbook.xml"))
    paths = {}
    for sheet in workbook.findall(f".//{{{_NS}}}sheet"):
        rel_id = sheet.get(f"{{{_NS_REL}}}id", "")
        target = rels[rel_id].lstrip("/")
        paths[sheet.get("name", "")] = (
            target if target.startswith("xl/") else posixpath.normpath(f"xl/{target}")
        )
    return paths


def _cell_value(cell: ET.Element, shared: list[str]) -> Any:
    kind = cell.get("t")
    if kind == "inlineStr":
        return "".join(texto.text or "" for texto in cell.iter(f"{{{_NS}}}t"))
    value = cell.find(f"{{{_NS}}}v")
    if value is None or value.text is None:
        return None
    if kind == "s":
        return shared[int(value.text)]
    if kind == "b":
        return value.text == "1"
    return value.text


def _rows(arquivo: zipfile.ZipFile, path: str, shared: list[str]) -> list[list[Any]]:
    raiz = ET.fromstring(arquivo.read(path))
    saida = []
    for row in raiz.findall(f".//{{{_NS}}}sheetData/{{{_NS}}}row"):
        cells = []
        for cell in row.findall(f"{{{_NS}}}c"):
            referencia = cell.get("r", "")
            coluna = re.sub(r"\d", "", referencia)
            indice = 0
            for letra in coluna:
                indice = indice * 26 + ord(letra.upper()) - ord("A") + 1
            indice -= 1
            while len(cells) <= indice:
                cells.append(None)
            cells[indice] = _cell_value(cell, shared)
        saida.append(cells)
    return saida


def _date(value: Any) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, str) and _DATA_RE.fullmatch(value):
        return value
    return (_EXCEL_EPOCH + timedelta(days=int(float(value)))).isoformat()


def _number(value: Any) -> int | float:
    number = float(value or 0)
    return int(number) if number.is_integer() else number


def _boolean(value: Any) -> bool:
    return str(value or "0").strip().lower() in {"1", "true", "sim"}


def _meta(tabela: str) -> dict[str, Any]:
    return {
        "tabela": tabela,
        "fonte": URL,
        "vigencia": VIGENCIA_TABELA,
        "ato": ATO,
        "versao": VERSAO,
        "data_fonte": DATA_FONTE,
        "gerado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }


def converter(
    bruto: bytes,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
    """Convert both workbook sheets to the package's compact mirror format."""
    with zipfile.ZipFile(BytesIO(bruto)) as arquivo:
        shared = _shared_strings(arquivo)
        paths = _sheet_paths(arquivo)
        cclass_sheet = "cClass 2026-09-01"
        cst_sheet = "CST 2026-09-01"
        cclass_rows = _rows(arquivo, paths[cclass_sheet], shared)
        cst_rows = _rows(arquivo, paths[cst_sheet], shared)

    headers = [str(value or "").strip() for value in cclass_rows[0]]
    itens = []
    for row in cclass_rows[1:]:
        dados = dict(zip(headers, row, strict=False))
        codigo = str(dados.get("cClassTrib") or "").strip()
        if not codigo:
            continue
        indicadores = {
            header: _boolean(value) for header, value in dados.items() if header.startswith("ind_g")
        }
        documentos = {
            header[3:].strip(): _boolean(value)
            for header, value in dados.items()
            if header.startswith("ind") and not header.startswith("ind_g")
        }
        outros = {
            header: value
            for header, value in dados.items()
            if header
            and header
            not in {
                "CST-IBS/CBS",
                "Descrição CST-IBS/CBS",
                "cClassTrib",
                "Nome cClassTrib",
                "Descrição cClassTrib",
                "Tipo de Alíquota",
                "pRedIBS",
                "pRedCBS",
                "dIniVig",
                "dFimVig",
                "ANEXO",
                "Link",
            }
            and not header.startswith("ind")
        }
        itens.append(
            {
                "c": codigo.zfill(6),
                "cst": str(dados.get("CST-IBS/CBS") or "").zfill(3),
                "cst_nome": str(dados.get("Descrição CST-IBS/CBS") or ""),
                "n": str(dados.get("Nome cClassTrib") or ""),
                "d": str(dados.get("Descrição cClassTrib") or ""),
                "ta": str(dados.get("Tipo de Alíquota") or ""),
                "pi": _number(dados.get("pRedIBS")),
                "pc": _number(dados.get("pRedCBS")),
                "g": indicadores,
                "doc": documentos,
                "i": _date(dados.get("dIniVig")),
                "f": _date(dados.get("dFimVig")),
                "anexo": str(dados.get("ANEXO") or ""),
                "link": str(dados.get("Link") or ""),
                "extra": {
                    key: _date(value) if key == "DataAtualização" else value
                    for key, value in outros.items()
                },
            }
        )

    cst_headers = [str(value or "").strip() for value in cst_rows[0]]
    csts = []
    for row in cst_rows[1:]:
        dados = dict(zip(cst_headers, row, strict=False))
        codigo = str(dados.get("CST-IBS/CBS") or "").strip()
        if codigo and codigo.isdigit():
            csts.append(
                {
                    "c": codigo.zfill(3),
                    "d": str(dados.get("Descrição CST-IBS/CBS") or ""),
                    "extra": {
                        key: value
                        for key, value in dados.items()
                        if key not in {"CST-IBS/CBS", "Descrição CST-IBS/CBS"} and key
                    },
                }
            )
    return _meta("cclasstrib"), itens, _meta("cst"), csts


def baixar(url: str = URL, timeout: float = 120) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "brfiscal"})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read()


def atualizar(destino: Path, origem: Path | None = None) -> tuple[Path, Path]:
    """Download (or read) the XLSX and write both local mirrors."""
    bruto = origem.read_bytes() if origem else baixar()
    meta, itens, cst_meta, csts = converter(bruto)
    alvo = Path(destino)
    return (
        gravar_espelho(alvo / "cclasstrib.json.gz", meta, itens),
        gravar_espelho(alvo / "cst.json.gz", cst_meta, csts),
    )

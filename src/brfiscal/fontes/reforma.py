"""Import the NCM lists from the relevant annexes of Complementary Law 214/2025."""

from __future__ import annotations

import html
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .._tabela import gravar_espelho

URL = "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm"
ATO = "Lei Complementar nº 214/2025"
VIGENCIA = "2025-01-16"

_ANEXOS = {
    "I": (1, "200003"),
    "VII": (7, "200034"),
    "VIII": (8, "200035"),
    "XV": (15, "200014"),
}
_ANCHOR_RE = re.compile(r'<a\b[^>]*\bname=["\']anexo(\d+)["\'][^>]*>', re.IGNORECASE)
_TABLE_RE = re.compile(r"<table\b.*?</table\s*>", re.IGNORECASE | re.DOTALL)
_ROW_RE = re.compile(r"<tr\b[^>]*>(.*?)</tr\s*>", re.IGNORECASE | re.DOTALL)
_CELL_RE = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]\s*>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_NCM_RE = re.compile(
    r"(?<!\d)(?:\d{4}(?:\.\d{1,4}){0,2}|\d{2}(?:\.\d{1,4}){1,3})(?!\d|\.\d)",
    re.IGNORECASE,
)
_CAPITULO_RE = re.compile(r"\bcap[ií]tulos?\s+([^.;]+)", re.IGNORECASE)
_EXCECAO_RE = re.compile(r"\b(?:exceto|excetuad[oa]s?|ressalvad[oa]s?)\b", re.IGNORECASE)
_ROMANO_RE = re.compile(r"\bAnexos?\s+([IVXLCDM]+)(?:\s+e\s+([IVXLCDM]+))?\b", re.IGNORECASE)


def _plain(text: str) -> str:
    return " ".join(html.unescape(_TAG_RE.sub(" ", text)).replace("\xa0", " ").split())


def _annex_section(source: str, number: int) -> str:
    anchors = list(_ANCHOR_RE.finditer(source))
    start = next(
        (match.start() for match in anchors if int(match.group(1)) == number),
        None,
    )
    if start is None:
        raise ValueError(f"Annex anchor {number} was not found in the source HTML.")
    end = next(
        (
            match.start()
            for match in anchors
            if match.start() > start and int(match.group(1)) in {1, 7, 8, 15}
        ),
        len(source),
    )
    section = source[start:end]
    table = _TABLE_RE.search(section)
    if table is None:
        raise ValueError(f"Annex {number} table was not found in the source HTML.")
    return table.group(0)


def _patterns(text: str) -> list[tuple[int, str]]:
    matches = [(match.start(), match.group(0).replace(".", "")) for match in _NCM_RE.finditer(text)]
    for chapter in _CAPITULO_RE.finditer(text):
        for value in re.finditer(r"(?<!\d)\d{1,2}(?!\d)", chapter.group(1)):
            matches.append((chapter.start(1) + value.start(), value.group(0).zfill(2)))
    return sorted(matches)


def _split_codes(text: str) -> tuple[list[str], list[str], list[str]]:
    patterns = _patterns(text)
    included = [prefix for _, prefix in patterns]
    excluded: list[str] = []
    excluded_annexes: list[str] = []
    for marker in _EXCECAO_RE.finditer(text):
        if not any(position < marker.start() for position, _ in patterns):
            continue
        end = text.find(";", marker.end())
        section = text[marker.end() : end if end >= 0 else len(text)]
        excluded.extend(prefix for _, prefix in _patterns(section))
        for match in _ROMANO_RE.finditer(section):
            excluded_annexes.extend(code.upper() for code in match.groups() if code)
    excluded_set = set(excluded)
    included = list(dict.fromkeys(prefix for prefix in included if prefix not in excluded_set))
    return included, list(dict.fromkeys(excluded)), list(dict.fromkeys(excluded_annexes))


def _rows(table: str) -> list[tuple[str, str]]:
    result = []
    for row in _ROW_RE.findall(table):
        cells = [_plain(cell) for cell in _CELL_RE.findall(row)]
        if len(cells) >= 2 and cells[0].isdigit():
            result.append((cells[0], cells[1]))
    return result


def converter_html(source: str | bytes) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Convert the official law HTML into compact inclusion and exception rules."""
    if isinstance(source, bytes):
        source = source.decode("cp1252", errors="replace")
    source = source.replace("\r", "")
    itens = []
    for anexo, (number, cclasstrib) in _ANEXOS.items():
        table = _annex_section(source, number)
        for item, descricao in _rows(table):
            include, exclude, exclude_annexes = _split_codes(descricao)
            itens.append(
                {
                    "anexo": anexo,
                    "cclasstrib": cclasstrib,
                    "cst": "200",
                    "item": item,
                    "descricao": descricao,
                    "ncm": include,
                    "excecoes_ncm": exclude,
                    "exclui_anexos": exclude_annexes,
                    "exclusivo_anexo_xv": anexo == "I",
                }
            )
    meta = {
        "tabela": "reforma",
        "fonte": URL,
        "vigencia": VIGENCIA,
        "ato": ATO,
        "versao": "LC 214/2025, texto oficial",
        "gerado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    return meta, itens


def baixar(url: str = URL, timeout: float = 120) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; brfiscal data preparation)"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read()


def atualizar(destino: Path, origem: Path | None = None) -> Path:
    """Download (or read) the official law and write its local annex mirror."""
    source = origem.read_bytes() if origem else baixar()
    meta, itens = converter_html(source)
    return gravar_espelho(Path(destino) / "reforma.json.gz", meta, itens)

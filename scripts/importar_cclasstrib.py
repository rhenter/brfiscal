"""Generate embedded CST and cClassTrib tables from the official SVRS workbook."""

from __future__ import annotations

import argparse
from pathlib import Path

from brfiscal.fontes.cclasstrib import atualizar


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path, help="Official IT 2025.002 v1.71 workbook")
    parser.add_argument(
        "--destino",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "src/brfiscal/dados",
        help="Output directory for the embedded mirrors",
    )
    args = parser.parse_args()
    for arquivo in atualizar(args.destino, args.xlsx):
        print(f"Generated {arquivo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
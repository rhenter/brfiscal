"""Generate local NCM rules from the official LC 214/2025 HTML."""

from __future__ import annotations

import argparse
from pathlib import Path

from brfiscal.fontes.reforma import atualizar


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="Official lcp214.htm source file")
    parser.add_argument(
        "--destino",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "src/brfiscal/dados",
        help="Output directory for the embedded mirror",
    )
    args = parser.parse_args()
    arquivo = atualizar(args.destino, args.html)
    print(f"Generated {arquivo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
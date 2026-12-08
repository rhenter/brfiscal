"""Command line interface for ``brfiscal info``, ``atualizar`` and ``buscar``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import DadosIndisponiveis, cclasstrib, cest, ncm, reforma
from ._tabela import diretorio_dados

TABELAS = {"ncm": ncm, "cest": cest, "cclasstrib": cclasstrib}


def _info() -> int:
    for nome, mod in TABELAS.items():
        try:
            m = mod.metadados()
            print(f"{nome}: {m.total} itens, vigente em {m.vigencia} ({m.ato}) - {m.fonte}")
        except DadosIndisponiveis:
            print(f"{nome}: sem dados (rode `brfiscal atualizar {nome}`)")
    try:
        m = cclasstrib.metadados_cst()
        print(f"cst: {m.total} itens, vigente em {m.vigencia} ({m.ato}) - {m.fonte}")
    except DadosIndisponiveis:
        print("cst: sem dados (rode `brfiscal atualizar cclasstrib`)")
    return 0


def _atualizar(args: argparse.Namespace) -> int:
    destino = Path(args.destino) if args.destino else diretorio_dados()
    if destino is None:
        print("Informe --destino ou defina BRFISCAL_DADOS.", file=sys.stderr)
        return 2
    if args.tabela == "ncm":
        from .fontes import ncm as fonte

        arquivo = fonte.atualizar(destino, Path(args.origem) if args.origem else None)
        arquivos = [arquivo]
    elif args.tabela == "cclasstrib":
        from .fontes import cclasstrib as fonte

        arquivos = list(fonte.atualizar(destino, Path(args.origem) if args.origem else None))
    else:
        from .fontes import cest as fonte_cest

        origem = Path(args.origem) if args.origem else None
        if origem and origem.suffix.lower() == ".csv":
            arquivo = fonte_cest.atualizar_de_csv(destino, origem)
        else:
            arquivo = fonte_cest.atualizar(destino, origem)
        arquivos = [arquivo]
    for arquivo in arquivos:
        print(f"Gravado {arquivo}")
    return 0


def _buscar(args: argparse.Namespace) -> int:
    if args.tabela == "cclasstrib":
        for item in cclasstrib.search(args.texto, document=args.document, limit=args.limite):
            print(f"{item.codigo}  CST {item.cst}  {item.nome}")
        return 0
    for r in TABELAS[args.tabela].buscar(args.texto, limite=args.limite):
        item = r.item
        print(f"{item.codigo_formatado:<12} {r.pontuacao:>5.2f}  {item.descricao}")
    return 0


def _cclasstrib(args: argparse.Namespace) -> int:
    if args.acao == "buscar":
        for item in cclasstrib.search(args.texto, document=args.document, limit=args.limite):
            print(f"{item.codigo}  CST {item.cst}  {item.nome}")
        return 0
    for item in reforma.suggest_by_ncm(args.ncm):
        anexo = f"Anexo {item['anexo']}" if item["anexo"] else "tributação integral"
        print(f"{item['cclasstrib']}  CST {item['cst']}  {anexo}: {item['motivo']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="brfiscal")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info", help="mostra versão/vigência dos espelhos")
    a = sub.add_parser("atualizar", help="baixa a tabela oficial e grava o espelho")
    a.add_argument("tabela", choices=sorted(TABELAS))
    a.add_argument("--destino", help="diretório de saída (padrão: $BRFISCAL_DADOS)")
    a.add_argument("--origem", help="arquivo local em vez de baixar")
    b = sub.add_parser("buscar", help="busca por descrição")
    b.add_argument("tabela", choices=sorted(TABELAS))
    b.add_argument("texto")
    b.add_argument("--limite", type=int, default=10)
    b.add_argument("--document", default="NFCe")
    c = sub.add_parser("cclasstrib", help="consulta e sugestão de classificação IBS/CBS")
    csub = c.add_subparsers(dest="acao", required=True)
    cb = csub.add_parser("buscar", help="busca cClassTrib por nome ou código")
    cb.add_argument("texto")
    cb.add_argument("--limite", type=int, default=10)
    cb.add_argument("--document", default="NFCe")
    cs = csub.add_parser("sugerir", help="sugere cClassTrib por NCM")
    cs.add_argument("ncm")
    args = p.parse_args(argv)
    if args.cmd == "info":
        return _info()
    if args.cmd == "atualizar":
        return _atualizar(args)
    if args.cmd == "cclasstrib":
        return _cclasstrib(args)
    return _buscar(args)


if __name__ == "__main__":
    raise SystemExit(main())

from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy

from brfiscal import DadosIndisponiveis, configurar
from brfiscal._tabela import diretorio_dados
from brfiscal.contrib.django.carga import CARREGADORES


class Command(BaseCommand):
    help = _lazy("Load or update tax tables in the database from the package mirrors.")

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "tabelas", nargs="*", help=_("ncm, cest, cst, cclasstrib (default: all)")
        )
        parser.add_argument(
            "--baixar",
            action="store_true",
            help=_("Download official tables before loading (to $BRFISCAL_DADOS or --destino)."),
        )
        parser.add_argument("--destino", help=_("Directory for downloaded mirrors."))

    def handle(
        self, *args: Any, tabelas: list[str], baixar: bool, destino: str | None, **opts: Any
    ) -> None:
        tabelas = tabelas or list(CARREGADORES)
        if desconhecidas := set(tabelas) - set(CARREGADORES):
            raise CommandError(
                _("Unknown tables: %(tables)s") % {"tables": ", ".join(sorted(desconhecidas))}
            )
        if baixar:
            alvo = Path(destino) if destino else diretorio_dados()
            if alvo is None:
                raise CommandError(_("Use --destino or set BRFISCAL_DADOS for --baixar."))
            from brfiscal.fontes import cclasstrib as fonte_cclasstrib
            from brfiscal.fontes import cest as fonte_cest
            from brfiscal.fontes import ncm as fonte_ncm

            fontes = {
                "ncm": fonte_ncm.atualizar,
                "cest": fonte_cest.atualizar,
                "cclasstrib": fonte_cclasstrib.atualizar,
            }
            baixadas = set()
            for nome in tabelas:
                fonte = "cclasstrib" if nome == "cst" else nome
                if fonte in baixadas:
                    continue
                self.stdout.write(
                    _("Downloading %(table)s to %(path)s...")
                    % {"table": fonte.upper(), "path": alvo}
                )
                fontes[fonte](alvo)
                baixadas.add(fonte)
            configurar(alvo)
        for nome in tabelas:
            try:
                total = CARREGADORES[nome]()
            except DadosIndisponiveis as exc:
                self.stderr.write(
                    self.style.WARNING(_("%(table)s: %(error)s") % {"table": nome, "error": exc})
                )
                continue
            self.stdout.write(
                self.style.SUCCESS(
                    _("%(table)s: %(total)s records loaded.") % {"table": nome, "total": total}
                )
            )

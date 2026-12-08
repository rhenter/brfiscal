from django.db import models
from django.utils.translation import gettext_lazy as _


class VersaoTabela(models.Model):
    """Store the version of each table loaded into the database."""

    tabela = models.CharField(_("table name"), max_length=20, unique=True)
    vigencia = models.DateField(_("valid from"))
    ato = models.CharField(_("legal act"), max_length=200, blank=True)
    fonte = models.URLField(_("source URL"), max_length=500, blank=True)
    total = models.PositiveIntegerField(_("record count"), default=0)
    carregada_em = models.DateTimeField(_("loaded at"), auto_now=True)

    class Meta:
        verbose_name = _("table version")
        verbose_name_plural = _("table versions")

    def __str__(self) -> str:
        return f"{self.tabela} ({self.vigencia:%d/%m/%Y})"


class Ncm(models.Model):
    codigo = models.CharField(_("NCM code"), max_length=8, primary_key=True)
    descricao = models.TextField(_("description"))
    descricao_completa = models.TextField(_("complete description"))
    inicio = models.DateField(_("valid from"), null=True, blank=True)
    fim = models.DateField(_("valid through"), null=True, blank=True)
    ato = models.CharField(_("legal act"), max_length=100, blank=True)
    ativo = models.BooleanField(
        _("active"),
        default=True,
        help_text=_("False when the item is no longer in the current table."),
    )

    class Meta:
        verbose_name = _("NCM item")
        verbose_name_plural = _("NCM items")
        ordering = ["codigo"]

    def __str__(self) -> str:
        from brfiscal.ncm import formatar

        return f"{formatar(self.codigo)} - {self.descricao}"

    @property
    def usavel_em_nota(self) -> bool:
        return len(self.codigo) == 8


class Cest(models.Model):
    codigo = models.CharField(_("CEST code"), max_length=7, primary_key=True)
    descricao = models.TextField(_("description"))
    segmento = models.CharField(_("segment"), max_length=200, blank=True)
    item = models.CharField(_("annex item"), max_length=20, blank=True)
    ativo = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("CEST item")
        verbose_name_plural = _("CEST items")
        ordering = ["codigo"]

    def __str__(self) -> str:
        from brfiscal.cest import formatar

        return f"{formatar(self.codigo)} - {self.descricao[:80]}"


class CestNcm(models.Model):
    """Store an NCM code or prefix listed for a CEST."""

    cest = models.ForeignKey(
        Cest, on_delete=models.CASCADE, related_name="ncms", verbose_name=_("CEST")
    )
    ncm_prefixo = models.CharField(_("NCM prefix"), max_length=8, db_index=True)

    class Meta:
        verbose_name = _("NCM prefix in CEST")
        verbose_name_plural = _("NCM prefixes in CEST")
        constraints = [
            models.UniqueConstraint(fields=["cest", "ncm_prefixo"], name="brfiscal_cest_ncm_unico")
        ]


class Cst(models.Model):
    codigo = models.CharField(_("IBS/CBS CST code"), max_length=3, primary_key=True)
    descricao = models.TextField(_("description"))
    extra = models.JSONField(_("additional source fields"), default=dict)
    ativo = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("IBS/CBS CST")
        verbose_name_plural = _("IBS/CBS CSTs")
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.descricao[:80]}"


class CClassTrib(models.Model):
    codigo = models.CharField(_("cClassTrib code"), max_length=6, primary_key=True)
    cst = models.ForeignKey(
        Cst,
        on_delete=models.PROTECT,
        related_name="classificacoes",
        verbose_name=_("IBS/CBS CST"),
    )
    nome = models.TextField(_("name"))
    descricao = models.TextField(_("description"))
    tipo_aliquota = models.CharField(_("rate type"), max_length=50, blank=True)
    p_red_ibs = models.DecimalField(
        _("IBS rate reduction (%)"), max_digits=5, decimal_places=2, default=0
    )
    p_red_cbs = models.DecimalField(
        _("CBS rate reduction (%)"), max_digits=5, decimal_places=2, default=0
    )
    indicadores = models.JSONField(_("indicators"), default=dict)
    documentos = models.JSONField(_("permitted fiscal documents"), default=list)
    inicio_vigencia = models.DateField(_("valid from"), null=True, blank=True)
    fim_vigencia = models.DateField(_("valid through"), null=True, blank=True)
    anexo = models.CharField(_("annex"), max_length=100, blank=True)
    link = models.URLField(_("legal reference"), max_length=500, blank=True)
    extra = models.JSONField(_("additional source fields"), default=dict)
    ativo = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("cClassTrib item")
        verbose_name_plural = _("cClassTrib items")
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nome[:80]}"

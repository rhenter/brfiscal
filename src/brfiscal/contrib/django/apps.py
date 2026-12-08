from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class BrfiscalConfig(AppConfig):
    name = "brfiscal.contrib.django"
    label = "brfiscal"
    verbose_name = _("Tax tables")
    default_auto_field = "django.db.models.BigAutoField"

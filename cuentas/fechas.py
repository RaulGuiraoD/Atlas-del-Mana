"""Fechas como se dicen: hoy, ayer, el 3 de enero."""

from datetime import datetime, timedelta

from django.utils import timezone
from django.utils.formats import date_format

from comandantes.idioma import actual, t


def dia(fecha):
    este = fecha.year == timezone.localdate().year
    if actual() == "en":
        return date_format(fecha, "F j" if este else "F j, Y")
    return date_format(fecha, r"j \d\e F" if este else r"j \d\e F \d\e Y")


def hace(cuando):
    fecha = timezone.localtime(cuando).date() if isinstance(cuando, datetime) else cuando
    hoy = timezone.localdate()
    if fecha >= hoy:
        return t("hoy")
    if fecha == hoy - timedelta(days=1):
        return t("ayer")
    return t("el {dia}", dia=dia(fecha))

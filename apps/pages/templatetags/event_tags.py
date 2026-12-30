from datetime import date

from django import template
from django.utils.translation import get_language

register = template.Library()

MONTHS = {
    "en": "January February March April May June July August September October November December",
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
    "tg": "январи феврали марти апрели майи июни июли августи сентябри октябри ноябри декабри",
}


@register.filter
def longdate(value: date) -> str:
    """February 1, 2027 / 1 февраля 2027 года / 1 феврали 2027.

    Django's own formats give the wrong case in Russian and Tajik for "j F Y".
    """
    lang = (get_language() or "en")[:2]
    lang = lang if lang in MONTHS else "en"
    month = MONTHS[lang].split()[value.month - 1]
    if lang == "en":
        return f"{month} {value.day}, {value.year}"
    return f"{value.day} {month} {value.year}" + (" года" if lang == "ru" else "")

from datetime import date, datetime

from django.conf import settings
from django.http import HttpRequest
from django.utils.translation import gettext as _

from .templatetags.event_tags import longdate


def event(request: HttpRequest) -> dict[str, object]:
    info = dict(settings.EVENT)
    info["start_dt"] = datetime.fromisoformat(info["start"])
    info["end_dt"] = datetime.fromisoformat(info["end"])
    # Written out by hand in each language; tests check them against EVENT["start"] and ["end"].
    info["dates"] = _("May 7–8, 2027")
    info["dates_long"] = _("Friday and Saturday, May 7–8, 2027")
    info["cfp_deadline_dt"] = date.fromisoformat(info["cfp_deadline"])
    info["cfp_decisions_dt"] = date.fromisoformat(info["cfp_decisions"])
    info["cfp_invite"] = _("Your talk could be here. Send your proposal by %(date)s.") % {
        "date": longdate(info["cfp_deadline_dt"])
    }
    info["pretix_url"] = settings.PRETIX_SHOP_URL
    info["pretalx_url"] = settings.PRETALX_EVENT_URL
    return {"event": info}


def language_links(request: HttpRequest) -> dict[str, object]:
    """The current page in every language: /en/tickets/ gives /tg/tickets/ and /ru/tickets/."""
    codes = [code for code, _ in settings.LANGUAGES]
    path = request.get_full_path()
    parts = path.split("/", 2)  # ["", "en", "rest?query"]
    rest = parts[2] if len(parts) > 2 and parts[1] in codes else path.lstrip("/")
    return {"language_links": [(code, f"/{code}/{rest}") for code in codes]}

"""The 2027 facts, talk cards, photo upload, partners and the new visitor pages."""

import re
from datetime import datetime
from io import BytesIO

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import translation
from PIL import Image

from apps.pages.context_processors import event
from apps.pages.models import Organizer
from apps.program.models import Proposal, Speaker, Talk
from apps.sponsors.models import InfoPartner, Sponsor, Tier

pytestmark = pytest.mark.django_db

LANGS = ("en", "ru", "tg")
PATHS = [
    "",
    "program/",
    "speak/",
    "sponsors/",
    "attend/",
    "travel/",
    "faq/",
    "organizers/",
    "privacy/",
    "explore/",
    "tickets/",
    "tickets/aid/",
    "volunteer/",
    "news/",
    "live/",
    "suzani/",
    "code-of-conduct/",
]
PROPOSAL = {
    "title": "Python in Tajik",
    "format": "talk",
    "language": "tg",
    "level": "beginner",
    "audience": "Students",
    "abstract": "Text",
    "name": "Speaker",
    "email": "s@example.com",
    "bio": "Bio",
}


def photo(kind="JPEG", size=(1600, 1200), name="me.jpg", **options):
    out = BytesIO()
    Image.new("RGB", size, "navy").save(out, kind, **options)
    return SimpleUploadedFile(name, out.getvalue(), content_type="image/jpeg")


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("lang", LANGS)
def test_no_page_mentions_the_old_event(client, lang, path):
    response = client.get(f"/{lang}/{path}")
    assert response.status_code == 200
    page = response.content.decode().replace("us.pycon.org/2026", "")
    assert "PyCon Tajikistan 2027" in page
    for old in ("2026", "One day", "Один день", "Як рӯзи", "Coming soon", "100 P", "{#", "{%"):
        assert old not in page


def test_written_dates_match_the_settings(rf):
    start = datetime.fromisoformat(settings.EVENT["start"])
    end = datetime.fromisoformat(settings.EVENT["end"])
    assert (start.strftime("%A"), end.strftime("%A")) == ("Friday", "Saturday")
    for lang in LANGS:
        with translation.override(lang):
            info = event(rf.get("/"))["event"]
        for text in (info["dates"], info["dates_long"]):
            assert re.findall(r"\d+", text) == [str(start.day), str(end.day), "2027"]


@pytest.mark.parametrize(
    ("lang", "dates", "price"),
    [
        ("en", "Friday and Saturday, May 7–8, 2027", "499 somoni"),
        ("ru", "Пятница и суббота, 7–8 мая 2027 года", "499 сомони"),
        ("tg", "Ҷумъа ва шанбе, 7–8 майи 2027", "499 сомонӣ"),
    ],
)
def test_tickets_show_price_and_dates(client, lang, dates, price):
    page = client.get(f"/{lang}/tickets/").content.decode()
    assert dates in page and price in page
    assert dates in client.get(f"/{lang}/volunteer/").content.decode()


@pytest.mark.parametrize("path", ["", "program/"])
@pytest.mark.parametrize(
    ("lang", "text", "button"),
    [
        (
            "en",
            "Your talk could be here. Send your proposal by February 1, 2027.",
            "Submit a talk",
        ),
        (
            "ru",
            "Здесь может быть ваш доклад. Отправьте заявку до 1 февраля 2027 года.",
            "Подать доклад",
        ),
        (
            "tg",
            "Дар ин ҷо маърӯзаи шумо буда метавонад. Пешниҳоди худро то 1 феврали 2027 фиристед.",
            "Фиристодани маърӯза",
        ),
    ],
)
def test_empty_cards_invite_a_proposal(client, lang, text, button, path):
    page = client.get(f"/{lang}/{path}").content.decode()
    assert page.count(text) == 4
    assert page.count(f'btn-card" href="/{lang}/speak/">{button}</a>') == 4


def test_talk_cards_open_the_bio_and_description(client):
    talk = Talk.objects.create(title="Django in Khujand", slug="dj", abstract="All about it")
    talk.speakers.add(
        Speaker.objects.create(name="Nigora", slug="n", job="Developer, Alif", bio="Builds APIs")
    )
    Talk.objects.create(title="Opening keynote", slug="key", kind="keynote")
    Talk.objects.create(title="Tea", slug="tea", kind="break")
    page = client.get("/en/").content.decode()
    assert page.index("Opening keynote") < page.index("Django in Khujand")
    assert "Developer, Alif" in page and 'href="/en/program/dj/"' in page
    assert page.count("Your talk could be here.") == 2
    assert ">Tea<" not in page
    detail = client.get("/en/program/dj/").content.decode()
    for text in ("All about it", "Builds APIs", "Developer, Alif"):
        assert text in detail


def test_photo_is_optional_and_reencoded_without_metadata(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    assert 'enctype="multipart/form-data"' in client.get("/en/speak/").content.decode()
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"
    client.post("/en/speak/", PROPOSAL)
    client.post("/en/speak/", {**PROPOSAL, "photo": photo(exif=exif)})
    with_photo, without = Proposal.objects.order_by("-photo")
    assert not without.photo
    with Image.open(with_photo.photo.path) as saved:
        assert saved.format == "WEBP" and max(saved.size) == 1000 and not saved.getexif()
    assert "me" not in with_photo.photo.name.split("/")[-1].split(".")[0]


@pytest.mark.parametrize(
    "upload",
    [
        lambda: SimpleUploadedFile("x.jpg", b"<script>", content_type="image/jpeg"),
        lambda: photo("GIF", name="x.gif"),
        lambda: SimpleUploadedFile("x.png", photo("PNG").read() + b"0" * 5 * 1024 * 1024),
    ],
    ids=["not-an-image", "gif", "too-large"],
)
def test_bad_photos_are_refused(client, upload):
    response = client.post("/en/speak/", {**PROPOSAL, "photo": upload()})
    assert "errorlist" in response.content.decode()
    assert Proposal.objects.count() == 0


@pytest.mark.parametrize("path", ["", "sponsors/"])
def test_partner_logos_replace_the_placeholders(client, path):
    page = client.get(f"/en/{path}").content.decode()
    assert "Your logo here" not in page
    assert 'alt="Alif"' in page and 'alt="SoftClub"' in page and "American Space" in page


def test_sponsor_level_names_are_translated_on_home(client):
    tier = Tier.objects.create(name="Summit", order=50)
    Tier.objects.create(name="Peak", order=40)
    assert "Вершина" not in client.get("/ru/").content.decode()
    Sponsor.objects.create(name="ACME", tier=tier)
    Sponsor.objects.create(name="Hidden", tier=tier, is_active=False)
    page = client.get("/ru/").content.decode()
    assert "Вершина" in page and "ACME" in page and "Hidden" not in page
    assert ">Қулла<" in client.get("/tg/").content.decode()


def test_information_partners_invite_then_logos(client):
    for lang, title in (
        ("en", "Information partners"),
        ("ru", "Информационные партнёры"),
        ("tg", "Шарикони иттилоотӣ"),
    ):
        page = client.get(f"/{lang}/").content.decode()
        assert f"<h2>{title}</h2>" in page
        assert "mailto:hello@pycon.tj?subject=Information%20partner" in page
    InfoPartner.objects.create(name="Python TJ", url="https://t.me/example")
    page = client.get("/en/").content.decode()
    assert 'href="https://t.me/example"' in page
    assert "Information%20partner" not in page


def test_organizers_show_the_role_in_the_page_language(client):
    assert "introduce the people" in client.get("/en/organizers/").content.decode()
    Organizer.objects.create(name="A. Person", role="Chair", role_ru="Председатель")
    assert "Председатель" in client.get("/ru/organizers/").content.decode()
    assert "Chair" in client.get("/tg/organizers/").content.decode()


def test_travel_has_address_map_and_visa_help(client):
    page = client.get("/ru/travel/").content.decode()
    assert "ул. Бахоуддинова 32Б" in page
    assert "marker=38.57679%2C68.73425" in page
    for part in ('id="airport"', 'id="hotels"', 'id="visa"', "Invitation%20letter"):
        assert part in page


def test_footer_links_to_our_code_not_github_home(client):
    page = client.get("/en/").content.decode()
    assert 'href="https://github.com/pycon-tj/pycon-tj-website"' in page
    assert 'href="https://github.com/"' not in page

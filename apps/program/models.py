from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Language(models.TextChoices):
    TAJIK = "tg", "Тоҷикӣ"
    RUSSIAN = "ru", "Русский"
    ENGLISH = "en", "English"


class Room(models.Model):
    name = models.CharField(max_length=100)
    order = models.PositiveSmallIntegerField(default=0)
    pretalx_id = models.CharField(max_length=40, blank=True, unique=True, null=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


class Speaker(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    job = models.CharField(max_length=200, blank=True, help_text="Job title and company.")
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="speakers/", blank=True)
    photo_url = models.URLField(blank=True, help_text="Filled by pretalx. An uploaded photo wins.")
    pretalx_code = models.CharField(max_length=40, blank=True, unique=True, null=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    @property
    def picture(self) -> str:
        return self.photo.url if self.photo else self.photo_url


class TalkQuerySet(models.QuerySet):
    MIN_CARDS = 4

    def showcase(self, limit: int | None = None) -> dict[str, object]:
        """Speaker cards: keynotes first, then empty cards that invite a proposal."""
        talks = self.exclude(kind=Talk.Kind.BREAK).prefetch_related("speakers")
        cards = sorted(talks, key=lambda talk: talk.kind != Talk.Kind.KEYNOTE)[:limit]
        return {"cards": cards, "empty_cards": range(max(self.MIN_CARDS - len(cards), 0))}


class Talk(models.Model):
    class Kind(models.TextChoices):
        TALK = "talk", _("Talk")
        WORKSHOP = "workshop", _("Workshop")
        LIGHTNING = "lightning", _("Lightning talk")
        KEYNOTE = "keynote", _("Keynote")
        BREAK = "break", _("Tea break")

    class Level(models.TextChoices):
        BEGINNER = "beginner", _("Beginner")
        INTERMEDIATE = "intermediate", _("Intermediate")
        ADVANCED = "advanced", _("Advanced")

    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, max_length=255)
    abstract = models.TextField(blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.TALK)
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.BEGINNER)
    language = models.CharField(max_length=2, choices=Language.choices, default=Language.TAJIK)
    speakers = models.ManyToManyField(Speaker, related_name="talks", blank=True)
    room = models.ForeignKey(Room, null=True, blank=True, on_delete=models.SET_NULL)
    start = models.DateTimeField(null=True, blank=True)
    end = models.DateTimeField(null=True, blank=True)
    pretalx_code = models.CharField(max_length=40, blank=True, unique=True, null=True)

    objects = TalkQuerySet.as_manager()

    class Meta:
        ordering = ["start", "room__order"]

    def __str__(self) -> str:
        return self.title

    @property
    def is_live(self) -> bool:
        now = timezone.now()
        return bool(self.start and self.end and self.start <= now < self.end)


class Proposal(models.Model):
    """A talk or workshop sent through the call for speakers on /speak/."""

    class Format(models.TextChoices):
        TALK = "talk", _("Talk, 25 minutes + 5 for questions")
        WORKSHOP = "workshop", _("Workshop, 90 minutes")

    class Level(models.TextChoices):
        BEGINNER = "beginner", _("Beginner")
        INTERMEDIATE = "intermediate", _("Intermediate")
        ADVANCED = "advanced", _("Advanced")

    class Status(models.TextChoices):
        NEW = "new", _("New")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        WAITLIST = "waitlist", _("Waiting list")

    title = models.CharField(_("Title"), max_length=150)
    format = models.CharField(
        _("Format"), max_length=20, choices=Format.choices, default=Format.TALK
    )
    language = models.CharField(
        _("Language of the talk"), max_length=2, choices=Language.choices, default=Language.TAJIK
    )
    level = models.CharField(
        _("Level"), max_length=20, choices=Level.choices, default=Level.BEGINNER
    )
    audience = models.CharField(
        _("Who is it for?"),
        max_length=300,
        help_text=_(
            "For example: students who know a little Python, data analysts, web developers."
        ),
    )
    abstract = models.TextField(
        _("Abstract"),
        help_text=_("What will people learn? 2 to 5 sentences. This goes in the program."),
    )
    outline = models.TextField(
        _("Outline for reviewers"),
        blank=True,
        help_text=_("Optional: the main parts with rough minutes. Only the committee sees it."),
    )
    name = models.CharField(_("Your name"), max_length=200)
    email = models.EmailField(_("Email"))
    phone = models.CharField(_("Phone or Telegram"), max_length=60, blank=True)
    bio = models.TextField(
        _("Short bio"), help_text=_("2 or 3 sentences about you, in the third person.")
    )
    job = models.CharField(
        _("Job title and company"),
        max_length=200,
        blank=True,
        help_text=_("Shown under your name in the program. Students can write their university."),
    )
    photo = models.ImageField(
        _("Your photo"),
        upload_to="proposals/",
        blank=True,
        help_text=_("Optional. JPG, PNG or WebP, up to 5 MB. We show it if your talk is accepted."),
    )
    first_time = models.BooleanField(_("This is my first talk at a conference"), default=False)
    wants_mentor = models.BooleanField(_("I'd like a mentor to help me prepare"), default=False)
    notes = models.TextField(_("Anything else for the committee?"), blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.name})"
